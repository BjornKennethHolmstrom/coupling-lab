"""A limit on what we use of nature, wherever it was taken, not only on what we take here. (v0.25)

    python3 a_fair_share.py                 all of it (about 100 minutes on 2 cores)
    python3 a_fair_share.py --quick         a rough look
    python3 a_fair_share.py --redraw        tables and figure from saved results

In v0.22 limits saved nature here, but about a third of what was spared was taken from other
countries instead. Here everything that people use counts, also what was made abroad, and what
they may use shrinks for 25 years: to three quarters, half or a third. Those who sell goods need
permits, and when there are few of them goods are made with less of nature. When that is not
enough there are fewer goods, and basic needs come first.

Three ways to share are tried: what permits cost goes back to everyone alike, or lowers the tax on
work, or nobody can buy more than a ration. And we ask what happens to those who have least, to
work, to health, and to nature in the rest of the world, where others use part of what we leave.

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
from coupling.voting import REASONS, TERM, VOTE
from coupling.world import World
from making_it_last import ASKED
from more_than_goods import by_group
from nature_and_economy import BEFORE, KEPT, LIMITS, PEOPLE, SWEDISH, VOTES, WHOLE, WORN, YEARS
from unpaid_care import in_parallel

DRAWS = 2                                            # different luck in the elections
BOTH_HERE = economy.FOUR["limits and charge"]
THREE_QUARTERS, HALF, THIRD = ({"use_limit": x} for x in (0.75, 0.5, 1 / 3))
TAX, RATIONS, SHARE = {"charge_to": "tax"}, {"use_rations": True}, {"short_work": 1.0}
BASE, USED = {"base": True}, {"votes": True, "rule_habit": 0.10}
CASES = {
    # nobody votes
    "nature stays as it is": ({}, {"still": True}),
    "nothing": ({}, {}),
    "limits here": (LIMITS, {}),
    "limits and charge here": (BOTH_HERE, {}),
    "three quarters": (THREE_QUARTERS, {}),
    "half": (HALF, {}),
    "a third": (THIRD, {}),
    "half, lower tax": ({**HALF, **TAX}, {}),
    "a third, lower tax": ({**THIRD, **TAX}, {}),
    "half, rations": ({**HALF, **RATIONS}, {}),
    "a third, rations": ({**THIRD, **RATIONS}, {}),
    "half, and limits here": ({**HALF, **LIMITS}, {}),
    "a third, and limits here": ({**THIRD, **LIMITS}, {}),
    "half, share the work": ({**HALF, **SHARE}, {}),
    "a third, share the work": ({**THIRD, **SHARE}, {}),
    "nothing, no thrift": ({"thrift": 0.0}, {}),
    "half, no thrift": ({**HALF, "thrift": 0.0}, {}),
    "a base for all": ({}, BASE),
    "half, and a base": (HALF, BASE),
    "a third, and a base": (THIRD, BASE),
    "a third, base, share, limits": ({**THIRD, **SHARE, **LIMITS}, BASE),
    # people vote
    **{"vote: " + k: (way, USED) for k, way in {
        "limits here": LIMITS, "three quarters": THREE_QUARTERS, "half": HALF, "a third": THIRD,
        "half, lower tax": {**HALF, **TAX}, "half, rations": {**HALF, **RATIONS},
        "half, and limits here": {**HALF, **LIMITS}}.items()},
    "vote: half, not used to it": (HALF, {"votes": True}),
    "vote: both, not used to it": ({**HALF, **LIMITS}, {"votes": True}),
    "vote: half, 40 like it": (HALF, {**USED, "begins": 0.40}),
    "vote: rations, 40 like it": ({**HALF, **RATIONS}, {**USED, "begins": 0.40}),
}
NAMES = list(CASES)
VOTED = [k for k in NAMES if k.startswith("vote: ")]
ALONE = [k for k in NAMES if k not in VOTED]
GROUPED = ["poor health", "joy", "goods"]
SEEN = ["alive", "secure", "in work", "hours", "taken here", "we use", "may use", "permits",
        "paid for permits", "goods held back", "made", "machines", "cost of goods", "inflation",
        "public debt", "level"] + [f"{k}: {who}" for k in GROUPED for who in ASKED]
OTHERS_MAKE = (0.4, 0.9)     # when we buy 1 less from others, they make this much less, and use the
#                              rest themselves. For grain and soy about 0.7: supply reacts to the
#                              price with 0.11 and demand with 0.05 (Roberts and Schlenker 2013)
SAVED = "v025_scores.npz"


def look(w, level):
    made = max(w.output, 1e-9)
    return [w.alive.mean(), w.secure().mean(), (w.employed | w.in_jg).mean(), w.hours.mean(),
            w.taken.sum() / w.n, w.used / w.n, w.may_use / w.n, w.permit_price,
            w.charge_paid / (made * w.price), (w.cut > 1e-9).mean(), made / w.n, w.machines,
            w.goods_cost, w.inflation * 12, w.debt / (12 * made * w.price), level]


def one(job):
    """All cases, for one combination of numbers."""
    numbers, seed, draws = job
    w = World(slumps.build(numbers, SWEDISH, **WHOLE), PEOPLE, seed)
    for _ in range(12 * BEFORE):
        w.one_month()
    plain = economy.live(copy.deepcopy(w), {}, {}, look=lambda x, level: [x.tax])[0][:, 0]
    found = []
    for name, (way, how) in CASES.items():
        runs = [economy.live(copy.deepcopy(w), way, how, luck, seed, plain, look, by_group)
                for luck in range(draws if how.get("votes") else 1)]
        found.append(runs * (draws if len(runs) == 1 else 1))
    return found


def run_all(a):
    sets = more_than_goods.fitting(4 if a.quick else a.combinations)
    draws = 1 if a.quick else DRAWS
    lived = in_parallel(one, [(x, i, draws) for i, x in enumerate(sets)], a.jobs)
    r = np.random.default_rng(250)
    np.savez_compressed(SAVED, others_make=r.uniform(*OTHERS_MAKE, len(sets)), **{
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

    def less(self, case, what, first=41, last=50, than="nothing"):
        """-0.05 = 5% less"""
        return self.when(case, what, first, last) / self.when(than, what, first, last) - 1

    def fewer(self, case, what, than="nothing"):
        return self.when(case, what) - self.when(than, what)

    def used(self, case, first=41, last=50):
        """Compared with the first year if nothing is done"""
        return self.when(case, "we use", first, last) / self.when("nothing", "we use", 1, 1)

    def taken(self, case, first=1, last=YEARS):
        """How much more is taken here and elsewhere than if nothing is done, as a part of what we
        used from the start? What we no longer buy from others is partly used by them."""
        here = self.when(case, "taken here", first, last) \
            - self.when("nothing", "taken here", first, last)
        we_use = self.when(case, "we use", first, last) \
            - self.when("nothing", "we use", first, last)
        start = self.when("nothing", "we use", 1, 1)
        others = self.z["others_make"][:, None] * (we_use - here)
        return here / start, others / start, we_use / start

    def worn(self, case):
        return self.when(case, "alive") < WORN

    def lasts(self, case, year=YEARS):
        return 100 * (self.path(case, "level")[..., year - 1] > KEPT).mean()

    def vote(self, case, what):
        """... x elections: the first is after four years"""
        return self.z["votes"][:, NAMES.index(case), :, :, VOTES.index(what)]


def report(z, checks, out=print):
    r = Results(z)

    def mid(x, f=".1f", times=100):
        x = times * np.asarray(x).mean(axis=1)       # one number per combination
        a, b, c = np.nanpercentile(x, [50, 5, 95])
        return f"{a:{f}} ({b:{f}} to {c:{f}})"

    def table(rows, columns, head=36, wide=23):
        out(" " * head + "".join(f"{k:>{wide}}" for k in columns))
        for row in rows:
            out(f"  {row.replace('vote: ', ''):{head - 2}}"
                + "".join(f"{f(row):>{wide}}" for f in columns.values()))

    out("Coupling model v0.25: a limit on what we use of nature, wherever it is taken\n"
        f"{r.count} combinations of numbers; {r.draws} draws of luck in the elections; {PEOPLE} "
        f"people;\n{BEFORE} years as today, then {YEARS} years. Simulated. Medians, with the "
        "middle 90% in brackets.\nPermits are shared out alike unless something else is said. Half "
        "= half of what was used at the start,\nreached little by little in 25 years.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    out("\nWHAT WE USE AND WHAT IS TAKEN (nobody votes)\n  We use: % of what was used at the "
        "start. Taken: more or less than if nothing is done, in % of the same, years 1-50")
    table(ALONE, {
        "we use 21-30": lambda k: mid(r.used(k, 21, 30), ".0f"),
        "we use 41-50": lambda k: mid(r.used(k), ".0f"),
        "we use, 1-50": lambda k: mid(r.taken(k)[2], "+.1f"),
        "taken here": lambda k: mid(r.taken(k)[0], "+.1f"),
        "taken elsewhere": lambda k: mid(r.taken(k)[1], "+.1f"),
        "taken in all": lambda k: mid(r.taken(k)[0] + r.taken(k)[1], "+.1f"),
        "worn down here, of 100": lambda k: f"{100 * r.worn(k).mean():.0f}"})
    out("\nOF EACH 100 THAT WE NO LONGER USE, so many are spared in the world (all societies "
        "together, years 1-50)")
    for k in ALONE[4:15]:
        here, others, we_use = (x.mean() for x in r.taken(k))
        out(f"  {k:34}{100 * (here + others) / we_use:>5.0f}")
    here, others, _ = (x.mean() for x in r.taken("limits here"))
    out(f"  limits here: of each 100 spared here {100 * (here + others) / here:.0f}")

    for years, first, last in (("21-30", 21, 30), ("41-50", 41, 50)):
        out(f"\nGOODS FOR EACH PERSON, years {years}, compared with if nothing is done, %")
        table(ALONE, {who: lambda k, who=who: mid(r.less(k, f"goods: {who}", first, last), "+.1f")
                      for who in ASKED[:4]})
    out("\nPEOPLE, years 41-50: more or fewer of 100 than if nothing is done")
    table(ALONE, {
        "in work": lambda k: mid(r.fewer(k, "in work"), "+.1f"),
        "secure": lambda k: mid(r.fewer(k, "secure"), "+.1f"),
        "poor health": lambda k: mid(r.fewer(k, "poor health: all"), "+.2f"),
        "... poorest fifth": lambda k: mid(r.fewer(k, "poor health: poorest fifth"), "+.2f"),
        "joy in nature, %": lambda k: mid(r.less(k, "joy: all"), "+.0f")})
    out("\nTHE ECONOMY, years 41-50")
    table(ALONE, {
        "permits (1 = doubled)": lambda k: mid(r.when(k, "permits"), ".1f", 1),
        "paid, % of all made": lambda k: mid(r.when(k, "paid for permits")),
        "held back, of 100": lambda k: mid(r.when(k, "goods held back"), ".0f"),
        "hours worked, %": lambda k: mid(r.less(k, "hours"), "+.1f"),
        "goods made, %": lambda k: mid(r.less(k, "made"), "+.1f"),
        "inflation, % a year": lambda k: mid(r.when(k, "inflation"), "+.1f"),
        "public debt, years": lambda k: mid(r.when(k, "public debt"), "+.2f", 1)})
    out("  held back: people who could pay for more than there was room for")

    out("\nDOES IT LAST? Of 100 societies with elections, and why.\nReasons: votes of 100, in the "
        "first election and after 24 years")
    out(" " * 32 + "".join(f"{k:>10}" for k in ("after 8", "after 24", "after 50", "worn down"))
        + " |" + "".join(f"{k:>11}" for k in REASONS) + " |" + "".join(f"{k:>11}" for k in REASONS))
    for k in VOTED:
        out(f"  {k[6:]:<30}" + "".join(f"{r.lasts(k, y):>10.0f}" for y in (8, 24, 50))
            + f"{100 * r.worn(k).mean():>10.0f} |" + " |".join("".join(
                f"{r.vote(k, why)[..., e].mean() / VOTE * 100:>11.1f}" for why in REASONS)
                for e in (0, 24 // TERM - 1)))
    answer(r, out)


def answer(r, out):
    """What the predictions said, and what came out."""
    def mid(x):
        return 100 * float(np.nanmedian(np.asarray(x).mean(axis=1)))

    def goods(k, who="all"):
        return mid(r.less(k, f"goods: {who}"))

    def spared(k):
        here, others, we_use = (x.mean() for x in r.taken(k))
        return 100 * (here + others) / we_use

    def worn(k):
        return 100 * r.worn(k).mean()
    poor, rich = ASKED[1], ASKED[3]
    out("\nPREDICTIONS (see PREDICTIONS_v025.md)")
    out(f"  1 limits here: people here use {mid(r.less('limits here', 'we use')):+.1f}% (less than "
        "5% less)")
    out(f"  2 half: {mid(r.used('half')):.0f}% of what it was (48 to 52)")
    out(f"  3 of 100 that we use less {spared('half'):.0f} are spared in the world, a third "
        f"{spared('a third'):.0f} (60 to 85)")
    out(f"  4 with limits here, too: {spared('half, and limits here'):.0f}, "
        f"{spared('a third, and limits here'):.0f} (at least 90)")
    out(f"  5 worn down: nothing {worn('nothing'):.0f}, half {worn('half'):.0f}, both "
        f"{worn('half, and limits here'):.0f} (10 to 25; at most 3)")
    out("  6 goods: three quarters {:+.1f}, half {:+.1f}, a third {:+.1f} (within 2; -2 to -8; -15 "
        "to -35)".format(*(goods(k) for k in ("three quarters", "half", "a third"))))
    out("  7 poorest fifth: " + ", ".join(f"{k} {goods(k, poor):+.1f}, best-off tenth "
                                          f"{goods(k, rich):+.1f}" for k in ("half", "a third")))
    out("  8 rations, poorest fifth: " + ", ".join(
        f"{k} {goods(k + ', rations', poor):+.1f}" for k in ("half", "a third"))
        + " (better than in 7 at a third, not at half)")
    out("  9 lower tax, poorest fifth: " + ", ".join(
        f"{k} {goods(k + ', lower tax', poor):+.1f}" for k in ("half", "a third")) + " (worse)")
    out(" 10 in work at a third: {:+.1f}, if it is shared {:+.1f} (at least 3 fewer; half of that)"
        .format(*(mid(r.fewer(k, "in work")) for k in ("a third", "a third, share the work"))))
    out(f" 11 poor health, poorest fifth, half: {mid(r.fewer('half', f'poor health: {poor}')):+.2f}"
        " (at most 0.5 more)")
    lost = mid(r.less("half, no thrift", "goods: all", than="nothing, no thrift"))
    out(f" 12 half without thrift: {goods('half, no thrift'):+.1f}% goods, {lost:+.1f} compared "
        "with nothing without thrift (at least 10 fewer)")
    out(f" 13 half lasts: {r.lasts('vote: half'):.0f}, not used to it "
        f"{r.lasts('vote: half, not used to it'):.0f} (60 to 90, under 30)")
    out(f" 14 both: {r.lasts('vote: half, and limits here'):.0f} (less often than 13)")
    out(f" 15 40 like it: {r.lasts('vote: half, 40 like it'):.0f}, rations "
        f"{r.lasts('vote: rations, 40 like it'):.0f} (under 30)")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    r = Results(z)
    fig = plt.figure(figsize=(7.2, 8.4))
    grid = fig.add_gridspec(2, 2, hspace=0.72, wspace=0.75, height_ratios=[1, 1.15])
    below = {"frameon": False, "fontsize": 7, "loc": "upper left", "handletextpad": 0.4,
             "columnspacing": 1.0}
    years = np.arange(1, YEARS + 1)

    ax = fig.add_subplot(grid[0, 0])
    lines = {"nothing": ("#6b6b6b", ":", "nothing is done"),
             "limits here": ("#b93c07", (0, (1, 1)), "limits on taking here"),
             "three quarters": ("#8a6bbd", "-.", "limit: three quarters"),
             "half": ("#257de0", "--", "limit: half"),
             "a third": ("#1a7f5a", "-", "limit: a third")}
    for case, (color, line, text) in lines.items():
        ax.plot(years, [100 * np.median(r.used(case, y, y).mean(axis=1)) for y in years],
                color=color, ls=line, lw=1.8, label=text)
    ax.set(xlabel="year", ylabel="% of what we used at the start", ylim=(0, 108))
    ax.legend(**below, bbox_to_anchor=(-0.25, -0.2), ncols=2)
    ax.set_title("a  What we use of nature,\n    here and in other countries")

    ax = fig.add_subplot(grid[0, 1])
    bars = {"limits here": "limits on what\nwe take here", "half": "limit on use:\nhalf",
            "half, and limits here": "both", "a third": "limit on use:\na third",
            "a third, and limits here": "both"}
    for y, case in enumerate(bars):
        here, others, _ = (100 * float(x.mean()) for x in r.taken(case))
        ax.barh(y, here, height=0.6, color="#1a7f5a", label=None if y else "here")
        ax.barh(y, others, left=here if others < 0 else 0, height=0.6, color="white",
                edgecolor="#1a7f5a", hatch="////", lw=1, label=None if y else "elsewhere")
    ax.axvline(0, color="#666", lw=0.8)
    ax.set(yticks=range(len(bars)), yticklabels=bars.values(),
           xlabel="% of what we used at the start")
    ax.invert_yaxis()
    ax.legend(**below, bbox_to_anchor=(0.1, -0.2), ncols=2, handlelength=1.2)
    ax.set_title("b  How much less is taken\n    from nature in 50 years")

    ax = fig.add_subplot(grid[1, 0])
    ways = {"half": "half", "half, rations": "half, rations",
            "half, lower tax": "half, lower tax\non work", "a third": "a third",
            "a third, rations": "a third, rations",
            "a third, lower tax": "a third, lower tax\non work",
            "a third, share the work": "a third, work\nis shared"}
    who = {"poorest fifth": ("#b93c07", "o"), "the middle": ("#6b6b6b", "s"),
           "best-off tenth": ("#257de0", "D")}
    for y, case in enumerate(ways):
        x = [100 * np.median(r.less(case, f"goods: {k}").mean(axis=1)) for k in who]
        ax.plot([min(x), max(x)], [y, y], color="#ccc", lw=1.2, zorder=1)
        for value, (name, (color, marker)) in zip(x, who.items()):
            ax.scatter(value, y, color=color, marker=marker, s=24, zorder=3,
                       label=None if y else name)
    ax.axvline(0, color="#666", lw=0.8)
    ax.set(yticks=range(len(ways)), yticklabels=ways.values(),
           xlabel="% more or less goods than if nothing is done")
    ax.invert_yaxis()
    ax.legend(**{**below, "handletextpad": 0.1}, bbox_to_anchor=(-0.35, -0.16), ncols=3)
    ax.set_title("c  Who gives up what?\n    Years 41-50")

    ax = fig.add_subplot(grid[1, 1])
    names = {"limits here": "limits here", "three quarters": "three quarters", "half": "half",
             "a third": "a third", "half, rations": "half, rations",
             "half, lower tax": "half, lower tax", "half, and limits here": "half, limits here",
             "half, not used to it": "half, no habit", "half, 40 like it": "half, 40 like it"}
    x = [r.lasts("vote: " + k) for k in names]
    ax.barh(range(len(x)), x, height=0.62, color="#257de0")
    for y, value in enumerate(x):
        ax.text(value + 2, y, f"{value:.0f}", va="center", fontsize=7.5)
    ax.set(yticks=range(len(x)), yticklabels=names.values(), xlim=(0, 112),
           xticks=[0, 25, 50, 75, 100], xlabel="of 100 societies")
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_title("d  Not voted away after 50 years")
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
    with open("v025_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v025_share.png")
