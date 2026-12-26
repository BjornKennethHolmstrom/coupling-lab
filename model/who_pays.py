"""Who pays for the base? Taxes on work, high pay, land, estates and profits. (v0.17)

    python3 who_pays.py            all of it (about 20 minutes on 2 cores)
    python3 who_pays.py --quick    a rough look
    python3 who_pays.py --redraw   tables and figure from saved results

In v0.16 a fund took over half of the companies and a base income grew to 60% of basic needs, and a
flat tax on work paid for what the fund could not. Then half of the base went back as tax for the
poorest. Here the change is the same, but other taxes grow beside it, a little every year for 25
years. The tax on work only pays for what is left. Everyone knows from the start where the taxes
will end, so homes and shares become cheaper at once.

As in way_there.py, each person is compared with the same person where nothing changes.
"""
import argparse
import copy
import os

import numpy as np

import check
import slumps
import way_there
from coupling import companies, money, ownership
from coupling.world import World
from sharing import stands
from slumps import JOBS, PEOPLE, SWEDISH
from unpaid_care import in_parallel
from way_there import (BEFORE, FLAT, FUND, GAINS, GROWS, PAYS, YEARS, at_home, gains, left_now,
                       look, pay_sum)
from who_decides import middle

BOTH = {**FUND, **FLAT, **PAYS}                      # the change of v0.16
HIGH = {"top_tax": 0.30}                             # on pay above 1.3 times the average
MILD = {"top_tax": 0.35, "top_from": 0.5}            # on pay above half of the average
LAND = {"land_tax": 0.80, "land_to_all": 0.0}        # of what places on earth earn
ESTATES = {"estate_tax": 0.50}                       # on what people leave above a year's needs
PROFITS = {"profit_tax": 0.60}                       # was 0.30
ALL = {**HIGH, **LAND, **ESTATES, **PROFITS}
HALF = {"top_tax": 0.15, "estate_tax": 0.25, "profit_tax": 0.45}     # land cannot be hidden
USUAL = {"top_tax": 0.0, "land_tax": 0.0, "estate_tax": 0.0, "profit_tax": 0.30}
WAYS = {
    "today": {},
    "work": BOTH,
    "high pay": {**BOTH, **HIGH},
    "mild on low pay": {**BOTH, **MILD},
    "land": {**BOTH, **LAND},
    "estates": {**BOTH, **ESTATES},
    "profits": {**BOTH, **PROFITS},
    "all four": {**BOTH, **ALL},
    "mild and estates": {**BOTH, **MILD, **ESTATES},      # chosen after the first run
    "... half slips away": {**BOTH, **ALL, **HALF},
    "... owners invest less": {**BOTH, **ALL, "tax_scares": 0.5},
    "... without the fund": {**FLAT, **ALL},
    "... and a job guarantee": {**BOTH, **ALL, **JOBS},
    "... and a higher base": {**BOTH, **ALL, "goal": 0.80},
    "other luck": {"other_luck": True},              # nothing changes but chance
}
HOMES = {"home_follows": 1.0}                        # those who earn more live in dearer places
FEW = ["today", "work", "mild on low pay", "land", "all four"]
STARTS = {"like Sweden": (HOMES, SWEDISH, list(WAYS)),
          "by resources": (HOMES, "by resources", FEW),
          "homes alike": ({"home_follows": 0.0}, SWEDISH, FEW),
          "homes differ more": ({"home_follows": 1.6}, SWEDISH, FEW),
          # does more get made because homes are cheaper and loans, too?
          "interest is no matter": ({**HOMES, "invest_rate": 0.0}, SWEDISH, FEW)}
RUNS = [(start, way) for start, (_, _, ways) in STARTS.items() for way in ways]
# what each tax brings in, in % of all pay; pay after hours of work; and homes
MORE = ["from work", "from high pay", "from land", "from estates", "from profits", "a home costs",
        "own their home", "extra tax on high pay"]
SEEN = way_there.SEEN + MORE
GROUPS = way_there.GROUPS + ["poorest fifth, tenants", "poorest fifth, owners"]
# where the change in what people can buy comes from, compared with the twin
PURSE = ["base", "other support", "pay before tax", "tax on work", "tax on high pay", "housing",
         "profits, rents, interest"]
OWNED = ["homes, less mortgages", "all other wealth"]        # ... and in what they own at the end
SAVED = "v017_scores.npz"


def change(w, way, year):
    """The rules for this year. New taxes grow, and the tax on work can be lower for it."""
    way = dict(way)
    part = min(1.0, (year + 1) / GROWS)
    taxes = {k: USUAL[k] + part * (way.pop(k) - USUAL[k]) for k in USUAL if k in way}
    goals = {k + "_goal": ends_at(k, year, taxes) for k in ("land_tax", "profit_tax") if k in taxes}
    if taxes:
        raised = brings_in(w, taxes, way)
        w.s = w.s.with_changes(**taxes, **goals, taxes_grow=max(0, GROWS - 1 - year))
    way_there.change(w, way, year)
    if taxes:
        w.tax = max(0.0, w.tax - raised)


def brings_in(w, taxes, way):
    """How much more will this year's taxes bring in, as a part of all pay? An estimate made in
    advance, as if nobody changed what they do. The budget rule corrects it later."""
    s, total = w.s, 0.0
    more = {k: taxes[k] - getattr(s, k) for k in taxes}
    pay = w.wage * w.auto_wages * w.wage_level * w.hours
    total += more.get("top_tax", 0) * high(w, pay, way.get("top_from", s.top_from))
    total += more.get("land_tax", 0) * s.place_rent * w.rent_level * w.price * land(w)
    total += more.get("estate_tax", 0) * w.estates * w.price
    # a fund that pays for the base gets less when profits are taxed more
    lost = w.all_own if way.get("fund_pays") else 0.0
    total += more.get("profit_tax", 0) * w.profit_tax / max(s.profit_tax, 1e-9) * (1 - lost)
    return total / pay_sum(w)


def land(w):
    """How many average places are taxed? Public homes already belong to everyone."""
    return float(w.plot[w.owns_home].sum()) + ownership.private_homes(w) * w.plot_let


def high(w, pay, limit):
    return float(np.maximum(0, pay - limit * w.wage.mean() * w.wage_level).sum())


def ends_at(k, year, taxes):
    """Where the tax will end, seen from this year."""
    part = min(1.0, (year + 1) / GROWS)
    return USUAL[k] + (taxes[k] - USUAL[k]) / part


def gross(w):
    return (w.wage * w.auto_wages * w.wage_level * w.hours
            + w.in_jg * w.s.jg_wage * w.price_indexed * w.s.jg_hours)


def live(w, way, years, change=change, more=None):
    """As in way_there.py. For each person and year also where the money came from."""
    rows, each, purse = [], np.zeros((4, years, w.n)), np.zeros((len(PURSE) + 1, years, w.n))
    for year in range(years):
        if way is not None:
            change(w, way, year)
        seen = []
        for _ in range(12):
            w.one_month()
            each[:3, year] += w.goods_each, w.hours + w.s.jg_hours * w.in_jg, ~w.secure()
            owns = ownership.net_wealth(w)
            pay = gross(w)
            top = (min(w.s.top_tax, 0.9) * np.maximum(0, pay - w.s.top_from * w.wage.mean()
                                                      * w.wage_level))
            total = pay_sum(w)
            seen.append(look(w, left_now(w), owns, w.employed | w.in_jg)
                        + [(w.tax_income - w.profit_tax - top.sum()) / total, top.sum() / total,
                           w.s.land_tax * w.s.place_rent * w.rent_level * w.price * land(w) / total,
                           w.estate_paid / total, w.profit_tax / total, w.land_value / w.price,
                           w.owns_home.mean(), w.s.top_tax]
                        + (more(w) if more else []))
            purse[:-1, year] += np.array([w.basic, w.support - w.basic, pay,
                                        w.earnings - pay + top, -top, -w.home_cost,
                                        w.other_income]) / w.price
        each[3, year] = owns
        purse[-1, year] = ((w.owns_home * w.plot + w.lets * w.plot_let) * w.land_value
                           - w.mortgage) / w.price
        rows.append(np.nanmean(seen, axis=0))
    return np.array(rows), each, purse


def groups(w, left, owns):
    """As in way_there.py, and the poorest fifth in two parts."""
    member = way_there.groups(w, left, owns)
    poor = member[1] | member[2]
    return np.array([*member, poor & ~w.owns_home, poor & w.owns_home])


def from_where(purse, twin, goods0, life, member, owns):
    """The change in each kind of money until 66, in % of the goods they would have bought. Then
    the change in what they own at the end, in homes and in other things."""
    stay = np.minimum((way_there.LIFE - life) // 12, len(goods0))
    here = np.arange(len(goods0))[:, None] < stay
    end = (np.maximum(stay - 1, 0), np.arange(len(life)))
    homes = (purse[-1] - twin[-1])[end]
    rows = []
    for k in (who & (stay >= 4) for who in member):
        usual = max((goods0 * here)[:, k].sum(), 1e-9)
        rows.append([((a - b) * here)[:, k].sum() / usual for a, b in zip(purse[:-1], twin[:-1])]
                    + [homes[k].sum() / usual, (owns[end] - homes)[k].sum() / usual])
    return np.array(rows)


def one(job):
    """All ways from one start, for one combination of numbers."""
    start, numbers, seed = job
    rules, budget, ways = STARTS[start]
    w = World(slumps.build(numbers, budget, **rules), PEOPLE, seed)
    for _ in range(12 * (BEFORE - 1)):
        w.one_month()
    before, _, _ = live(w, None, 1)
    left = np.zeros(w.n)
    probe = copy.deepcopy(w)                         # sorted by the year to come if nothing changes
    for _ in range(12):
        probe.one_month()
        left += (at_home(probe, left_now(probe)) - probe.child_need) / 12
    member = groups(w, left, ownership.net_wealth(w))
    found, twin = [], None
    for way in ways:
        x = copy.deepcopy(w)
        if way == "other luck":
            x.random_events = np.random.default_rng(900_000 + seed)
            x.random_people = np.random.default_rng(910_000 + seed)
        rows, each, purse = live(x, WAYS[way], YEARS)
        twin = (each, purse) if twin is None else twin
        gained, later = gains(each, twin[0], w.life, member)
        found.append((np.concatenate([before, rows]), gained, later,
                      from_where(purse, twin[1], twin[0][0], w.life, member,
                                 each[3] - twin[0][3]),
                      [x.books_error, x.goods_error, x.money_error]))
    return found


def run_all(a):
    sets, _ = slumps.fitting(2 if a.quick else a.combinations)
    lived = in_parallel(one, [(start, x, i) for i, x in enumerate(sets) for start in STARTS],
                        a.jobs)
    lived = [sum(lived[i:i + len(STARTS)], []) for i in range(0, len(lived), len(STARTS))]
    kinds = ("years", "gained", "later", "purse", "errors")
    np.savez_compressed(SAVED, **{kind: np.array([[run[k] for run in runs] for runs in lived])
                                  for k, kind in enumerate(kinds)})


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.count = {k: z[k] for k in z.files}, len(z["years"])

    def path(self, way, what, start="like Sweden"):
        """combinations x years; the first is the year before the change"""
        return self.z["years"][:, RUNS.index((start, way)), :, SEEN.index(what)]

    def when(self, way, what, first, last, start="like Sweden"):
        """The average of some years, counted from the year when the change begins (1)."""
        return np.nanmean(self.path(way, what, start)[:, first:last + 1], axis=1)

    def gain(self, way, group, what="both", start="like Sweden"):
        return self.z["gained"][:, RUNS.index((start, way)), GROUPS.index(group),
                                GAINS.index(what)]

    def purse(self, way, group, what, start="like Sweden"):
        return self.z["purse"][:, RUNS.index((start, way)), GROUPS.index(group),
                               (PURSE + OWNED).index(what)]

    def holds(self, way, start="like Sweden"):
        """Does it hold together all the way? The worst ten years in a row must."""
        secure, prices = (np.array([self.when(way, k, y, y + 9, start) for y in range(1, 42)])
                          for k in ("secure", "inflation"))
        return stands(secure, prices).all(axis=0)


def table(title, ways, rows, out):
    out(f"  {title:<26}" + "".join(f"{way[-24:]:>24}" for way in ways))
    for name, values, form in rows:
        out(f"  {name[:26]:<26}" + "".join(f"{middle(v, 100, form):>24}" for v in values))


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.17: who pays for the base?\n"
        f"{r.count} combinations of numbers from v0.14; {PEOPLE} people; {BEFORE} years as today, "
        f"then {YEARS} years, {GROWS} of them of change.\n"
        "Simulated. Medians, with the middle 90% in brackets.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money_out = r.z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money_out:.0e}")

    shown = [("secure", 100, ".1f"), ("in work", 100, ".0f"), ("hours", 1, ".3f"),
             ("sold", 1, ".2f"), ("machines", 1, ".2f"), ("inflation", 100, ".1f"),
             ("dear loans", 100, ".1f"), ("public debt", 100, ".0f"), ("tax", 100, ".0f")] + [
        (k, 100, ".1f") for k in MORE[:5]] + [
        ("fund owns", 100, ".0f"), ("fund gives", 100, ".1f"), ("a home costs", 1, ".0f"),
        ("own their home", 100, ".0f"), ("richest tenth", 100, ".0f")]
    for start, (_, _, ways) in STARTS.items():
        for name, first, last in (("the first five years", 1, 5), ("years 23-27", 23, 27),
                                  ("years 41-50", 41, 50)):
            out(f"\nFROM {start.upper()}: {name}")
            out(f"  {'':<28}" + "".join(f"{k[-13:]:>14}" for k, _, _ in shown) + "  falls apart")
            for way in ways:
                out(f"  {way:<28}" + "".join(
                    f"{format(scale * np.median(r.when(way, k, first, last, start)), form):>14}"
                    for k, scale, form in shown)
                    + f"{(~r.holds(way, start)).sum():>8} of {r.count}")
    out("  from work ... from profits: what each tax brings in, % of all pay; a home costs: months "
        "of basic needs;\n  dear loans: interest above the usual, points; fund gives: % of basic "
        "needs per person")

    out("\nWHO GAINS AND WHO LOSES? Goods until 66 (or for 50 years) and what one owns then, "
        "compared with the same person\nwhere nothing changes, in % of that person's goods. "
        "Groups as they were when the change began")
    for start, (_, _, ways) in STARTS.items():
        rows = [(g, [r.gain(way, g, start=start) for way in ways[1:]], "{:+.1f}") for g in GROUPS]
        rows += [(f"{what}, {title}", [r.gain(way, g, what, start) for way in ways[1:]], "{:+.1f}")
                 for title, g in (("everyone", "all"), ("income 1", "income 1"),
                                  ("income 10", "income 10"), ("pay 10", "pay 10"))
                 for what in ("goods", "owns", "first ten", "hours", "insecure before",
                              "insecure after")]
        rows += [(f"{what} 5% or more", [r.gain(way, "all", what, start) for way in ways[1:]],
                  "{:.0f}") for what in ("lose", "gain")]
        rows += [(what, [r.z["later"][:, RUNS.index((start, way)), k] for way in ways[1:]],
                  "{:+.1f}") for k, what in enumerate(("later: goods", "later: own"))]
        table(f"from {start}"[:26], ways[1:], rows, out)
    out("  later: those who turn 20 after the change has begun, all together")

    out("\nCOMPARED WITH THE CHANGE PAID FOR BY WORK, points")
    for start, (_, _, ways) in STARTS.items():
        rows = [(g, [r.gain(way, g, start=start) - r.gain("work", g, start=start)
                     for way in ways[2:]], "{:+.1f}") for g in GROUPS]
        table(f"from {start}"[:26], ways[2:], rows, out)

    out("\nWHERE DOES IT COME FROM? The change in each kind of money, in % of the goods people "
        "would have bought")
    for group in ("income 1", "pay 1", "income 5", "income 10", "all", *GROUPS[-2:]):
        ways = STARTS["like Sweden"][2][1:]
        rows = [(what, [r.purse(way, group, what) for way in ways], "{:+.1f}")
                for what in PURSE + OWNED]
        table(group, ways, rows, out)

    keeps = {way: 1 - r.when(way, "tax", 26, 50) for way in ("work", "high pay")}
    keeps["high pay"] = keeps["high pay"] - HIGH["top_tax"]
    out("\nHIGH PAY: what the best paid keep of the last krona earned, years 26-50: "
        + ", ".join(f"{way} {middle(x, 100, '{:.0f}')}%" for way, x in keeps.items()))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    r = Results(z)
    names = {"work": "Work", "high pay": "+ high pay", "mild on low pay": "+ milder on low pay",
             "land": "+ land", "estates": "+ estates", "profits": "+ profits",
             "all four": "+ all four", "mild and estates": "+ milder, and estates",
             "... half slips away": "all four, half slips away",
             "... owners invest less": "all four, owners invest less",
             "... without the fund": "all four, no fund",
             "... and a job guarantee": "all four, job guarantee",
             "... and a higher base": "all four, base 80%"}
    fig = plt.figure(figsize=(7.2, 7.9))
    grid = fig.add_gridspec(2, 20, height_ratios=[1, 1.45], hspace=0.62)
    tenths = np.arange(1, 11)
    lines = {"work": ("#222222", "o", "-"), "mild on low pay": ("#257de0", "s", "--"),
             "estates": ("#1a7f5a", "^", "-."), "land": ("#b93c07", "D", ":")}

    ax = fig.add_subplot(grid[0, :9])
    for way, (color, marker, line) in lines.items():
        ax.plot(tenths, [100 * np.median(r.gain(way, f"income {k}")) for k in tenths],
                color=color, marker=marker, ls=line, ms=4, lw=1.5, label=names[way])
    ax.axhline(0, color="#999", lw=0.8)
    ax.set(xticks=[1, 5, 10], xticklabels=["poorest\ntenth", "5th", "best-off\ntenth"],
           ylabel="% of what they would have bought")
    ax.set_title("a  What each tenth gains or loses")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")

    ax = fig.add_subplot(grid[0, 14:])
    taxes = {"from work": ("#8a8a8a", "work"), "from high pay": ("#257de0", "higher pay"),
             "from land": ("#b93c07", "land"), "from estates": ("#1a7f5a", "estates"),
             "from profits": ("#e0a32e", "profits")}
    shown = ["today"] + list(names)[:8]
    left = np.zeros(len(shown))
    for what, (color, text) in taxes.items():
        size = np.array([100 * np.median(r.when(way, what, 41, 50)) for way in shown])
        ax.barh(range(len(shown)), size, left=left, color=color, label=text, height=0.7,
                edgecolor="white", linewidth=0.6)
        left += size
    ax.set(yticks=range(len(shown)), yticklabels=["Nothing changes"] + list(names.values())[:8],
           xlabel="% of all pay, years 41\u201350")
    ax.invert_yaxis()
    ax.set_title("b  What each tax brings in", x=-0.92)
    ax.legend(frameon=False, fontsize=7.5, ncols=3, loc="upper center", handlelength=1,
              bbox_to_anchor=(0.05, -0.24), columnspacing=1)

    who = {"income 1": "poorest\ntenth", "pay 1": "lowest\npaid",
           "income 5": "5th\ntenth", "income 10": "best-off\ntenth",
           "wealth 10": "wealth-\niest", "tenants": "tenants", "home owners": "home\nowners",
           "aged 50-61": "aged\n50\u201361", "all": "all", None: "come\nlater*"}
    ax = fig.add_subplot(grid[1, 5:])
    later = {way: r.z["later"][:, RUNS.index(("like Sweden", way)), 0] for way in names}
    cells = np.array([[100 * np.median(r.gain(way, g) if g else later[way]) for g in who]
                      for way in names])
    ax.imshow(cells, cmap="RdBu", vmin=-25, vmax=25, aspect="auto")
    for (y, x), value in np.ndenumerate(cells):
        words = "0" if abs(value) < 0.5 else f"{value:+.0f}".replace("-", "\u2212")
        ax.text(x, y, words, ha="center", va="center", fontsize=7.5,
                color="white" if abs(value) > 13 else "#222")
    ax.set(yticks=range(len(names)), yticklabels=names.values(), xticks=range(len(who)),
           xticklabels=who.values())
    ax.tick_params(length=0, top=True, labeltop=True, bottom=False, labelbottom=False)
    ax.spines[:].set_visible(False)
    ax.set_title("c  Gain or loss for some groups, in %", pad=40, x=-0.36)
    note = ("* those who are 20 after the change has begun, only what they buy. The others: "
            "until 66 or for 50 years,\n  and what they own then. All compared with the same "
            "people where nothing changes.")
    ax.text(-4.6, len(names) - 0.1, note, fontsize=7, color="#444", va="top")
    for ax in fig.axes[:2]:
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=24)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v017_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v017_who_pays.png")
