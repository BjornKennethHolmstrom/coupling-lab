"""People get richer year by year. Goods or time, and when is it enough? (v0.26)

    python3 what_is_enough.py               all of it (about 100 minutes on 2 cores)
    python3 what_is_enough.py --quick       a rough look
    python3 what_is_enough.py --redraw      tables and figure from saved results

Until now nobody in the model got richer, and nobody wanted more than before. Here people make
1.5% more in each hour every year, about twice as much after fifty years, and pay follows. Each
person has an idea of how many goods are enough. It can stay where it is, or move: when people get
used to what they have, see others who have more, are shown things, or feel unsafe.

We compare four societies: nobody gets richer; enough stays where it is; enough moves, about as
much as studies have found; and more is always better. Then we take away one pull at a time, try
what a society can do about it, and ask how a limit on what we use of nature fares in each.

The societies are those of more_than_goods.py.
"""
import argparse
import copy
import os

import numpy as np

import check
import more_than_goods
import nature_and_economy as economy
import slumps
from coupling import voting
from coupling.voting import REASONS, TERM, VOTE
from coupling.world import World
from making_it_last import ASKED
from nature_and_economy import BEFORE, KEPT, LIMITS, PEOPLE, SWEDISH, VOTES, WHOLE, WORN, YEARS
from unpaid_care import in_parallel

DRAWS = 2                                            # different luck in the elections
GAINS = 0.015
STAYS, ALWAYS = {"gains": GAINS, "wants": "still"}, {"gains": GAINS}
MOVES = {"gains": GAINS, "wants": "move"}
WORLDS = {"nobody gets richer": {}, "enough stays": STAYS, "enough moves": MOVES,
          "always more": ALWAYS}
NO_PULLS = {"wants_used": 0.0, "wants_seen": 0.0, "wants_shown": 0.0, "wants_unsafe": 0.0}
HALF, SHARE, BASE = {"use_limit": 0.5}, {"short_work": 1.0}, {"base": True}
AS_TIME, USED = {"gains_as_time": 0.5}, {"votes": True, "rule_habit": 0.10}
SLOW, FAST = 0.0075, 0.025
CASES = {
    **{k: (way, {}) for k, way in WORLDS.items()},
    # one pull less
    "not used to it": ({**MOVES, "wants_used": 0.0}, {}),
    "nobody looks": ({**MOVES, "wants_seen": 0.0}, {}),
    "shown nothing": ({**MOVES, "wants_shown": 0.0}, {}),
    "never unsafe": ({**MOVES, "wants_unsafe": 0.0}, {}),
    "only the young": ({**MOVES, **NO_PULLS}, {}),
    "the pull is full": ({**MOVES, "wants_used": 0.65, "wants_seen": 0.35}, {}),
    # what people and societies can do
    "a quarter content": ({**MOVES, "wants_still": 0.25}, {}),
    "half content": ({**MOVES, "wants_still": 0.5}, {}),
    "time and nature fill": ({**MOVES, "wants_filled": 0.3}, {}),
    "half as time": ({**MOVES, **AS_TIME}, {}),
    "a base for all": (MOVES, BASE),
    "all three": ({**MOVES, **AS_TIME, "wants_shown": 0.0}, BASE),
    # a limit on what we use: half
    **{f"half: {k}": ({**way, **HALF}, {}) for k, way in WORLDS.items()},
    "half: half as time": ({**MOVES, **HALF, **AS_TIME}, {}),
    "half: share the work": ({**MOVES, **HALF, **SHARE}, {}),
    "half: time, base, shown less": ({**MOVES, **HALF, **AS_TIME, "wants_shown": 0.0}, BASE),
    "half: time and nature fill": ({**MOVES, **HALF, "wants_filled": 0.3}, {}),
    "half: and limits here": ({**MOVES, **HALF, **LIMITS}, {}),
    # faster or slower
    **{f"{name}, {k}": ({**way, "gains": gain}, {}) for name, gain in
       (("slow", SLOW), ("fast", FAST)) for k, way in (("stays", STAYS), ("moves", MOVES))},
    "no thrift: moves": ({**MOVES, "thrift": 0.0}, {}),
    "half: no thrift": ({**MOVES, **HALF, "thrift": 0.0}, {}),
    # people vote on the limit
    **{f"vote: {k}": ({**way, **HALF}, USED) for k, way in WORLDS.items()},
    "vote: half as time": ({**MOVES, **HALF, **AS_TIME}, USED),
}
WITHOUT = {"vote: half as time": "half as time"}     # the same society without the limit
NAMES = list(CASES)
VOTED = [k for k in NAMES if k.startswith("vote: ")]
FREE = [k for k in NAMES if k not in VOTED and not k.startswith("half: ")]
LIMITED = [k for k in NAMES if k.startswith("half: ")]
GROUPED = ["poor health", "joy", "goods", "of enough"]
SEEN = ["tax", "alive", "secure", "in work", "hours", "taken here", "we use", "permits",
        "goods held back", "made", "enough", "inflation", "public debt", "level"] + [
            f"{k}: {who}" for k in GROUPED for who in ASKED]
SAVED = "v026_scores.npz"


def look(w, level):
    made = max(w.output, 1e-9)
    works = np.maximum(w.employed.sum(), 1)
    return [w.tax, w.alive.mean(), w.secure().mean(), (w.employed | w.in_jg).mean(),
            w.hours.sum() / works * w.auto_hours, w.taken.sum() / w.n, w.used / w.n,
            w.permit_price, (w.cut > 1e-9).mean(), made / w.n,
            w.enough.mean() if w.enough is not None else np.nan, w.inflation * 12,
            w.debt / (12 * made * w.price), level]


def by_group(w):
    """... and how much of what they think is enough do people have?"""
    part = np.full(w.n, np.nan) if w.enough is None else np.minimum(
        1, voting.at_home(w, w.has) / w.enough)
    return [*more_than_goods.by_group(w), part]


def one(job):
    """All cases, for one combination of numbers."""
    numbers, seed, draws = job
    w = World(slumps.build(numbers, SWEDISH, **WHOLE), PEOPLE, seed)
    for _ in range(12 * BEFORE):
        w.one_month()
    found, taxes = [], {}
    for name, (way, how) in CASES.items():
        plain = None
        if how.get("votes"):                 # the tax as it would have been without the limit
            plain = taxes[WITHOUT.get(name, name[6:])]
        runs = [economy.live(copy.deepcopy(w), way, how, luck, seed, plain, look, by_group)
                for luck in range(draws if how.get("votes") else 1)]
        taxes[name] = runs[0][0][:, 0]
        found.append(runs * (draws if len(runs) == 1 else 1))
    return found


def run_all(a):
    sets = more_than_goods.fitting(4 if a.quick else a.combinations)
    draws = 1 if a.quick else DRAWS
    lived = in_parallel(one, [(x, i, draws) for i, x in enumerate(sets)], a.jobs)
    np.savez_compressed(SAVED, **{
        kind: np.array([[[run[k] for run in runs] for runs in cases] for cases in lived])
        for k, kind in enumerate(("years", "votes", "errors"))})


# ---- tables and figure ---------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name: combinations x draws of luck."""
    def __init__(self, z):
        self.z = {k: z[k] for k in z.files}
        self.count, _, self.draws = self.z["years"].shape[:3]

    def path(self, case, what):
        return self.z["years"][:, NAMES.index(case), :, :, SEEN.index(what)]

    def when(self, case, what, first=41, last=50):
        return self.path(case, what)[..., first - 1:last].mean(axis=-1)

    def grows(self, case, what, first=41, last=50):
        """Compared with the first year if nobody gets richer: 0.5 = 50% more"""
        return self.when(case, what, first, last) / self.when("nobody gets richer", what, 1, 1) - 1

    def less(self, case, what, than, first=41, last=50):
        return self.when(case, what, first, last) / self.when(than, what, first, last) - 1

    def as_goods(self, case, gain=GAINS):
        """How large a part of what people can make more do they make? 0 = none (all is time)"""
        more = self.when(case, "made") / self.when("nobody gets richer", "made")
        return np.log(more) / (44.5 * np.log(1 + gain))

    def calls_enough(self, case):
        """Compared with the first year"""
        return self.when(case, "enough") / self.when("enough stays", "enough", 1, 1) - 1

    def taken(self, case, than="nobody gets richer"):
        """What people here use in fifty years, wherever it is taken"""
        return self.when(case, "we use", 1, YEARS) / self.when(than, "we use", 1, YEARS) - 1

    def worn(self, case):
        return self.when(case, "alive") < WORN

    def lasts(self, case, year=YEARS):
        return 100 * (self.path(case, "level")[..., year - 1] > KEPT).mean()

    def vote(self, case, what):
        """... x elections: the first is after four years"""
        return self.z["votes"][:, NAMES.index(case), :, :, VOTES.index(what)]


def gain_in(case):
    return CASES[case][0].get("gains", 0.0)


def report(z, checks, out=print):
    r = Results(z)

    def mid(x, f=".1f", times=100):
        x = times * np.asarray(x).mean(axis=1)       # one number per combination
        if np.isnan(x).all():
            return "-"
        a, b, c = np.nanpercentile(x, [50, 5, 95])
        return f"{a:{f}} ({b:{f}} to {c:{f}})"

    def table(rows, columns, head=33, wide=23):
        out(" " * head + "".join(f"{k:>{wide}}" for k in columns))
        for row in rows:
            out(f"  {row:{head - 2}}" + "".join(f"{f(row):>{wide}}" for f in columns.values()))

    out("Coupling model v0.26: what is enough?\n"
        f"{r.count} combinations of numbers; {r.draws} draws of luck in the elections; {PEOPLE} "
        f"people;\n{BEFORE} years as today, then {YEARS} years. Simulated. Medians, with the "
        "middle 90% in brackets.\nPeople make 1.5% more each hour every year, except where nobody "
        "gets richer. After fifty years that is twice\nas much. Half = a limit on what we use of "
        "nature: half of what was used at the start, reached in 25 years.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    out("\nGOODS OR TIME? Years 41-50, compared with the first year, %. `As goods`: how large a "
        "part of what people\ncan make more they do make, compared with where nobody gets richer")
    table(FREE + LIMITED, {
        "goods made": lambda k: mid(r.grows(k, "made"), "+.0f"),
        "hours, those in work": lambda k: mid(r.grows(k, "hours"), "+.0f"),
        "as goods, % of the gain": lambda k: mid(r.as_goods(k, gain_in(k)), ".0f")
        if gain_in(k) else "-",
        "what they call enough": lambda k: mid(r.calls_enough(k), "+.0f"),
        "have of enough, %": lambda k: mid(r.when(k, "of enough: all"), ".0f")})

    out("\nNATURE. We use: years 41-50, % of the first year. In all: years 1-50, compared with "
        "where nobody gets richer")
    table(FREE + LIMITED, {
        "we use 21-30": lambda k: mid(1 + r.grows(k, "we use", 21, 30), ".0f"),
        "we use 41-50": lambda k: mid(1 + r.grows(k, "we use"), ".0f"),
        "we use in all": lambda k: mid(r.taken(k), "+.0f"),
        "how alive here": lambda k: mid(r.when(k, "alive"), ".0f"),
        "worn down here, of 100": lambda k: f"{100 * r.worn(k).mean():.0f}",
        "permits (1 = doubled)": lambda k: mid(r.when(k, "permits"), ".1f", 1),
        "held back, of 100": lambda k: mid(r.when(k, "goods held back"), ".0f")})

    out("\nPEOPLE, years 41-50, of 100")
    table(FREE + LIMITED, {
        "in work": lambda k: mid(r.when(k, "in work"), ".1f"),
        "secure": lambda k: mid(r.when(k, "secure"), ".1f"),
        "poor health": lambda k: mid(r.when(k, "poor health: all"), ".1f"),
        "... poorest fifth": lambda k: mid(r.when(k, "poor health: poorest fifth"), ".1f"),
        "joy in nature, % of now": lambda k: mid(1 + r.grows(k, "joy: all"), ".0f")})

    out("\nWHO HAS MORE? Goods, years 41-50, compared with the first year, %; and how much of "
        "what they call enough they have")
    table(FREE + LIMITED, {
        **{who: lambda k, who=who: mid(r.grows(k, f"goods: {who}"), "+.0f")
           for who in ASKED[1:4]},
        **{f"enough: {who}": lambda k, who=who: mid(r.when(k, f"of enough: {who}"), ".0f")
           for who in (ASKED[1], ASKED[3])}}, wide=24)

    out("\nWHAT THE LIMIT COSTS: with it compared with without it, %")
    pairs = {f"half: {k}": k for k in [*WORLDS, "half as time"]}
    pairs["half: share the work"] = "enough moves"
    pairs["half: time, base, shown less"] = "all three"
    pairs["half: time and nature fill"] = "time and nature fill"
    pairs["half: and limits here"] = "enough moves"
    pairs["half: no thrift"] = "no thrift: moves"
    table(pairs, {
        "goods, years 21-30": lambda k: mid(r.less(k, "goods: all", pairs[k], 21, 30), "+.1f"),
        "goods, years 41-50": lambda k: mid(r.less(k, "goods: all", pairs[k]), "+.1f"),
        "... poorest fifth": lambda k: mid(r.less(k, "goods: poorest fifth", pairs[k]), "+.1f"),
        "we use, years 1-50": lambda k: mid(r.taken(k, pairs[k]), "+.0f"),
        "inflation, % a year": lambda k: mid(r.when(k, "inflation"), "+.1f"),
        "in work, of 100": lambda k: mid(r.when(k, "in work") - r.when(pairs[k], "in work"),
                                         "+.1f")})

    out("\nDOES THE LIMIT LAST? Of 100 societies with elections, and why.\nReasons: votes of 100, "
        "in the first election and after 24 years")
    out(" " * 26 + "".join(f"{k:>10}" for k in ("after 8", "after 24", "after 50"))
        + " |" + "".join(f"{k:>11}" for k in REASONS) + " |" + "".join(f"{k:>11}" for k in REASONS))
    for k in VOTED:
        out(f"  {k[6:]:<24}" + "".join(f"{r.lasts(k, y):>10.0f}" for y in (8, 24, 50))
            + " |" + " |".join("".join(
                f"{np.nanmean(r.vote(k, why)[..., e]) / VOTE * 100:>11.1f}" for why in REASONS)
                for e in (0, 24 // TERM - 1)))
    answer(r, out)


def answer(r, out):
    """What the predictions said, and what came out."""
    def mid(x):
        return 100 * float(np.nanmedian(np.asarray(x).mean(axis=1)))

    def part(k):
        return mid(r.as_goods(k, gain_in(k)))

    def use(k):
        return mid(1 + r.grows(k, "we use"))
    out("\nPREDICTIONS (see PREDICTIONS_v026.md)")
    out("  1 as goods: stays {:.0f}, moves {:.0f}, always {:.0f} (30 to 60, 75 to 95, over 100)"
        .format(*map(part, list(WORLDS)[1:])))
    out(f"  2 hours when enough moves {mid(r.grows('enough moves', 'hours')):+.0f}%, stays "
        f"{mid(r.grows('enough stays', 'hours')):+.0f}% (-8 to -20, -25 to -45)")
    out("  3 we use, % of now: nobody richer {:.0f}, stays {:.0f}, moves {:.0f}, always {:.0f}"
        .format(*map(use, WORLDS)))
    all_of_it = part("enough moves") - part("enough stays")
    out("  4 one pull less, as goods: " + ", ".join(
        f"{k} {part(k) - part('enough moves'):+.0f}" for k in
        ("not used to it", "nobody looks", "shown nothing", "never unsafe", "only the young"))
        + f" (from stays to moves {all_of_it:+.0f})")
    out("  5 have of enough: " + ", ".join(f"{k} {mid(r.when(k, 'of enough: all')):.0f}" for k in (
        "enough stays", "enough moves", "the pull is full")) + " (stays most, full least)")
    out("  6 content: a quarter {:+.0f}, half {:+.0f}".format(*(
        part(k) - part("enough moves") for k in ("a quarter content", "half content"))))
    out("  7 half as time {:+.0f}, a base {:+.0f}, time and nature fill {:+.0f}, all three {:+.0f}"
        .format(*(part(k) - part("enough moves") for k in (
            "half as time", "a base for all", "time and nature fill", "all three"))))

    def cost(k, than):
        return mid(r.less(k, "goods: all", than))
    out("  8 half costs, % of goods: " + ", ".join(
        f"{k} {cost('half: ' + k, k):+.1f}" for k in WORLDS))
    out("  9 goods with half, compared with now: " + ", ".join(
        f"{k} {mid(r.grows('half: ' + k, 'goods: all')):+.0f}" for k in WORLDS))
    out(" 10 no thrift, half costs {:+.1f}".format(cost("half: no thrift", "no thrift: moves")))
    out(" 11 lasts: " + ", ".join(f"{k[6:]} {r.lasts(k):.0f}" for k in VOTED))
    out(" 12 poor health: " + ", ".join(
        f"{k} {mid(r.when(k, 'poor health: all')):.1f}" for k in WORLDS))
    out(" 13 joy in nature, % of now: " + ", ".join(
        f"{k} {mid(1 + r.grows(k, 'joy: all')):.0f}" for k in WORLDS))
    out(" 14 slow and fast, we use: " + ", ".join(f"{k} {use(k):.0f}" for k in (
        "slow, stays", "slow, moves", "fast, stays", "fast, moves")))
    out(" 15 half, in work of 100: " + ", ".join(
        f"{k[6:]} {mid(r.when(k, 'in work')):.0f}" for k in LIMITED))
    out(" 16 what they call enough if time and nature fill, compared with if not: {:+.0f}, with "
        "half {:+.0f}".format(*(mid(r.less(a, "enough", b)) for a, b in (
            ("time and nature fill", "enough moves"),
            ("half: time and nature fill", "half: enough moves")))))
    out(" 17 half costs, % of goods: all three {:+.1f}, enough moves {:+.1f}".format(
        cost("half: time, base, shown less", "all three"), cost("half: enough moves",
                                                                "enough moves")))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    r = Results(z)
    fig = plt.figure(figsize=(7.2, 9.8))
    grid = fig.add_gridspec(3, 2, hspace=0.62, wspace=0.62, height_ratios=[1, 1.15, 0.85])
    years = np.arange(1, YEARS + 1)
    lines = {"nobody gets richer": ("#6b6b6b", ":"), "enough stays": ("#1a7f5a", "-"),
             "enough moves": ("#257de0", "--"), "always more": ("#b93c07", "-.")}

    def middle(x):
        return 100 * float(np.nanmedian(np.asarray(x).mean(axis=1)))

    def paths(ax, what, text):
        for case, (color, line) in lines.items():
            ax.plot(years, [middle(1 + r.grows(case, what, y, y)) for y in years], color=color,
                    ls=line, lw=1.8, label=case)
        ax.set(xlabel="year", ylabel="% of the first year", title=text)
        ax.set_ylim(bottom=0)

    ax = fig.add_subplot(grid[0, 0])
    paths(ax, "made", "a  Goods made for each person")
    ax.legend(frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(0.0, -0.2), ncols=4,
              columnspacing=1.6)
    paths(fig.add_subplot(grid[0, 1]), "hours", "b  Working hours, those in work")
    ax = fig.add_subplot(grid[1, 0])
    paths(ax, "we use", "c  What we use of nature,\n    here and in other countries")
    ax.plot(years, [middle(1 + r.grows("half: enough moves", "we use", y, y)) for y in years],
            color="black", lw=1.2)
    ax.annotate("with a limit: half", (YEARS, 50), (YEARS, 38), ha="right", fontsize=7.5)

    ax = fig.add_subplot(grid[1, 1])
    bars = {"always more": "more is always better", "enough moves": "enough moves",
            "nobody looks": "... nobody compares", "shown nothing": "... shown no new things",
            "not used to it": "... not used to more", "only the young": "... no pull at all",
            "enough stays": "enough stays", None: "", "a base for all": "a base for all",
            "a quarter content": "a quarter are content", "half content": "half are content",
            "half as time": "half as shorter weeks", "all three": "... base, less shown"}
    colors = ["#b93c07"] + ["#257de0"] * 5 + ["#1a7f5a", "white"] + ["#8a6bbd"] * 5
    for y, (case, color) in enumerate(zip(bars, colors)):
        if case is None:
            continue
        x = middle(r.as_goods(case))
        ax.barh(y, x, height=0.66, color=color)
        ax.text(x + 2, y, f"{x:.0f}", va="center", fontsize=7.5)
    ax.set(yticks=range(len(bars)), yticklabels=bars.values(), xlim=(0, 118),
           xlabel="% of the gain (the rest is time)")
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_title("d  How much of the gain\n    becomes goods?")

    names = {"nobody gets richer": "nobody gets richer", "enough stays": "enough stays",
             "enough moves": "enough moves", "always more": "always more"}
    ax = fig.add_subplot(grid[2, 0])
    rows = {**{f"half: {k}": text for k, text in names.items()},
            "half: half as time": "moves, shorter weeks", "half: share the work":
            "moves, work is shared"}
    for y, case in enumerate(rows):
        x = middle(r.when(case, "in work"))
        ax.barh(y, x, height=0.62, color="#257de0")
        ax.text(x + 2, y, f"{x:.0f}", va="center", fontsize=7.5)
    ax.set(yticks=range(len(rows)), yticklabels=rows.values(), xlim=(0, 105),
           xlabel="of 100 people, years 41-50")
    ax.set_title("e  In work, with the limit")
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)

    ax = fig.add_subplot(grid[2, 1])
    rows = {**{f"vote: {k}": text for k, text in names.items()},
            "vote: half as time": "moves, shorter weeks"}
    for y, case in enumerate(rows):
        x = r.lasts(case)
        ax.barh(y, x, height=0.62, color="#257de0")
        ax.text(x + 2, y, f"{x:.0f}", va="center", fontsize=7.5)
    ax.set(yticks=range(len(rows)), yticklabels=rows.values(), xlim=(0, 105),
           xlabel="of 100 societies")
    ax.set_title("f  The limit is not voted away\n    in 50 years")
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    for ax in fig.axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=60)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v026_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v026_enough.png")
