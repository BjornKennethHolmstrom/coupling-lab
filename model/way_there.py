"""The way there: a fund that buys shares and a base that grows, and who gains and loses. (v0.16)

    python3 way_there.py            all of it (about 11 minutes on 2 cores)
    python3 way_there.py --quick    a rough look
    python3 way_there.py --redraw   tables and figure from saved results

v0.15 compared societies that had always been as they were. Here each society first lives for 50
years with rules like Sweden's. Then it changes, a little every year for 25 years: a fund takes over
half of the companies for everyone, and a base income grows to 60% of basic needs. We follow it for
50 years beside a twin with the same people and the same luck where nothing changes.

Who gains and who loses? For each person alive when the change begins we add up all goods they buy
until they are 66 (or the 50 years are over), and what they own at the end, and compare with the
same person in the twin. Numbers are those of slumps.py, unchanged.
"""
import argparse
import copy
import os

import numpy as np

import check
import slumps
from coupling import companies, ownership
from coupling.care import LIFE
from coupling.measure import public_money
from coupling.rules import rules_for
from coupling.world import World
from sharing import FILLED, stands
from slumps import BARE, JOBS, PEOPLE, SWEDISH
from unpaid_care import in_parallel
from who_decides import middle

BEFORE, YEARS, GROWS = 50, 50, 25                    # years: to settle, to follow, of change
BASE = 0.60                                          # share of basic needs, when it has grown
FUND = {"fund": "new", "fund_goal": 0.5, "fund_years": GROWS}
FLAT = {"base": "flat"}                              # the same to all, and other support stays
NEED = {"base": "by need"}                           # other support only fills it up
PAYS = {"fund_pays": True}                           # what the fund gives pays part of the base
WAYS = {
    "today": {},
    "fund": FUND,
    "base": FLAT,
    "fund + flat base": {**FUND, **FLAT, **PAYS},
    "fund + base by need": {**FUND, **NEED, **PAYS},
    "... shares bought": {**FUND, **FLAT, **PAYS, "fund": "bought"},
    "... from estates": {**FUND, **FLAT, **PAYS, "fund": "estates"},
    "... all at once": {**FUND, **FLAT, **PAYS, "years": 0},
    "... in ten years": {**FUND, **FLAT, **PAYS, "years": 10, "fund_years": 10},
    "... owners hold back": {**FUND, **FLAT, **PAYS, "fund_scares": 0.25},
    "... half of it to workers": {**FUND, **FLAT, **PAYS, "fund_goal": 0.25,
                                  "fund_workers": 0.25},
    "... and a job guarantee": {**FUND, **FLAT, **PAYS, **JOBS},
    "... taxes come later": {**FUND, **FLAT, **PAYS, "planned": False},
    "other luck": {"other_luck": True},              # nothing changes but chance
}
STARTS = {"like Sweden": ({}, SWEDISH, list(WAYS)),
          "by resources": ({}, "by resources", ["today", "fund", "base", "fund + flat base",
                                                "fund + base by need"]),
          "hardly any safety net": (BARE, SWEDISH, ["today", "fund", "base", "fund + flat base",
                                                    "fund + base by need"])}
RUNS = [(start, way) for start, (_, _, ways) in STARTS.items() for way in ways]

SEEN = ["secure", "in work", "hours", "sold", "tax", "inflation", "public debt", "dear loans",
        "richest tenth", "enforced", "asks for help", "public money", "fund owns", "fund gives",
        "base", "companies worth", "machines", "unwell",
        # money left after housing, each month: averages of groups as they are that year
        "left: richest tenth", "left: middle", "left: poorest fifth", "left: tenants",
        "left: in work", "left: without work",
        # what people own, in months of basic needs, without their part of the fund
        "owns: richest tenth", "owns: next 40%", "owns: poorer half", "owns: tenants",
        "owns: in work", "fund: each person's part"]
GROUPS = (["all"] + [f"income {k}" for k in range(1, 11)] + [f"wealth {k}" for k in range(1, 11)]
          + [f"pay {k}" for k in range(1, 11)]
          + ["tenants", "home owners", "without work", "aged 20-34", "aged 35-49", "aged 50-61"])
# compared with the twin: goods, what they own, both, for the one in the middle, and how many lose
# or gain; goods in the first ten years; goods in the worst year of the rest of their working life;
# hours of paid work; and months without secure basics, of 100 (the last two: before and after)
GAINS = ["goods", "owns", "both", "median", "lose", "gain", "first ten", "worst year", "hours",
         "insecure before", "insecure after"]
CLEAR = 0.05                                         # ... a person loses or gains if by 5% or more
SAVED = "v016_scores.npz"


def change(w, way, year):
    """The rules for this year of the change (0 = the first)."""
    way = dict(way)
    kind, years = way.pop("base", None), way.pop("years", GROWS)
    planned = way.pop("planned", True)
    way.pop("other_luck", None)
    goal = way.pop("goal", BASE)
    part = 1.0 if years == 0 else min(1.0, (year + 1) / years)
    if kind:
        way.update(guarantee=goal * part, withdrawal=0.0, guarantee_first="assistance")
    if kind == "by need":
        way["guarantee_first"] = True
        if part >= 0.5:                              # half-way, nobody has to look for work
            way.update({k: v for k, v in FILLED.items() if k not in ("guarantee", "tax")})
    if years == 0 and "fund" in way:
        way["fund_years"] = 1 / 12                   # all in the first month
    old, w.s = w.s, w.s.with_changes(**way)
    w.rules = rules_for(w.s)
    if planned:
        w.tax = float(np.clip(w.tax + costs_more(w, old), 0.0, w.s.tax_max))


def costs_more(w, old):
    """How much must the tax on work rise to pay for this year's step? An estimate made in
    advance, as if everyone went on working as before. The budget rule corrects it later."""
    s = w.s
    more = (s.guarantee - old.guarantee) * float(w.need_alike.sum())
    takes = min(companies.still_to_take(w), (s.fund_goal + s.fund_workers) / max(s.fund_years, 1))
    if s.fund_pays and s.guarantee > 0 and s.fund != "estates":      # more owned, more paid
        goal = s.fund_goal + s.fund_workers
        more -= takes * s.fund_goal / goal * w.yearly_profit / 12 * w.price
    if s.fund == "bought":                               # the shares to buy: from the first year
        price = companies.value(w) / max(companies.parts(w)[0], 1e-9)
        begins, ends = old.fund != "bought", takes == 0 and w.pays_for_shares
        more += takes * price / 12 if begins else 0.0
        w.tax -= w.pays_for_shares if ends else 0.0
        w.pays_for_shares = (0.0 if ends else takes * price / 12 / pay_sum(w) if begins
                             else w.pays_for_shares)
    return more / pay_sum(w)


def pay_sum(w):
    return max(w.private_wages + w.jg_cost, 1e-9)


def left_now(w):
    """What people have to live on when tax and housing are paid, in months of basic needs."""
    return (w.earnings + w.support + w.other_income - w.home_cost) / w.price


def fund_worth(w):
    """The fund's part of the companies, each person's share of it, in months of needs."""
    if not w.s.companies or w.all_own == 0:
        return 0.0
    wanted = max(0.02, w.s.share_yield + 0.5 * w.rate_gap_long)
    return w.all_own * w.yearly_profit / wanted / w.n


def average(x, who):
    return x[who].mean() if who.any() else np.nan


def look(w, left, owns, work):
    """One row for a year: how society is doing, and groups as they are now."""
    made = max(12 * w.output_value, 1e-9)
    by_wealth, by_left = np.argsort(np.argsort(owns)) / w.n, np.argsort(np.argsort(left)) / w.n
    rents = ~w.owns_home
    rich = np.sort(owns)
    return [w.secure().mean(), (w.employed | w.in_jg).mean(),
            w.hours.mean() + w.s.jg_hours * w.in_jg.mean(), w.sold / w.n, w.tax, 12 * w.inflation,
            w.debt / made, w.rate_gap, rich[-(w.n // 10):].sum() / max(rich.sum(), 1e-9),
            w.enforced.mean(), w.on_benefit.mean(), public_money(w) / w.n, w.all_own,
            w.for_all / w.price, w.s.guarantee, companies.value(w) / made, w.machines,
            w.unwell.mean(),
            average(left, by_wealth >= 0.9), average(left, abs(by_wealth - 0.5) < 0.1),
            average(left, by_left < 0.2), average(left, rents), average(left, work),
            average(left, ~work),
            average(owns, by_wealth >= 0.9), average(owns, (by_wealth >= 0.5) & (by_wealth < 0.9)),
            average(owns, by_wealth < 0.5), average(owns, rents), average(owns, work),
            fund_worth(w)]


def live(w, way, years):
    """Live on with a way of changing. Rows for society; and for each person and year: goods, hours
    of work, months without secure basics, and what they own at the end of the year."""
    rows, each = [], np.zeros((4, years, w.n))
    for year in range(years):
        if way is not None:
            change(w, way, year)
        seen = []
        for _ in range(12):
            w.one_month()
            each[:3, year] += w.goods_each, w.hours + w.s.jg_hours * w.in_jg, ~w.secure()
            owns = ownership.net_wealth(w)
            seen.append(look(w, left_now(w), owns, w.employed | w.in_jg))
        each[3, year] = owns
        rows.append(np.nanmean(seen, axis=0))
    return np.array(rows), each


def at_home(w, x):
    """Couples share: the average of the two."""
    return np.where(w.apart, x, (x + x[np.arange(w.n) ^ 1]) / 2)


def groups(w, left, owns):
    """Who belongs where when the change begins? One row of yes or no per group."""
    def tenth(x):
        return np.argsort(np.argsort(x)) * 10 // w.n + 1
    income, wealth, work = tenth(left), tenth(at_home(w, owns)), w.employed | w.in_jg
    pay = tenth(at_home(w, w.wage))
    age = 20 + w.life / 12
    return np.array([np.ones(w.n, bool)] + [income == k for k in range(1, 11)]
                    + [wealth == k for k in range(1, 11)] + [pay == k for k in range(1, 11)]
                    + [~w.owns_home, w.owns_home, ~work, age < 35, (age >= 35) & (age < 50),
                       (age >= 50) & (age < 62)])


def gains(each, twin, life, member):
    """Compared with the twin, until 66 or for as long as we follow them. The oldest, who have less
    than four years left, are not counted. Then the same for all who come after them."""
    (goods, hours, insecure, wealth), (goods0, hours0, insecure0, wealth0) = each, twin
    n, years = len(life), len(goods)
    stay = np.minimum((LIFE - life) // 12, years)            # whole years before they are 66
    here = np.arange(years)[:, None] < stay
    usual, more = (goods0 * here).sum(axis=0), ((goods - goods0) * here).sum(axis=0)
    owns = (wealth - wealth0)[np.maximum(stay - 1, 0), np.arange(n)]
    worst, worst0 = (np.where(here, x, np.inf).min(axis=0) for x in (goods, goods0))
    months = 12 * here.sum(axis=0)
    rows = []
    for who in member:
        k = who & (stay >= 4)
        if not k.any():
            rows.append([np.nan] * len(GAINS))
            continue
        one, all_of_it = (more + owns)[k] / np.maximum(usual[k], 1.0), usual[k].sum()
        rows.append([more[k].sum() / all_of_it, owns[k].sum() / all_of_it,
                     (more + owns)[k].sum() / all_of_it, np.median(one),
                     (one < -CLEAR).mean(), (one > CLEAR).mean(),
                     ((goods - goods0) * here)[:10, k].sum() / (goods0 * here)[:10, k].sum(),
                     worst[k].sum() / worst0[k].sum() - 1,
                     (hours * here)[:, k].sum() / (hours0 * here)[:, k].sum() - 1,
                     (insecure0 * here)[:, k].sum() / months[k].sum(),
                     (insecure * here)[:, k].sum() / months[k].sum()])
    after = np.arange(years)[:, None] > stay                 # those who are 20 during the change
    later = [((goods - goods0) * after).sum() / (goods0 * after).sum(),
             (wealth - wealth0)[-1][stay < years - 1].sum() / (goods0 * after).sum()]
    return np.array(rows), later


def one(job):
    """All ways from one start, for one combination of numbers."""
    start, numbers, seed = job
    rules, purse, ways = STARTS[start]
    w = World(slumps.build(numbers, purse, **rules), PEOPLE, seed)
    for _ in range(12 * (BEFORE - 1)):
        w.one_month()
    before, _ = live(w, None, 1)
    left = np.zeros(w.n)
    probe = copy.deepcopy(w)                         # incomes are sorted by the year to come ...
    for _ in range(12):                              # ... if nothing changes
        probe.one_month()
        left += (at_home(probe, left_now(probe)) - probe.child_need) / 12
    member = groups(w, left, ownership.net_wealth(w))
    found, twin = [], None
    for way in ways:
        x = copy.deepcopy(w)
        if way == "other luck":
            x.random_events = np.random.default_rng(900_000 + seed)
            x.random_people = np.random.default_rng(910_000 + seed)
        rows, each = live(x, WAYS[way], YEARS)
        twin = each if twin is None else twin
        gained, later = gains(each, twin, w.life, member)
        found.append((np.concatenate([before, rows]), gained, later,
                      [x.books_error, x.goods_error, x.money_error]))
    return found


def run_all(a):
    sets, _ = slumps.fitting(2 if a.quick else a.combinations)
    lived = in_parallel(one, [(start, x, i) for i, x in enumerate(sets) for start in STARTS],
                        a.jobs)
    lived = [sum(lived[i:i + len(STARTS)], []) for i in range(0, len(lived), len(STARTS))]
    years, gained, later, errors = (np.array([[run[k] for run in runs] for runs in lived])
                                    for k in range(4))
    np.savez_compressed(SAVED, years=years, gained=gained, later=later, errors=errors)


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

    def holds(self, way, start="like Sweden"):
        """Does it hold together all the way? The worst ten years in a row must."""
        secure, prices = (np.array([self.when(way, k, y, y + 9, start) for y in range(1, 42)])
                          for k in ("secure", "inflation"))
        return stands(secure, prices).all(axis=0)


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.16: the way there\n"
        f"{r.count} combinations of numbers from v0.14; {PEOPLE} people; {BEFORE} years as today, "
        f"then {YEARS} years, {GROWS} of them of change.\n"
        "Simulated. Medians, with the middle 90% in brackets.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    shown = [("secure", 100, ".1f"), ("in work", 100, ".0f"), ("sold", 1, ".2f"),
             ("tax", 100, ".0f"), ("inflation", 100, ".1f"), ("public debt", 100, ".0f"),
             ("dear loans", 100, ".1f"), ("richest tenth", 100, ".0f"),
             ("asks for help", 100, ".1f"), ("fund owns", 100, ".0f"), ("fund gives", 100, ".1f"),
             ("machines", 1, ".2f"), ("left: richest tenth", 1, ".2f"), ("left: middle", 1, ".2f"),
             ("left: poorest fifth", 1, ".2f"), ("left: tenants", 1, ".2f"),
             ("left: in work", 1, ".2f"), ("left: without work", 1, ".2f"),
             ("owns: richest tenth", 1, ".0f"), ("owns: next 40%", 1, ".0f"),
             ("owns: poorer half", 1, ".1f"), ("fund: each person's part", 1, ".1f")]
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
    out("  left: money after tax and housing, months of basic needs per person; owns: what each "
        "person owns, months of needs;\n  groups as they are that year. falls apart: at some time "
        "in the 50 years, ten years with prices up 10% a year\n  or more, or fewer than 60 of "
        "100 secure")

    out("\nWHO GAINS AND WHO LOSES? Goods until 66 (or for 50 years) and what one owns then, "
        "compared with the same person\nwhere nothing changes, in % of that person's goods. "
        "Groups as they were when the change began")
    for start, (_, _, ways) in STARTS.items():
        out(f"  from {start}")
        out(f"  {'':<26}" + "".join(f"{way[-24:]:>27}" for way in ways[1:]))
        for group in GROUPS:
            out(f"  {group:<26}" + "".join(
                f"{middle(r.gain(way, group, start=start), 100, '{:+.1f}'):>27}"
                for way in ways[1:]))
        for title, group in (("everyone", "all"), ("income 1", "income 1"),
                             ("income 5", "income 5"), ("income 10", "income 10")):
            for what in GAINS[6:]:
                out(f"  {(what + ', ' + title)[:26]:<26}" + "".join(
                    f"{middle(r.gain(way, group, what, start), 100, '{:+.1f}'):>27}"
                    for way in ways[1:]))
        for what in ("lose", "gain"):
            out(f"  {what + ' 5% or more':<26}" + "".join(
                f"{middle(r.gain(way, 'all', what, start), 100, '{:.0f}'):>27}"
                for way in ways[1:]))
        out(f"  {'they own':<26}" + "".join(
            f"{middle(r.gain(way, 'all', 'owns', start), 100, '{:+.1f}'):>27}" for way in ways[1:]))
        for k, what in enumerate(("later: goods", "later: own")):
            out(f"  {what:<26}" + "".join(
                f"{middle(r.z['later'][:, RUNS.index((start, way)), k], 100, '{:+.1f}'):>27}"
                for way in ways[1:]))
    out("  later: those who turn 20 after the change has begun, all together. first ten: goods in "
        "the first ten years.\n  worst year: goods in the worst year; the poorest are chosen in a "
        "bad year, so theirs gets better by chance, too: see other luck")

    sets, _ = slumps.fitting(r.count)
    yields = np.array([x["share_yield"] for x in sets]) + 0.5 * r.when("today", "dear loans", 1, 50)
    half = np.log(2) / (0.2 * yields / 0.7)
    out("\nMEIDNER'S RECKONING: with new shares worth 20% of the profits before tax each year, "
        f"half of the\n  companies belong to the fund after {middle(half, 1, '{:.0f}')} years. "
        "Meidner's own figure was 20 to 35 years, depending on profits")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, grey = "#257de0", "#b93c07", "#6b6b6b"
    r = Results(z)
    fig = plt.figure(figsize=(7.2, 8.8))
    grid = fig.add_gridspec(3, 4, height_ratios=[1.15, 0.95, 1.4], hspace=0.68, wspace=0.42)
    tenths = np.arange(1, 11)
    ways = {"fund": (grey, "s", ":", "only the fund"),
            "fund + flat base": (blue, "o", "-", "fund and flat base"),
            "fund + base by need": (red, "D", "--", "fund and base by need")}

    ax = fig.add_subplot(grid[0, :2])
    for way, (color, marker, line, text) in ways.items():
        ax.plot(tenths, [100 * np.median(r.gain(way, f"income {k}")) for k in tenths],
                color=color, marker=marker, ls=line, ms=4, lw=1.5, label=text)
    ax.axhline(0, color="#999", lw=0.8)
    ax.set(xticks=[1, 5, 10], xticklabels=["poorest\ntenth", "5th", "best-off\ntenth"],
           ylabel="% of what they would have bought")
    ax.set_title("a  What each tenth gains or loses")
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")

    ax = fig.add_subplot(grid[0, 2:])
    for k, (what, color, text) in enumerate((("insecure before", grey, "nothing changes"),
                                             ("insecure after", blue, "fund and flat base"))):
        ax.bar(tenths + 0.4 * k - 0.2, [100 * np.median(r.gain("fund + flat base", f"income {t}",
                                                               what)) for t in tenths],
               0.38, color=color, label=text)
    ax.set(xticks=[1, 5, 10], xticklabels=["poorest\ntenth", "5th", "best-off\ntenth"],
           ylabel="months of 100")
    ax.set_title("b  Time without secure basics")
    ax.legend(frameon=False, fontsize=7.5)

    paths = {"left: poorest fifth": "Poorest fifth", "left: tenants": "Tenants",
             "left: in work": "In work", "left: richest tenth": "Richest tenth"}
    years = np.arange(YEARS + 1)
    for k, (what, title) in enumerate(paths.items()):
        ax = fig.add_subplot(grid[1, k])
        x = np.median(r.path("today", what), axis=0)
        ax.plot(years, x, color="#222", lw=1.2, label="nothing changes")
        for way, (color, _, line, _) in ways.items():
            ax.plot(years, np.median(r.path(way, what), axis=0), color=color, ls=line, lw=1.4)
        ax.set(xticks=[0, 25, 50], xlabel="year", ylim=(0, None))
        ax.set_title(("c  " if k == 0 else "") + title)
        if k == 0:
            ax.set_ylabel("left after tax and housing,\nmonths of basic needs")
            ax.text(1, 0.03, "black: nothing changes", fontsize=6.8, color="#222")

    shown = {"fund": "Only the fund, new shares", "base": "Only a flat base",
             "fund + flat base": "Both, new shares", "... shares bought": "... shares are bought",
             "... from estates": "... shares from estates", "... in ten years": "... in ten years",
             "... all at once": "... all at once",
             "... owners hold back": "... owners invest less",
             "... half of it to workers": "... half of it to workers",
             "... and a job guarantee": "... and a job guarantee",
             "fund + base by need": "Both, base by need"}
    who = {"income 1": "poorest\ntenth", "income 5": "5th\ntenth", "income 10": "best-off\ntenth",
           "wealth 10": "wealthiest\ntenth", "aged 20-34": "aged\n20\u201334",
           "aged 50-61": "aged\n50\u201361", "all": "all"}
    ax = fig.add_subplot(grid[2, 1:])
    table = np.array([[100 * np.median(r.gain(way, g)) for g in who] for way in shown])
    ax.imshow(table, cmap="RdBu", vmin=-25, vmax=25, aspect="auto")
    for (y, x), value in np.ndenumerate(table):
        words = "0" if abs(value) < 0.5 else f"{value:+.0f}".replace("-", "\u2212")
        ax.text(x, y, words, ha="center", va="center", fontsize=7.5,
                color="white" if abs(value) > 15 else "#222")
    ax.set(yticks=range(len(shown)), yticklabels=shown.values(), xticks=range(len(who)),
           xticklabels=who.values())
    ax.tick_params(length=0, top=True, labeltop=True, bottom=False, labelbottom=False)
    ax.spines[:].set_visible(False)
    ax.set_title("d  Gain or loss for some groups, in %", pad=30, x=-0.42)
    for ax in fig.axes[:-1]:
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
    with open("v016_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v016_way.png")
