"""What nature gives beside goods: health and joy, and whether people want to keep it. (v0.23)

    python3 more_than_goods.py                 all of it (about 2 hours on 2 cores)
    python3 more_than_goods.py --quick         a rough look
    python3 more_than_goods.py --keep-numbers  no new search for numbers that fit
    python3 more_than_goods.py --redraw        tables and figure from saved results

Until now nature was only something to take from. Here a living nature near home eases stress and
speeds recovery, as studies of green places have found, and gives joy to those who have the time
and energy to be in it. And people can get used to a rule, not only to money. We ask what a living
nature does for people, and for whom. We ask how many have to want its protection for it to last.
And we try two opposite ideas: that people protect what they know and love, and that they protect
what they see disappear.

The societies are those of nature_and_economy.py.
"""
import argparse
import copy
import csv
import os

import numpy as np

import check
import nature_and_economy as economy
import slumps
import who_pays
from coupling import nature
from coupling.world import World
from making_it_last import ASKED, asked
from nature_and_economy import BEFORE, FOUR, KEPT, PEOPLE, SWEDISH, WHOLE, WORN, YEARS
from unpaid_care import in_parallel

DRAWS = 2                                            # different luck in the elections
SWEEP = 45                                           # combinations for the last question
FITTING = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heals_numbers.csv")
SAVED = "v023_scores.npz"

# ---- how much does nature do for health? ---------------------------------------------------------
# Poor health where nature is most worn (20% alive), compared with where it is most alive (80%).
# Deaths: 4% fewer for each 0.1 more greenery (Rojas-Rueda et al. 2019, 8 million people), so about
# 8 to 16% between the least and the most green homes. Mental illness: 15 to 55% more in the least
# green homes in Denmark (Engemann et al. 2019, 900,000 people). That "alive" can stand for "green"
# is our guess.
MORE_ILL = (1.08, 1.55)
TRIED = (0.0, 0.1, 0.2, 0.35, 0.6)
LEAST, MOST = 0.2, 0.8


def poor_health(w):
    return w.health < w.line[:, 2]


def ill_where(job):
    """How many more have poor health where nature is worn, for each strength tried? And how many
    more in the poorest fifth than in the best-off tenth, where it is worn and where it is not?"""
    numbers, seed = job
    w = World(slumps.build(numbers, SWEDISH, **WHOLE), PEOPLE, seed)
    for _ in range(12 * BEFORE):
        w.one_month()
    w.s = w.s.with_changes(nature=True)
    nature.start(w)
    found = []
    for heals in TRIED:
        ill = []
        for alive in (LEAST, MOST):
            x = copy.deepcopy(w)
            x.s = x.s.with_changes(nature_heals=heals)
            share = np.zeros(len(ASKED))
            for month in range(12 * 15):
                x.alive[:] = alive
                x.one_month()
                if month >= 60:
                    share += asked(x, poor_health(x))
            ill.append(share / 120)
        found.append([ill[0][0] / ill[1][0], *(k[1] - k[3] for k in ill)])
    return found


def search(jobs):
    """Any effect that studies have found is as likely as any other."""
    r = np.random.default_rng(230)
    sets = economy.fitting(200)
    found = np.array(in_parallel(ill_where, [(x, i) for i, x in enumerate(sets)], jobs))
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["nature_heals", "= more ill where nature is worn", "= gap, worn",
                      "= gap, alive"])
        for row in found:
            # a worn nature also makes goods dearer, and that is not what the studies measure
            rising = np.maximum.accumulate(row[:, 0] / row[0, 0])
            heals = np.interp(r.uniform(*MORE_ILL), rising, TRIED)
            out.writerow([f"{heals:.4g}", f"{np.interp(heals, TRIED, rising):.4f}",
                          *(f"{np.interp(heals, TRIED, row[:, k]):.4f}" for k in (1, 2))])
    print("more ill, for each strength tried (median):", np.round(np.median(found, axis=0), 3))


def fitting(most):
    with open(FITTING) as f:
        heals = [float(row["nature_heals"]) for row in csv.DictReader(f)]
    return [{**x, "nature_heals": k} for x, k in list(zip(economy.fitting(200), heals))[:most]]


# ---- the cases -----------------------------------------------------------------------------------
BOTH, NOTHING = FOUR["limits and charge"], {}
NO_HEALTH = {"nature_heals": 0.0}
CASES = {                                            # nobody votes
    "nature stays as it is": (NOTHING, {"still": True}),
    "nothing": (NOTHING, {}),
    "limits": (FOUR["limits"], {}),
    "charge": (FOUR["charge"], {}),
    "limits and charge": (BOTH, {}),
    "a base for all": (NOTHING, {"base": True}),
    "a base, and both": (BOTH, {"base": True}),
    "nothing, no health": (NO_HEALTH, {}),
    "both, no health": ({**BOTH, **NO_HEALTH}, {}),
}
USED, LOVES, ALARM = 0.10, 0.625, 0.5
FEEL = {"neither": {}, "love": {"loves": LOVES}, "alarm": {"sees": ALARM},
        "love and alarm": {"loves": LOVES, "sees": ALARM}}
CASES.update({f"{name}, {feel}": (BOTH, {"votes": True, **more, **FEEL[feel]})
              for name, more in {"money only": {}, "used to it": {"rule_habit": USED},
                                 "can come back": {"returns": True}}.items() for feel in FEEL})
BASED = {f"with a base, {feel}": (BOTH, {"votes": True, "rule_habit": USED, "only_nature": True,
                                         **FEEL[feel]}) for feel in ("neither", "love")}
CASES.update(BASED)                                  # a base for all came fifty years earlier
LIKED, HABITS = (0.40, 0.45, 0.50, 0.55), (0.0, 0.10, 0.20)
SWEPT = {f"{kind}: {liked:.2f}, {habit:.2f}": (way, {"votes": True, "begins": liked,
                                                     "rule_habit": habit})
         for kind, way in FOUR.items() for habit in HABITS for liked in LIKED}
NAMES, SWEPT_NAMES = list(CASES), list(SWEPT)
GROUPED = ["poor health", "joy", "goods"]
SEEN = ["alive", "secure", "in work", "energy", "taken here", "level"] + [
    f"{k}: {who}" for k in GROUPED for who in ASKED]


def look(w, level):
    return [w.alive.mean(), w.secure().mean(), (w.employed | w.in_jg).mean(), w.capacity.mean(),
            w.taken.sum() / w.n, level]


def by_group(w):
    return [poor_health(w), nature.joy(w), w.goods_each]


def one(job):
    """All cases, for one combination of numbers."""
    numbers, seed, draws, sweep = job
    w = World(slumps.build(numbers, SWEDISH, **WHOLE), PEOPLE, seed)
    for _ in range(12 * BEFORE):
        w.one_month()

    def taxes(w):                            # each year, if nothing protects nature
        return economy.live(copy.deepcopy(w), NOTHING, {}, look=lambda x, level: [x.tax])[0][:, 0]

    def run(way, how, luck, w=w, plain=taxes(w)):
        return economy.live(copy.deepcopy(w), way, how, luck, seed, plain, look, by_group)

    found, based = [], copy.deepcopy(w)
    for year in range(YEARS):
        who_pays.change(based, {**who_pays.BOTH, **who_pays.MILD}, year)
        for _ in range(12):
            based.one_month()
    plain = taxes(based)
    for name, (way, how) in CASES.items():
        begin = (based, plain) if name in BASED else ()
        runs = [run(way, how, luck, *begin) for luck in range(draws if how.get("votes") else 1)]
        found.append(runs * (draws if len(runs) == 1 else 1))
    levels = [[run(way, how, luck)[0][:, SEEN.index("level")] for luck in range(draws)]
              for way, how in SWEPT.values()] if sweep else None
    return found, levels


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs)
    sets = fitting(4 if a.quick else a.combinations)
    draws, sweep = (1, 2) if a.quick else (DRAWS, SWEEP)
    lived = in_parallel(one, [(x, i, draws, i < sweep) for i, x in enumerate(sets)], a.jobs)
    np.savez_compressed(
        SAVED, heals=[x["nature_heals"] for x in sets],
        years=np.array([[[run[0] for run in runs] for runs in cases] for cases, _ in lived]),
        votes=np.array([[[run[1] for run in runs] for runs in cases] for cases, _ in lived]),
        errors=np.array([[[run[2] for run in runs] for runs in cases] for cases, _ in lived]),
        swept=np.array([levels for _, levels in lived if levels is not None]))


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

    def less(self, case, what, than, first=41, last=50):
        """-0.05 = 5% less"""
        return self.when(case, what, first, last) / self.when(than, what, first, last) - 1

    def than_still(self, case, what, who):
        """Compared with where nature stays as it is: in people for health, in parts for joy"""
        change = self.less if what == "joy" else self.fewer
        return change(case, f"{what}: {who}", STILL).mean(axis=1)

    def fewer(self, case, what, than):
        return self.when(case, what) - self.when(than, what)

    def worn(self, case):
        return self.when(case, "alive") < WORN

    def lasts(self, case):
        return self.path(case, "level")[..., YEARS - 1] > KEPT

    def swept(self, kind, liked, habit):
        at = SWEPT_NAMES.index(f"{kind}: {liked:.2f}, {habit:.2f}")
        return 100 * float((self.z["swept"][:, at, :, YEARS - 1] > KEPT).mean())

    def enough(self, kind, habit):
        """How many have to like the idea for it to last in half of the societies?"""
        lasts = [self.swept(kind, k, habit) for k in LIKED]
        if lasts[0] >= 50:
            return f"under {100 * LIKED[0]:.0f}"
        if lasts[-1] < 50:
            return f"over {100 * LIKED[-1]:.0f}"
        k = next(i for i, x in enumerate(lasts) if x >= 50)
        part = (50 - lasts[k - 1]) / (lasts[k] - lasts[k - 1])
        return f"{100 * (LIKED[k - 1] + part * (LIKED[k] - LIKED[k - 1])):.0f}"


STILL, BEST = "nature stays as it is", "limits and charge"
UNVOTED = [k for k in NAMES if not CASES[k][1].get("votes")]
VOTED = [k for k in NAMES if CASES[k][1].get("votes")]
WHO = ["all", "poorest fifth", "the middle", "best-off tenth"]


def mid(x, times=100, f=".1f"):
    x = times * np.asarray(x).mean(axis=1)           # one number per combination
    a, b, c = np.percentile(x, [50, 5, 95])
    return f"{a:{f}} ({b:{f}} to {c:{f}})"


def report(z, checks, out=print):
    r = Results(z)
    bad = r.worn("nothing").mean(axis=1) > 0.5

    def table(rows, columns, head=34, wide=24):
        out(" " * head + "".join(f"{k:>{wide}}" for k in columns))
        for row in rows:
            out(f"  {row:{head - 2}}" + "".join(f"{f(row):>{wide}}" for f in columns.values()))

    out("Coupling model v0.23: what nature gives beside goods\n"
        f"{r.count} combinations of numbers, all from places where we take more than nature can "
        f"give;\n{r.draws} draws of luck in the elections; {PEOPLE} people; {BEFORE} years as "
        f"today, then {YEARS} years. Simulated.\nMedians, with the middle 90% in brackets.\n\n"
        "CHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    with open(FITTING) as f:
        rows = [[float(x) for x in row.values()] for row in csv.DictReader(f)]
    fit = 100 * np.median(np.array(rows), axis=0)
    out(f"\nSET: poor health where nature is 20% alive, compared with 80%: {fit[1] - 100:.0f}% "
        f"more ({100 * MORE_ILL[0] - 100:.0f} to {100 * MORE_ILL[1] - 100:.0f})\nNOT SET, a check: "
        f"the poorest fifth have poor health more often than the best-off tenth, by {fit[2]:.1f}\n"
        f"  people of 100 where nature is worn and {fit[3]:.1f} where it is alive")

    out("\nNOBODY VOTES, years 41-50")
    table(UNVOTED, {
        "nature alive": lambda k: mid(r.when(k, "alive")),
        "worn down, of 100": lambda k: f"{100 * r.worn(k).mean():.0f}",
        "poor health, of 100": lambda k: mid(r.when(k, "poor health: all")),
        "joy": lambda k: mid(r.when(k, "joy: all")),
        "goods, % vs still": lambda k: mid(r.less(k, "goods: all", STILL)),
        "in work": lambda k: mid(r.when(k, "in work")),
        "secure": lambda k: mid(r.when(k, "secure"))})
    for text, pick in (("ALL PLACES", bad | True), ("WHERE NATURE IS WORN DOWN WITHOUT PROTECTION",
                                                   bad), ("... AND WHERE IT IS NOT", ~bad)):
        out(f"\n{text} ({pick.sum()} combinations): compared with nature as it was, years 41-50")
        for what, times in (("poor health", "people of 100 more"), ("joy", "% more")):
            out(f"  {what}, {times}")
            for case in ("nothing", "limits", "charge", BEST, "a base for all", "a base, and both"):
                out(f"    {case:28}" + "".join(
                    f"{who}: {100 * np.median(r.than_still(case, what, who)[pick]):+.2f}   "
                    for who in WHO))
    out("\nDOES BETTER HEALTH GIVE SOMETHING BACK? Limits and a charge or nothing, years 41-50")
    for text, a, b in (("with what nature does for health", BEST, "nothing"),
                       ("without it", "both, no health", "nothing, no health")):
        out(f"  {text:34} goods {mid(r.less(a, 'goods: all', b))}%   in work "
            f"{mid(r.when(a, 'in work') - r.when(b, 'in work'))}   poor health "
            f"{mid(r.when(a, 'poor health: all') - r.when(b, 'poor health: all'), f='.2f')}")

    out("\nHOW MUCH OF THIS IS NATURE'S DOING? People of 100 fewer in poor health with limits and "
        "a charge\n  than with nothing, years 41-50 (in brackets: if nature did nothing for "
        "health, so through money)")
    for text, pick in (("where nature would be worn down", bad), ("elsewhere", ~bad)):
        out(f"  {text:34}" + "   ".join("{}: {:.2f} ({:.2f})".format(who, *(
            100 * np.median(r.fewer(b, f"poor health: {who}", a).mean(axis=1)[pick])
            for a, b in ((BEST, "nothing"), ("both, no health", "nothing, no health"))))
            for who in WHO))

    out("\nWITH ELECTIONS, limits and a charge. Of 100 societies (50 of 100 like the idea)")
    table(VOTED, {
        "there after 8 years": lambda k: f"{100 * (r.path(k, 'level')[..., 7] > KEPT).mean():.0f}",
        "after 50": lambda k: f"{100 * r.lasts(k).mean():.0f}",
        "how much of it": lambda k: f"{100 * r.path(k, 'level')[..., -1].mean():.0f}",
        "worn down, 41-50": lambda k: f"{100 * r.worn(k).mean():.0f}"}, wide=20)

    out(f"\nHOW MANY HAVE TO LIKE IT FROM THE START? There after 50 years, of 100 societies "
        f"({len(r.z['swept'])} combinations)")
    for habit in HABITS:
        out(f"  used to a rule: {100 * habit:.0f} votes of 100" + " " * 6 + "".join(
            f"{100 * k:>8.0f}" for k in LIKED) + "    half of them last if")
        for kind in FOUR:
            out(f"    {kind:32}" + "".join(f"{r.swept(kind, k, habit):8.0f}" for k in LIKED)
                + f"    {r.enough(kind, habit)} like it")
    out("  With a base: a base for all came fifty years earlier, and people vote only on nature. "
        "Run\n  separately, after the first way of asking had let them thank nature's protection "
        "for the base.")
    answer(r, bad, fit, out)


def answer(r, bad, fit, out):
    """The predictions in PREDICTIONS_v023.md, one by one."""
    def med(x, pick=slice(None), times=100):
        return times * float(np.median(np.asarray(x).mean(axis=1)[pick]))

    def gain(who):
        what = f"poor health: {who}"
        return med(r.when("nothing", what) - r.when(BEST, what))

    def lasts(k):
        return 100 * r.lasts(k).mean()

    def worn(k):
        return 100 * r.worn(k).mean()

    out("\nPREDICTIONS (see PREDICTIONS_v023.md)")
    out(f"  1 more in poor health where worn down: "
        f"{med(r.less('nothing', 'poor health: all', STILL), bad):+.1f}% (at least 10)")
    out(f"  2 limits and a charge: {med(r.less(BEST, 'poor health: all', 'nothing')):+.1f}% in "
        "poor health (2 to 6 fewer)")
    out(f"  3 fewer in poor health, people of 100: poorest fifth {gain('poorest fifth'):.2f}, "
        f"best-off tenth {gain('best-off tenth'):.2f} (at least twice as many)")
    out(f"  4 the gap: {fit[2]:.1f} where worn, {fit[3]:.1f} where alive (smaller; in England the "
        "extra deaths were 93% and 43%)")
    more = med(r.less(BEST, "goods: all", "nothing")) - med(
        r.less("both, no health", "goods: all", "nothing, no health"))
    out(f"  5 goods because of better health: {more:+.2f}% (less than 1)")
    out(f"  6 joy where worn down {med(r.less('nothing', 'joy: all', STILL), bad):+.0f}% (at least "
        f"20 less); with a base {med(r.less('a base for all', 'joy: all', 'nothing')):+.1f}% "
        "(at least 2 more)")
    out(f"  7 used to it: {lasts('used to it, neither'):.0f}, not: "
        f"{lasts('money only, neither'):.0f} (at least 70)")
    four = {k: r.swept(k, 0.50, 0.10) for k in FOUR}
    out("  8 used to it: " + ", ".join(f"{k} {v:.0f}" for k, v in four.items())
        + f": {max(four.values()) - min(four.values()):.0f} between them (under 20)")
    out("  9 half last if so many like it, for 0, 10 and 20 votes: " + "; ".join(
        f"{kind} " + ", ".join(r.enough(kind, k) for k in HABITS) for kind in FOUR)
        + " (53, 45, at most 40)")
    out(" 10 love, while the protection is there: " + ", ".join(
        f"{k} {lasts(k + ', love') - lasts(k + ', neither'):+.0f}"
        for k in ("money only", "used to it")) + " (less than 5)")
    back = {k: worn("can come back, " + k) for k in FEEL}
    out(" 11 worn down if it can come back: " + ", ".join(f"{k} {v:.0f}" for k, v in back.items())
        + " (love at least 5 more, alarm at least 10 fewer)")
    out(" 12 both: between them")
    out(" 13 with a base: " + ", ".join(
        f"{k} {lasts('with a base, ' + k):.0f}, without {lasts('used to it, ' + k):.0f}"
        for k in ("neither", "love")) + " (within 5)")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, amber, green = "#257de0", "#b93c07", "#e0a32e", "#2f7d5b"
    r = Results(z)
    bad = r.worn("nothing").mean(axis=1) > 0.5
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.4), gridspec_kw=dict(hspace=0.62, wspace=0.42))

    for ax, what, label, title in (
            (axes[0, 0], "poor health", "people of 100, more or fewer",
             "a  Poor health where nature is at risk,\n    compared with nature as it was"),
            (axes[0, 1], "joy", "% more or less", "b  Joy in nature, in the same places")):
        for k, (case, color, text) in enumerate((("nothing", red, "not protected"),
                                                 (BEST, blue, "protected"))):
            for at, who in enumerate(WHO):
                x = 100 * np.median(r.than_still(case, what, who)[bad])
                ax.bar(at + 0.4 * k - 0.2, x, 0.36, color=color, label=text if at == 0 else None)
        ax.axhline(0, color="#999", lw=0.8)
        ax.set(xticks=range(len(WHO)), ylabel=label)
        ax.set_xticklabels(["all", "poorest\nfifth", "the\nmiddle", "best-off\ntenth"])
        ax.set_title(title, pad=22)
        ax.legend(frameon=False, fontsize=7.5, loc="lower left", bbox_to_anchor=(-0.02, 0.98),
                  ncols=2, handlelength=1, columnspacing=1)

    ax = axes[1, 0]
    for habit, color, line, text in ((0.0, red, ":", "never"),
                                     (0.10, amber, "--", "10 votes of 100"),
                                     (0.20, blue, "-", "20 votes")):
        lasts = [np.mean([r.swept(kind, k, habit) for kind in FOUR]) for k in LIKED]
        ax.plot([100 * k for k in LIKED], lasts, color=color, ls=line, lw=1.8, marker="o", ms=4,
                label=text)
    ax.set(xlabel="like the idea from the start, of 100", ylabel="of 100 societies",
           xticks=[100 * k for k in LIKED], ylim=(-3, 103))
    ax.set_title("c  Protection still there after 50 years,\n    if people get used to it", pad=22)
    ax.legend(frameon=False, fontsize=7.5, loc="lower left", bbox_to_anchor=(-0.02, 0.98), ncols=3,
              handlelength=1.8, columnspacing=1)

    ax = axes[1, 1]
    names = {"neither": "neither", "love": "protect what\nthey love", "alarm": "react when it\n"
             "disappears", "love and alarm": "both"}
    for y, feel in enumerate(names):
        ax.barh(y, 100 * r.worn("can come back, " + feel).mean(), 0.6, color=green)
    ax.set(yticks=range(4), yticklabels=names.values(), xlabel="of 100 societies", xlim=(0, None))
    ax.invert_yaxis()
    ax.set_title("d  Nature worn down, if protection can\n    come back and people ...",
                 pad=8)
    for ax in fig.axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=89)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v023_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v023_people.png")
