"""What is left of the change when owners can leave? (v0.17.1)

    python3 other_countries.py            all of it (about 30 minutes on 2 cores)
    python3 other_countries.py --quick    a rough look
    python3 other_countries.py --redraw   tables and figure from saved results

Until now our society had been alone in the world, so its owners had nowhere to go. Now a third of
what is made is sold abroad, and as much is bought there. The krona gets weaker when money wants to
leave. Savers can place their money abroad, and companies put their new machines where owners can
keep more of what they give.

The changes are those of who_pays.py: a base income of 60% that grows for 25 years, a fund that
takes over half of the companies, and different taxes to pay for it. Each person is compared with
the same person in a society with the same neighbours where nothing changes.
"""
import argparse
import copy
import os

import numpy as np

import check
import slumps
import way_there
import who_pays
from coupling import companies, ownership
from coupling.world import World
from sharing import stands
from slumps import PEOPLE, SWEDISH
from unpaid_care import in_parallel
from way_there import BEFORE, FLAT, GAINS, GROWS, YEARS, at_home, gains, left_now
from who_decides import middle
from who_pays import ALL, BOTH, ESTATES, GROUPS, HOMES, LAND, MILD, PROFITS

WAYS = {"today": {},
        "base": FLAT,                                # no fund, and a tax on work pays
        "work": BOTH,                                # the fund as well: the change of v0.16
        "profits": {**BOTH, **PROFITS},              # ... and profits are taxed more
        "land": {**BOTH, **LAND},
        "all four": {**BOTH, **ALL},
        "mild on low pay": {**BOTH, **MILD},
        "estates": {**BOTH, **ESTATES}}
MOST = ["today", "base", "work", "profits", "land", "all four"]
FEW = ["today", "work", "all four"]
ALONE = {**HOMES, "pay_follows": 1.0}
TRADE = {**ALONE, "trade": 0.35}
MOVES = {**TRADE, "money_moves": 10.0, "invest_moves": 0.25}
EASILY = {**TRADE, "money_moves": 30.0, "invest_moves": 0.5}
AFRAID = 0.02                                        # extra return that owners want at first ...
CALM_AFTER = 10                                      # ... which is gone after this many years
WORLDS = {"alone": (ALONE, SWEDISH, list(WAYS)),
          "trade": (TRADE, SWEDISH, ["today", "work", "profits", "land"]),
          "owners can leave": (MOVES, SWEDISH, list(WAYS)),
          "... easily": (EASILY, SWEDISH, MOST),
          "... and are afraid": (MOVES, SWEDISH, MOST),
          "all do the same": ({**MOVES, "together": True}, SWEDISH, MOST),
          "fixed krona": ({**MOVES, "krona": "fixed"}, SWEDISH, FEW),
          "fixed, afraid": ({**MOVES, "krona": "fixed"}, SWEDISH, FEW),
          "by resources": (MOVES, "by resources", FEW),
          "by resources, afraid": (MOVES, "by resources", FEW)}
RUNS = [(world, way) for world, (_, _, ways) in WORLDS.items() for way in ways]
MORE = ["the krona", "owed abroad", "savings abroad", "worse here", "sold abroad", "bought abroad",
        "goods", "pay", "pay share"]
SEEN = who_pays.SEEN + MORE
SAVED = "v0171_scores.npz"


def more(w):
    year = 12 * max(w.output_value, 1e-9)
    there = float((w.away * w.weak * w.price).sum())
    made = max(w.output, 1e-9)
    return [w.weak, w.outside / year, there / max(there + float(w.savings.sum()), 1e-9),
            companies.worse_here(w), w.exports / made, w.imports / made,
            w.goods_each.mean(), w.wage_level / w.price, w.private_wages / w.output_value]


def changing(afraid):
    """The rules year by year, in a world where owners may be afraid of what is to come."""
    def change(w, way, year):
        if afraid and way:
            w.s = w.s.with_changes(fear=AFRAID * max(0.0, 1 - year / CALM_AFTER))
        who_pays.change(w, way, year)
    return change


def one(job):
    """All ways in one world, for one combination of numbers."""
    world, numbers, seed = job
    rules, budget, ways = WORLDS[world]
    w = World(slumps.build(numbers, budget, **rules), PEOPLE, seed)
    for _ in range(12 * (BEFORE - 1)):
        w.one_month()
    before, _, _ = who_pays.live(w, None, 1, more=more)
    left = np.zeros(w.n)
    probe = copy.deepcopy(w)                         # sorted by the year to come if nothing changes
    for _ in range(12):
        probe.one_month()
        left += (at_home(probe, left_now(probe)) - probe.child_need) / 12
    member = who_pays.groups(w, left, ownership.net_wealth(w))
    found, twin = [], None
    for way in ways:
        x = copy.deepcopy(w)
        rows, each, _ = who_pays.live(x, WAYS[way], YEARS, changing("afraid" in world), more)
        twin = each if twin is None else twin
        gained, later = gains(each, twin, w.life, member)
        found.append((np.concatenate([before, rows]), gained, later,
                      [x.books_error, x.goods_error, x.money_error]))
    return found


def run_all(a):
    sets, _ = slumps.fitting(2 if a.quick else a.combinations)
    lived = in_parallel(one, [(world, x, i) for i, x in enumerate(sets) for world in WORLDS],
                        a.jobs)
    lived = [sum(lived[i:i + len(WORLDS)], []) for i in range(0, len(lived), len(WORLDS))]
    np.savez_compressed(SAVED, **{kind: np.array([[run[k] for run in runs] for runs in lived])
                                  for k, kind in enumerate(("years", "gained", "later", "errors"))})


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.count = {k: z[k] for k in z.files}, len(z["years"])

    def path(self, world, way, what):
        """combinations x years; the first is the year before the change"""
        return self.z["years"][:, RUNS.index((world, way)), :, SEEN.index(what)]

    def when(self, world, way, what, first, last):
        """The average of some years, counted from the year when the change begins (1)."""
        return np.nanmean(self.path(world, way, what)[:, first:last + 1], axis=1)

    def more(self, world, way, what, first, last, other="today"):
        """How much more than with other rules in the same world? 0.05 = 5%"""
        return (self.when(world, way, what, first, last)
                / self.when(world, other, what, first, last) - 1)

    def gain(self, world, way, group, what="both"):
        return self.z["gained"][:, RUNS.index((world, way)), GROUPS.index(group),
                                GAINS.index(what)]

    def later(self, world, way):
        return self.z["later"][:, RUNS.index((world, way)), 0]

    def holds(self, world, way):
        """Does it hold together all the way? The worst ten years in a row must."""
        secure, prices = (np.array([self.when(world, way, k, y, y + 9) for y in range(1, 42)])
                          for k in ("secure", "inflation"))
        return stands(secure, prices).all(axis=0)


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.17.1: when owners can leave\n"
        f"{r.count} combinations of numbers from v0.14; {PEOPLE} people; {BEFORE} years as today, "
        f"then {YEARS} years, {GROWS} of them of change.\n"
        "Simulated. Medians, with the middle 90% in brackets.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")
    shown = [("secure", 100, ".1f"), ("in work", 100, ".0f"), ("sold", 1, ".2f"),
             ("machines", 1, ".2f"), ("tax", 100, ".0f"), ("inflation", 100, ".1f"),
             ("dear loans", 100, ".1f"), ("public debt", 100, ".0f")] + [
        (k, 100, ".1f") for k in who_pays.MORE[:5]] + [("fund gives", 100, ".1f"),
                                                      ("own their home", 100, ".0f")] + [
        (k, 100, ".1f") for k in MORE]
    for name, first, last in (("years 1-10", 1, 10), ("years 23-27", 23, 27),
                              ("years 41-50", 41, 50)):
        out(f"\nSOCIETY, {name}")
        out(f"  {'':<34}" + "".join(f"{k[-13:]:>14}" for k, _, _ in shown) + "  falls apart")
        for world, way in RUNS:
            out(f"  {world + ': ' + way:<34}" + "".join(
                f"{format(scale * np.median(r.when(world, way, k, first, last)), form):>14}"
                for k, scale, form in shown) + f"{(~r.holds(world, way)).sum():>8} of {r.count}")
    out("  the krona: 100 = the usual, 103 = 3% weaker; owed abroad: % of a year's production; "
        "worse here: how much less owners keep\n  of what a new machine gives than in other "
        "countries, %; sold and bought abroad: % of what is made")

    out("\nCOMPARED WITH THE SAME WORLD WHERE NOTHING CHANGES, %")
    for name, first, last in (("years 1-10", 1, 10), ("years 23-27", 23, 27),
                              ("years 41-50", 41, 50)):
        out(f"  {name:<34}{'sold':>24}{'goods':>24}{'machines':>24}{'pay':>24}"
            f"{'the krona':>24}")
        for world, way in RUNS:
            if way != "today":
                out(f"  {world + ': ' + way:<34}" + "".join(
                    f"{middle(r.more(world, way, k, first, last), 100, '{:+.1f}'):>24}"
                    for k in ("sold", "goods", "machines", "pay", "the krona")))

    out("\nWHO GAINS AND WHO LOSES? As in v0.16 and v0.17, in % of each person's goods")
    for way in list(WAYS)[1:]:
        worlds = [world for world, (_, _, ways) in WORLDS.items() if way in ways]
        rows = [(g, [r.gain(world, way, g) for world in worlds], "{:+.1f}") for g in GROUPS]
        rows += [(f"{what}, {title}", [r.gain(world, way, g, what) for world in worlds], "{:+.1f}")
                 for title, g in (("all", "all"), ("income 1", "income 1"),
                                  ("wealth 10", "wealth 10"))
                 for what in ("goods", "owns", "first ten", "hours", "insecure before",
                              "insecure after")]
        rows += [("lose 5% or more", [r.gain(world, way, "all", "lose") for world in worlds],
                  "{:.0f}"),
                 ("later: goods", [r.later(world, way) for world in worlds], "{:+.1f}")]
        who_pays.table(way, worlds, rows, out)


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    r = Results(z)
    fig = plt.figure(figsize=(7.2, 7.4))
    grid = fig.add_gridspec(2, 20, height_ratios=[1, 1.25], hspace=0.62)
    lines = {("alone", "profits"): ("#8a8a8a", ":", "the country is alone"),
             ("owners can leave", "profits"): ("#e0a32e", "--", "owners can leave"),
             ("... easily", "profits"): ("#b93c07", "-", "... easily"),
             ("... easily", "work"): ("#257de0", "-.", "... easily, only work pays")}
    years = np.arange(1, YEARS + 1)
    for k, (what, title) in enumerate((("machines", "a  Machines"), ("pay", "b  Pay for an hour"),
                                       ("goods", "c  What people can buy"))):
        ax = fig.add_subplot(grid[0, 7 * k:7 * k + 6])
        for (world, way), (color, line, text) in lines.items():
            change = r.path(world, way, what)[:, 1:] / r.path(world, "today", what)[:, 1:] - 1
            smooth = [np.median(change[:, max(0, y - 2):y + 3].mean(axis=1)) for y in range(YEARS)]
            ax.plot(years, 100 * np.array(smooth), color=color, ls=line, lw=1.6, label=text)
        ax.axhline(0, color="#999", lw=0.8)
        ax.set(xticks=[1, 25, 50], xlabel="year", ylim=(-31, 5))
        ax.set_title(title)
        ax.spines[["top", "right"]].set_visible(False)
        if k:
            ax.set_yticklabels([])
        else:
            ax.set_ylabel("% compared with no change")
            fig.legend(*ax.get_legend_handles_labels(), frameon=False, fontsize=7.5, ncols=4,
                       loc="lower left", bbox_to_anchor=(0.1, 0.915), columnspacing=1.2,
                       title="Profits are taxed by 60%, and:", title_fontsize=7.5, alignment="left")

    names = {"alone": "Alone", "trade": "Trade", "owners can leave": "Owners can leave",
             "... easily": "... easily", "... and are afraid": "... and are afraid at first",
             "all do the same": "All countries do the same", "fixed krona": "Fixed krona",
             "fixed, afraid": "... owners are afraid", "by resources": "Taxes follow prices",
             "by resources, afraid": "... owners are afraid"}
    who = {"income 1": "poorest\ntenth", "wealth 10": "wealth-\niest", "all": "all"}
    pays = {"work": "Work pays", "profits": "Work and profits", "land": "Work and land"}
    cells = np.array([[100 * np.median(r.gain(world, way, g)) if (world, way) in RUNS else np.nan
                       for way in pays for g in who] for world in names])
    ax = fig.add_subplot(grid[1, 6:])
    ax.imshow(cells, cmap="RdBu", vmin=-25, vmax=25, aspect="auto")
    for (y, x), value in np.ndenumerate(cells):
        words = ("" if np.isnan(value) else "0" if abs(value) < 0.5
                 else f"{value:+.0f}".replace("-", "\u2212"))
        ax.text(x, y, words, ha="center", va="center", fontsize=7.5,
                color="white" if abs(value) > 13 else "#222")
    ax.set(yticks=range(len(names)), yticklabels=names.values(), xticks=range(cells.shape[1]),
           xticklabels=list(who.values()) * len(pays))
    ax.tick_params(length=0, top=True, labeltop=True, bottom=False, labelbottom=False)
    ax.spines[:].set_visible(False)
    for k, text in enumerate(pays.values()):
        ax.text(3 * k + 1, -2.05, text, ha="center", fontsize=8)
        if k:
            ax.axvline(3 * k - 0.5, color="white", lw=5)
    ax.set_title("d  Who gains and who loses, in %", pad=52, x=-0.43)
    note = ("Compared with the same people where nothing changes: what they buy until 66 or for 50 "
            "years, and what they own then.\nEmpty: not tried.")
    ax.text(-4.3, len(names) - 0.2, note, fontsize=7, color="#444", va="top")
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
    with open("v0171_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v0171_other_countries.png")
