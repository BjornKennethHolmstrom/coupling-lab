"""Do our main conclusions stand if the world works in another way than we think? (v0.19)

    python3 rival_ideas.py            all of it (about an hour on 2 cores)
    python3 rival_ideas.py --quick    a rough look
    python3 rival_ideas.py --redraw   tables and figure from saved results

We have often tried other numbers. But all numbers share the same ideas of how people, companies
and voters behave, and if such an idea is wrong, no number will show it. So here we change the
ideas.

1. How the economy works: six rival ideas, one at a time. Do people work less when they are secure?
   Does a base raise low pay, or lower it? Does it end up as rent?
2. How people vote: four rival ideas (see coupling/voting.py).

The changes are those of who_pays.py and making_it_last.py. Each conclusion is written down as a
question with a yes or no for each combination of numbers, before the full run.
"""
import argparse
import copy
import os

import numpy as np

import check
import making_it_last as votes
import slumps
import way_there
import who_pays
from coupling import ownership
from coupling.world import World
from other_countries import MORE, MOVES
from other_countries import more as see_more
from slumps import PEOPLE, SWEDISH
from unpaid_care import in_parallel
from way_there import BEFORE, FLAT, FUND, GAINS, YEARS, at_home, gains, left_now
from who_decides import middle
from who_pays import BOTH, GROUPS, LAND, MILD

WAYS = {"today": {}, "work": BOTH, "mild on low pay": {**BOTH, **MILD}, "land": {**BOTH, **LAND},
        "only the base": FLAT, "only the fund": FUND}
IDEAS = {                                            # what changes, and how money is limited
    "as we assume": ({}, SWEDISH),
    "work as before": ({"decide_as": True}, SWEDISH),
    "low pay rises": ({"base_moves_pay": 0.39}, SWEDISH),       # Rothstein 2010 on two kinds of ...
    "employers take a part": ({"base_moves_pay": -0.27}, SWEDISH),    # ... support in the USA
    "landlords take a third": ({"rents_take": 1 / 3}, SWEDISH),       # Viren 2013; others find none
    "land tax goes unnoticed": ({"land_noticed": 0.0}, SWEDISH),      # Elinder and Persson 2017
    "limits are real resources": ({}, "by resources"),
}
RUNS = [(idea, way) for idea in IDEAS for way in WAYS]
SEEN = who_pays.SEEN + MORE

KINDS = ["habit", "not their own purse", "enough", "talk", "camps"]
VOTED = {k: votes.CASES[k] for k in (
    "today", "mild on low pay", "land", "only a fund, paid out", "only a fund, unseen",
    "mild: in ten years", "mild: in forty years", "mild: strong campaign", "mild: people know")}
BALLOTS = [(kind, case) for kind in KINDS for case in VOTED]
DRAWS = 3
SAVED = "v019_scores.npz"


def economy(job):
    """All ways under one idea, for one combination of numbers."""
    idea, numbers, seed = job
    rules, budget = IDEAS[idea]
    w = World(slumps.build(numbers, budget, **MOVES), PEOPLE, seed)
    for _ in range(12 * (BEFORE - 1)):
        w.one_month()
    before, _, _ = who_pays.live(w, None, 1, more=see_more)
    left = np.zeros(w.n)
    probe = copy.deepcopy(w)                         # sorted by the year to come if nothing changes
    for _ in range(12):
        probe.one_month()
        left += (at_home(probe, left_now(probe)) - probe.child_need) / 12
    member = who_pays.groups(w, left, ownership.net_wealth(w))
    # from now on the world works in this way, with or without the change
    if rules.get("decide_as"):
        w.decide_as = (w.s, w.tax)
    w.s = w.s.with_changes(**{k: v for k, v in rules.items() if k != "decide_as"})
    found, twin = [], None
    for way in WAYS.values():
        x = copy.deepcopy(w)
        rows, each, _ = who_pays.live(x, way, YEARS, more=see_more)
        twin = each if twin is None else twin
        gained, later = gains(each, twin, w.life, member)
        found.append((np.concatenate([before, rows]), gained, later,
                      [x.books_error, x.goods_error, x.money_error]))
    return found


def ballots(job):
    """All cases with one idea of how people vote, for one combination of numbers."""
    kind, numbers, seed, draws = job
    votes.CASES = {k: (way, {**how, "kind": kind}) for k, (way, how) in VOTED.items()}
    return [[(run[0], run[1], run[3], run[4]) for run in runs]
            for runs in votes.one((numbers, seed, draws))]


def run_all(a):
    sets, _ = slumps.fitting(2 if a.quick else a.combinations)
    draws = 2 if a.quick else DRAWS
    lived = in_parallel(economy, [(k, x, i) for i, x in enumerate(sets) for k in IDEAS], a.jobs)
    lived = [sum(lived[i:i + len(IDEAS)], []) for i in range(0, len(lived), len(IDEAS))]
    voted = in_parallel(ballots, [(k, x, i, draws) for i, x in enumerate(sets) for k in KINDS],
                        a.jobs)
    voted = [sum(voted[i:i + len(KINDS)], []) for i in range(0, len(voted), len(KINDS))]
    np.savez_compressed(
        SAVED, **{name: np.array([[run[k] for run in runs] for runs in lived])
                  for k, name in enumerate(("years", "gained", "later", "errors"))},
        **{"v_" + name: np.array([[[run[k] for run in runs] for runs in cases] for cases in voted])
           for k, name in enumerate(("years", "gained", "votes", "errors"))})


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z = {k: z[k] for k in z.files}
        self.count, self.draws = len(z["years"]), z["v_years"].shape[2]

    # ---- the economy: one number per combination
    def when(self, idea, way, what, first=41, last=50):
        """The average of some years, counted from the year when the change begins (1)."""
        rows = self.z["years"][:, RUNS.index((idea, way)), :, SEEN.index(what)]
        return np.nanmean(rows[:, first:last + 1], axis=1)

    def more(self, idea, way, what, first=41, last=50):
        """How much more than where nothing changes? 0.05 = 5%"""
        return (self.when(idea, way, what, first, last)
                / self.when(idea, "today", what, first, last) - 1)

    def gain(self, idea, way, group, what="both"):
        return self.z["gained"][:, RUNS.index((idea, way)), GROUPS.index(group),
                                GAINS.index(what)]

    # ---- the votes: combinations x draws
    def path(self, kind, case, what):
        """... x years; the first is the year before the change"""
        return self.z["v_years"][:, BALLOTS.index((kind, case)), :, :, votes.SEEN.index(what)]

    def there(self, kind, case, year=YEARS):
        """Is anything of the change left?"""
        return self.path(kind, case, "level")[..., year] > 0

    def level(self, kind, case, year=YEARS):
        return self.path(kind, case, "level")[..., year]

    def undone_first(self, kind, case):
        """The year when it first begins to be undone, or never (inf)"""
        back = self.path(kind, case, "goes on")[..., 1:] < 0
        return np.where(back.any(axis=-1), back.argmax(axis=-1) + 1, np.inf)

    def first(self, kind, case, what):
        """In the first election"""
        return self.z["v_votes"][:, BALLOTS.index((kind, case)), :, 0, votes.VOTES.index(what)]


# ---- the conclusions, as questions with a yes or no for each combination ------------------------
ABOUT_MONEY = {
    "A base and a fund give the poorest tenth fewer months without security":
        lambda r, i: r.gain(i, "work", "income 1", "insecure after")
        < r.gain(i, "work", "income 1", "insecure before"),
    "That security comes from the base, more than from the fund":
        lambda r, i: r.gain(i, "only the base", "income 1", "insecure after")
        < r.gain(i, "only the fund", "income 1", "insecure after"),
    "The poorest tenth also gain in money and wealth":
        lambda r, i: r.gain(i, "work", "income 1") > 0,
    "A milder tax on low pay is better for the lowest paid than a flat one":
        lambda r, i: r.gain(i, "mild on low pay", "pay 1") > r.gain(i, "work", "pay 1"),
    "A tax on land is worse for the poorest tenth than a tax on work":
        lambda r, i: r.gain(i, "land", "income 1") < r.gain(i, "work", "income 1"),
    "The fund makes wealth more even":
        lambda r, i: r.when(i, "only the fund", "richest tenth")
        < r.when(i, "today", "richest tenth"),
    "People on average can buy a little less":
        lambda r, i: r.gain(i, "work", "all", "goods") < 0,
    "Companies keep at least three quarters of their machines":
        lambda r, i: r.more(i, "work", "machines") > -0.25,
}
COMES = "mild on low pay"                            # the base that comes every month
ABOUT_VOTES = {                                      # each for all runs with one idea together
    "What comes every month lasts more often than a tax on land":
        lambda r, k: (r.there(k, COMES).mean(), r.there(k, "land").mean()),
    "... and than a fund that nobody notices":
        lambda r, k: (r.there(k, COMES).mean(), r.there(k, "only a fund, unseen").mean()),
    "Most changes that are undone are voted away in the first two elections":
        lambda r, k: (undone_early(r, k), 0.5),
    "It often gets stuck: after 25 years less than 80% is in place, where it is left":
        lambda r, k: (0.8, left_level(r, k, COMES, 25)),
    "In ten years it gets further than in forty":
        lambda r, k: (r.level(k, "mild: in ten years").mean(),
                      r.level(k, "mild: in forty years").mean()),
    "... and lasts at least as often":
        lambda r, k: (r.there(k, "mild: in ten years").mean() + 0.02,
                      r.there(k, "mild: in forty years").mean()),
    "A strong campaign stops a change more often than it undoes it":
        lambda r, k: (stopped(r, k), r.there(k, COMES).mean()
                      - r.there(k, "mild: strong campaign").mean()),
    "When people know how they would have fared otherwise, less of it comes about":
        lambda r, k: (r.level(k, COMES).mean(), r.level(k, "mild: people know").mean()),
}


def undone_early(r, kind):
    """Of all changes that begin to be undone, how many after the first two elections?"""
    when = np.concatenate([r.undone_first(kind, k).ravel() for k in list(VOTED)[1:]])
    when = when[np.isfinite(when)]
    return (when <= 9).mean() if len(when) else np.nan


def left_level(r, kind, case, year):
    there = r.there(kind, case, year)
    return r.level(kind, case, year)[there].mean() if there.any() else np.nan


def stopped(r, kind):
    """How much less is in place in the societies where some of it is left, with a campaign"""
    return (left_level(r, kind, COMES, YEARS)
            - left_level(r, kind, "mild: strong campaign", YEARS))


def report(z, out=print):
    r = Results(z)
    checks, _ = check.run_all(quiet=True)
    out("Coupling model v0.19: do our conclusions stand if the world works in another way?\n"
        f"{r.count} combinations of numbers from v0.14; {PEOPLE} people; {BEFORE} years as today, "
        f"then {YEARS} years.\nVotes: {r.draws} draws of luck for each. Simulated.\n\nCHECKS")
    for line in checks:
        out(line)
    for name in ("errors", "v_errors"):
        books, goods, money = r.z[name].reshape(-1, 3).max(axis=0)
        out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
            f"{goods:.0e},\n  money that came from nowhere {money:.0e}")
    ideas = list(IDEAS)
    out(f"\n1. HOW THE ECONOMY WORKS. In how many of {r.count} combinations does it hold?")
    out(f"  {'':<72}" + "".join(f"{k:>27}" for k in ideas))
    for text, holds in ABOUT_MONEY.items():
        out(f"  {text:<72}" + "".join(f"{int(holds(r, i).sum()):>27}" for i in ideas))
    out("\n  Compared with the same person where nothing changes, % of that person's goods. Median "
        "(middle 90%)")
    for group in ("income 1", "pay 1", "income 5", "all", "income 10"):
        out(f"\n  {group:<18}" + "".join(f"{k:>27}" for k in ideas))
        for way in list(WAYS)[1:]:
            out(f"  {way:<18}" + "".join(
                f"{middle(r.gain(i, way, group), 100, '{:+.1f}'):>27}" for i in ideas))
    out(f"\n  months without secure basics, poorest tenth, of 100: before, and after\n  {'':<18}"
        + "".join(f"{k:>27}" for k in ideas))
    for way in list(WAYS)[1:]:
        out(f"  {way:<18}" + "".join(
            f"{100 * np.median(r.gain(i, way, 'income 1', 'insecure before')):>19.1f} ->"
            f"{100 * np.median(r.gain(i, way, 'income 1', 'insecure after')):>5.1f}"
            for i in ideas))
    for what, scale, form in (("tax", 100, "{:.0f}"), ("hours", 1, "{:.2f}"),
                              ("in work", 100, "{:.0f}"), ("goods", 1, "{:.2f}"),
                              ("machines", 1, "{:.2f}"), ("pay", 1, "{:.2f}"),
                              ("richest tenth", 100, "{:.0f}"), ("inflation", 100, "{:.1f}")):
        out(f"\n  {what:<18}" + "".join(f"{k:>27}" for k in ideas))
        for way in WAYS:
            out(f"  {way:<18}" + "".join(
                f"{middle(r.when(i, way, what), scale, form):>27}" for i in ideas))

    out("\n2. HOW PEOPLE VOTE. Does it hold, all runs with one idea taken together?")
    out(f"  {'':<82}" + "".join(f"{k:>24}" for k in KINDS))
    for text, two in ABOUT_VOTES.items():
        found = [two(r, k) for k in KINDS]
        out(f"  {text:<82}" + "".join(
            f"{answer(a, b) + f' {100 * a:.0f} / {100 * b:.0f}':>24}" for a, b in found))
    out("\n  Of 100 societies: something is left after 50 years; and how much is in place then, on "
        "average (100 = all)")
    out(f"  {'':<26}" + "".join(f"{k:>24}" for k in KINDS))
    for case in list(VOTED)[1:]:
        out(f"  {case:<26}" + "".join(
            f"{100 * r.there(k, case).mean():>16.0f} / {100 * r.level(k, case).mean():>5.0f}"
            for k in KINDS))
    out("\n  In the first election, of 100 votes: to keep it; and to take more steps")
    for case in list(VOTED)[1:]:
        out(f"  {case:<26}" + "".join(
            f"{100 * r.first(k, case, 'keep').mean():>16.0f} / "
            f"{100 * r.first(k, case, 'more').mean():>5.0f}" for k in KINDS))


def answer(a, b):
    return "?" if not np.isfinite(a + b) else "yes" if a > b else "no"


def word(a, b):
    """For the figure. Barely: by less than 5 of 100 (what lasts in all cannot last more often)."""
    if not np.isfinite(a + b):
        return "nothing undone"
    return "barely" if b < a < b + 0.05 and a <= 1 else answer(a, b)


def draw(z, path):
    """The figure for the site: two tables of what holds."""
    import textwrap

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    plt.rcParams.update({"font.size": 8, "savefig.dpi": 300, "savefig.bbox": "tight"})
    blues = LinearSegmentedColormap.from_list("blues", ["#ffffff", "#cfe1f7", "#1c5cab"])
    r = Results(z)
    fig, (up, down) = plt.subplots(2, 1, figsize=(7.2, 8.6), gridspec_kw={"hspace": 0.42})

    def table(ax, title, texts, heads, shares, words):
        ax.imshow(shares, cmap=blues, vmin=0, vmax=1, aspect="auto")
        for y, row in enumerate(words):
            for x, word in enumerate(row):
                ax.text(x, y, word, ha="center", va="center",
                        color="white" if shares[y][x] > 0.7 else "black")
        ax.set(xticks=range(len(heads)), yticks=range(len(texts)))
        ax.set_xticklabels([textwrap.fill(k, 12) for k in heads], fontsize=7)
        ax.set_yticklabels([textwrap.fill(k, 40) for k in texts], fontsize=7)
        ax.xaxis.tick_top()
        ax.tick_params(length=0)
        ax.set_xticks(np.arange(len(heads)) + 0.5, minor=True)
        ax.set_yticks(np.arange(len(texts)) + 0.5, minor=True)
        ax.grid(which="minor", color="white", lw=2)
        ax.tick_params(which="minor", length=0)
        ax.spines[:].set_visible(False)
        ax.set_title(title, loc="left", x=-0.62, pad=12, fontsize=9)

    counts = np.array([[holds(r, i).mean() for i in IDEAS] for holds in ABOUT_MONEY.values()])
    table(up, f"a  Rival ideas of how the economy works\n    In how many of {r.count} "
          "combinations of numbers does it hold?", ABOUT_MONEY, IDEAS, counts,
          [[f"{x * r.count:.0f}" for x in row] for row in counts])
    found = [[word(*two(r, k)) for k in KINDS] for two in ABOUT_VOTES.values()]
    heads = ["habit (as in v0.18)", *KINDS[1:]]
    table(down, "b  Rival ideas of how people vote\n    Does it hold?", ABOUT_VOTES, heads,
          [[{"yes": 0.6, "barely": 0.25}.get(x, 0.0) for x in row] for row in found], found)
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
    saved = np.load(SAVED)
    with open("v019_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, both)
    draw(saved, "v019_rivals.png")
