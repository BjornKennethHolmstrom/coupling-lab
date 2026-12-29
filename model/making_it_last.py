"""What makes a change last? People vote, and owners can fight it. (v0.18)

    python3 making_it_last.py            all of it (about 35 minutes on 2 cores)
    python3 making_it_last.py --quick    a rough look
    python3 making_it_last.py --redraw   tables and figure from saved results

Until now the change was always carried through, year after year for 25 years. Now there is an
election every fourth year. If most people want more, it goes on for four more years. If they only
want to keep what there is, it stops there until the next election. If they do not even want that,
it is undone in four years: the base shrinks, the taxes are lowered, and the fund's shares go
back to the other owners. Once it has been undone it does not come back.

The changes are those of who_pays.py, in the world of other_countries.py where owners can move
their money. Each person is compared with the same person in a society with the same neighbours
where nothing changes. How people vote is described in coupling/voting.py.
"""
import argparse
import copy
import os

import numpy as np

import check
import slumps
import way_there
import who_pays
from coupling import ownership, shocks
from coupling.voting import KINDS, REASONS, TERM, VOTE
from coupling.world import World
from other_countries import AFRAID, MORE, MOVES
from other_countries import more as see_more
from slumps import PEOPLE, SWEDISH
from unpaid_care import in_parallel
from way_there import BEFORE, FLAT, FUND, GAINS, GROWS, NEED, PAYS, YEARS, at_home, gains, left_now
from who_decides import middle
from who_pays import ALL, BOTH, GROUPS, LAND, MILD, USUAL

UNDO = 4                                             # years it takes to undo it all
SLUMP = (1, 18)                                      # begins in the second year, lasts 18 months
DRAWS = 4                                            # different luck in the elections

# the rules of the change, and then how people vote and what else happens
CASES = {
    "today": ({}, {}),
    "work": (BOTH, {}),
    "mild on low pay": ({**BOTH, **MILD}, {}),
    "land": ({**BOTH, **LAND}, {}),
    "land: only the bill": ({**BOTH, **LAND}, {"prices": False}),     # not the cheaper homes
    "all four": ({**BOTH, **ALL}, {}),
    "no fund": (FLAT, {}),
    "base by need": ({**FUND, **NEED, **PAYS}, {}),
    "only a fund, paid out": (FUND, {}),
    "only a fund, unseen": (FUND, {"dividend": False}),
    "mild: in ten years": ({**BOTH, **MILD}, {"pace": 2.5}),
    "mild: in forty years": ({**BOTH, **MILD}, {"pace": 0.625}),
    "mild: no campaign": ({**BOTH, **MILD}, {"money": 0.0}),
    "mild: strong campaign": ({**BOTH, **MILD}, {"money": 0.15}),
    "mild: owners afraid": ({**BOTH, **MILD}, {"afraid": True}),
    "mild: a slump": ({**BOTH, **MILD}, {"slump": True}),
    "mild: undone after two": ({**BOTH, **MILD}, {"patience": 2}),
    "mild: people know": ({**BOTH, **MILD}, {"knows": True}),
    "work: people know": (BOTH, {"knows": True}),
    "mild: no habit": ({**BOTH, **MILD}, {"habit": False}),
    "mild: losses count twice": ({**BOTH, **MILD}, {"losses": 2.0}),
    "mild: 45 like the idea": ({**BOTH, **MILD}, {"begins": 0.45}),
    "mild: 55 like the idea": ({**BOTH, **MILD}, {"begins": 0.55}),
    "mild: no elections": ({**BOTH, **MILD}, {"votes": False}),
}
NAMES = list(CASES)
SAME_LUCK = ("today", "mild: no elections")          # no elections, so one draw is enough
SEEN = way_there.SEEN + MORE + ["level", "goes on"]
VOTERS = ("begins", "money", "habit", "losses", "dividend", "prices")
ASKED = ["all", "poorest fifth", "the middle", "best-off tenth", "tenants", "home owners"]
VOTES = (["year", "level", "keep", "more"] + ["yes: " + k for k in ASKED]
         + ["purse: " + k for k in ASKED] + REASONS)
SAVED = "v018_scores.npz"


def step(w, way, level, before):
    """The rules for this year. `level`: how much of the change is in place, from 0 to 1."""
    way = dict(way)
    going = "on" if level > before else "back" if level < before else "still"
    taxes = {k: USUAL[k] + level * (way.pop(k) - USUAL[k]) for k in USUAL if k in way}
    raised = who_pays.brings_in(w, taxes, way) if taxes else 0.0
    lost = 0.0                                       # what the fund no longer gives
    if taxes:
        left = max(0, round((1 - level) * GROWS)) if going == "on" else 0
        goals = {k + "_goal": USUAL[k] + (taxes[k] - USUAL[k]) / level if going == "on"
                 else taxes[k] for k in ("land_tax", "profit_tax") if k in taxes}
        w.s = w.s.with_changes(**taxes, **goals, taxes_grow=left)
    if "fund" in way:
        way["fund"] = {"on": "new", "still": "", "back": "back"}[going]
        if going != "still":                         # as fast as the rest
            way["fund_years"] = 1 / abs(level - before)
        if going == "back" and way.get("fund_pays"):
            lost = way["fund_goal"] * (before - level) * w.yearly_profit / 12 * w.price
            lost /= way_there.pay_sum(w)
    way_there.change(w, {**way, "years": GROWS}, level * GROWS - 1)
    w.tax = max(0.0, w.tax - raised + lost)


FEELS = ("rule_habit", "minds_price", "minds_bill")          # see coupling/voting.py


def live(w, way, how, luck=0, others=None, seed=0, years=YEARS, see=see_more):
    """Fifty years with elections. As in who_pays.live, and what people answered."""
    voters = KINDS[how.get("kind", "habit")](w, seed=1000 * seed + luck,
                                             **{k: how[k] for k in VOTERS if k in how})
    for k in FEELS:
        if k in how:
            setattr(voters, k, how[k])
    pace, patience = how.get("pace", 1.0) / GROWS, how.get("patience", 1)
    votes, level, going, noes = [], 0.0, 1 if way else 0, 0
    rows, each, seen_by = [], np.zeros((4, years, w.n)), []
    for year in range(years):
        before = level
        if going > 0:
            level = min(1.0, level + pace)
        elif going < 0:
            level = max(0.0, level - falls)
            level = 0.0 if level < 1e-6 else level
        if how.get("afraid") and way:
            w.s = w.s.with_changes(fear=AFRAID if contested(votes, level) else 0.0)
        if how.get("slump") and year == SLUMP[0]:
            shocks.hit(w, "slump", None)
            w.slump_months = w.slump_length = SLUMP[1]
        if way:
            step(w, way, level, before)
        seen = []
        for _ in range(12):
            w.one_month()
            voters.month(w)
            each[:3, year] += w.goods_each, w.hours + w.s.jg_hours * w.in_jg, ~w.secure()
            owns = ownership.net_wealth(w)
            seen.append(way_there.look(w, left_now(w), owns, w.employed | w.in_jg)
                        + see(w) + [level, going])
        each[3, year] = owns
        voters.year_ends(w)
        voters.lives_with_it(w, level)
        seen_by.append(copy.copy(voters))
        rows.append(np.nanmean(seen, axis=0))
        if (year + 1) % TERM or not way:
            continue
        gone, voters.level = level == 0.0, level
        keep, more, yes = voters.election(w, TERM * pace / max(level, pace),
                                          others[year] if how.get("knows") else None)
        votes.append((year + 1, level, keep, more, *asked(w, yes), *asked(w, voters.share),
                      *voters.why))
        if gone and not voters.comes_back or not how.get("votes", True):
            continue
        if voters.comes_back:                        # those who govern decide
            going, falls = voters.decides(keep, more), level / UNDO
            going = 0 if going < 0 and gone else going if level < 1 or going < 0 else 0
            continue
        noes = noes + 1 if keep < 0.5 else 0
        if noes >= patience:
            going, falls = -1, level / UNDO
        elif going < 0:                              # they changed their minds in time
            going = 0
        else:
            going = 1 if keep >= 0.5 and more >= 0.5 and level < 1 else 0
    return np.array(rows), each, np.array(votes), seen_by


def contested(votes, level):
    """Until an election has been won by 55 to 45, owners do not know what is to come."""
    return level > 0 and (not votes or votes[-1][2] < 0.55)


def asked(w, x):
    """The average for some groups, as they are now."""
    left = np.argsort(np.argsort(at_home(w, left_now(w)))) / w.n
    return [float(x[k].mean()) for k in (left >= 0, left < 0.2, abs(left - 0.5) < 0.1, left >= 0.9,
                                         ~w.owns_home, w.owns_home)]


def one(job):
    """All cases, for one combination of numbers."""
    numbers, seed, draws = job
    w = World(slumps.build(numbers, SWEDISH, **MOVES), PEOPLE, seed)
    for _ in range(12 * (BEFORE - 1)):
        w.one_month()
    before, _, _, _ = live(w, {}, {}, years=1)
    before[0, -2:] = 0.0
    left = np.zeros(w.n)
    probe = copy.deepcopy(w)                         # sorted by the year to come if nothing changes
    for _ in range(12):
        probe.one_month()
        left += (at_home(probe, left_now(probe)) - probe.child_need) / 12
    member = who_pays.groups(w, left, ownership.net_wealth(w))
    _, plain, _, plain_seen = live(copy.deepcopy(w), {}, {})
    _, hard, _, _ = live(copy.deepcopy(w), {}, {"slump": True})
    found = []
    for name, (way, how) in CASES.items():
        twin, runs = hard if how.get("slump") else plain, []
        for luck in range(1 if name in SAME_LUCK else draws):
            x = copy.deepcopy(w)
            rows, each, votes, _ = live(x, way, how, luck, plain_seen, seed)
            gained, later = gains(each, twin, w.life, member)
            votes = votes if len(votes) else np.full((YEARS // TERM, len(VOTES)), np.nan)
            runs.append((np.concatenate([before, rows]), gained, later, votes,
                         [x.books_error, x.goods_error, x.money_error]))
        found.append(runs * (draws if len(runs) == 1 else 1))
    return found


def run_all(a):
    sets, _ = slumps.fitting(2 if a.quick else a.combinations)
    draws = 2 if a.quick else DRAWS
    lived = in_parallel(one, [(x, i, draws) for i, x in enumerate(sets)], a.jobs)
    np.savez_compressed(SAVED, **{
        kind: np.array([[[run[k] for run in runs] for runs in cases] for cases in lived])
        for k, kind in enumerate(("years", "gained", "later", "votes", "errors"))})


class Results:
    """Saved results, looked up by name: combinations x draws of luck."""
    def __init__(self, z):
        self.z = {k: z[k] for k in z.files}
        self.count, _, self.draws = self.z["years"].shape[:3]

    def path(self, case, what):
        """... x years; the first is the year before the change"""
        return self.z["years"][:, NAMES.index(case), :, :, SEEN.index(what)]

    def when(self, case, what, first, last):
        """The average of some years, counted from the year when the change begins (1)."""
        return self.path(case, what)[..., first:last + 1].mean(axis=-1)

    def more(self, case, what, first, last):
        """How much more than where nothing changes? 0.05 = 5%"""
        return self.when(case, what, first, last) / self.when("today", what, first, last) - 1

    def gain(self, case, group, what="both"):
        """One number per combination: the average over the draws"""
        return self.z["gained"][:, NAMES.index(case), :, GROUPS.index(group),
                                GAINS.index(what)].mean(axis=1)

    def vote(self, case, what):
        """... x elections: the first is after four years"""
        return self.z["votes"][:, NAMES.index(case), :, :, VOTES.index(what)]

    def alive(self, case, year):
        """Has it not been voted away by the end of this year?"""
        went = self.path(case, "goes on")[..., 1:year + 1]
        return (went >= 0).all(axis=-1)


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.18: what makes a change last?\n"
        f"{r.count} combinations of numbers from v0.14 x {r.draws} draws of luck in the elections; "
        f"{PEOPLE} people;\n{BEFORE} years as today, then {YEARS} years with an election every "
        f"{TERM} years. Simulated.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    out(f"\nDOES IT LAST? Of 100 societies ({r.count * r.draws} runs), and how far it has come "
        "(100 = all of it)")
    heads = ["alive, 8 yrs", "alive, 25", "alive, 50", "level, 25", "level, 50", "all of it, 50",
             "keep, 1st", "more, 1st", "keep, 25"]
    out(f"  {'':<26}" + "".join(f"{h:>15}" for h in heads))
    for case in NAMES[1:]:
        level = r.path(case, "level")
        numbers = [r.alive(case, 8).mean(), r.alive(case, 25).mean(), r.alive(case, 50).mean(),
                   level[..., 25].mean(), level[..., 50].mean(), (level[..., 50] > 0.99).mean(),
                   r.vote(case, "keep")[..., 0].mean(), r.vote(case, "more")[..., 0].mean(),
                   r.vote(case, "keep")[..., 5].mean()]
        out(f"  {case:<26}" + "".join(f"{100 * x:>15.0f}" for x in numbers))
    out("  keep and more: of 100 votes, in the first election and after 24 years")

    out("\nWHY DO THEY VOTE AS THEY DO? Votes of 100 gained or lost by each reason, first election "
        "and after 24 years")
    out(f"  {'':<26}" + "".join(f"{k:>13}" for k in REASONS) + " |"
        + "".join(f"{k:>13}" for k in REASONS))
    for case in NAMES[1:]:
        out(f"  {case:<26}" + " |".join("".join(
            f"{r.vote(case, k)[..., e].mean() / VOTE * 100:>13.1f}" for k in REASONS)
            for e in (0, 5)))

    out("\nWHO WANTS TO KEEP IT, AND WHAT THEIR PURSE TELLS THEM (% of income): first election, "
        "and after 24 years")
    out(f"  {'':<26}" + "".join(f"{k:>16}" for k in ASKED) + " |"
        + "".join(f"{k:>16}" for k in ASKED))
    for case in NAMES[1:]:
        out(f"  {case:<26}" + " |".join("".join(
            f"{100 * r.vote(case, 'yes: ' + k)[..., e].mean():>8.0f}"
            f" ({100 * r.vote(case, 'purse: ' + k)[..., e].mean():+5.1f})" for k in ASKED)
            for e in (0, 5)))

    shown = [("secure", 100, ".1f"), ("in work", 100, ".0f"), ("tax", 100, ".0f"),
             ("machines", 1, ".2f"), ("fund owns", 100, ".0f"), ("base", 100, ".0f"),
             ("inflation", 100, ".1f"), ("public debt", 100, ".0f"), ("richest tenth", 100, ".0f"),
             ("worse here", 100, ".1f")]
    out("\nSOCIETY, years 41-50. Medians of all runs; then compared with where nothing changes, %")
    out(f"  {'':<26}" + "".join(f"{k:>14}" for k, _, _ in shown)
        + "".join(f"{k:>24}" for k in ("goods", "machines", "pay")))
    for case in NAMES:
        out(f"  {case:<26}" + "".join(
            f"{format(scale * np.median(r.when(case, k, 41, 50)), form):>14}"
            for k, scale, form in shown) + "".join(
            f"{middle(r.more(case, k, 41, 50).ravel(), 100, '{:+.1f}'):>24}"
            for k in ("goods", "machines", "pay")))

    out("\nWHO GAINS AND WHO LOSES until 66 (or for 50 years), compared with the same person where "
        "nothing changes,\n% of that person's goods. Averages over the draws, then medians and the "
        "middle 90% of the combinations")
    names = ["all", "income 1", "income 5", "income 10", "wealth 10", "pay 1", "tenants",
             "home owners", "aged 20-34"]
    out(f"  {'':<26}" + "".join(f"{k:>22}" for k in names))
    for case in NAMES[1:]:
        out(f"  {case:<26}" + "".join(
            f"{middle(r.gain(case, k), 100, '{:+.1f}'):>22}" for k in names))
    out("  months without secure basics, poorest tenth, of 100: where nothing changes, and here")
    for case in NAMES[1:]:
        out(f"  {case:<26}" + "".join(f"{middle(r.gain(case, 'income 1', k), 100, '{:.1f}'):>22}"
                                      for k in ("insecure before", "insecure after")))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, amber, grey = "#257de0", "#b93c07", "#e0a32e", "#6b6b6b"
    r = Results(z)
    fig = plt.figure(figsize=(7.2, 8.6))
    grid = fig.add_gridspec(2, 2, height_ratios=[1, 1.9], hspace=0.36, wspace=0.3)
    years = np.arange(0, YEARS + 1)

    ax = fig.add_subplot(grid[0, 0])
    lines = {"mild on low pay": (blue, "-", "base and fund, milder tax on low pay"),
             "only a fund, paid out": (amber, "--", "only a fund, paid out to all"),
             "only a fund, unseen": (grey, ":", "only a fund, nobody notices"),
             "land": (red, "-.", "base and fund, tax on land")}
    for case, (color, line, text) in lines.items():
        ax.plot(years, [100 * r.alive(case, y).mean() for y in years], color=color, ls=line, lw=1.7,
                label=text)
    ax.set(xticks=[0, 10, 20, 30, 40, 50], ylim=(-3, 104), xlabel="year",
           ylabel="of 100 societies")
    ax.set_title("a  Not voted away", pad=50)
    ax.legend(frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(-0.02, 0.99),
              borderpad=0)

    ax = fig.add_subplot(grid[0, 1])
    who = {"all": "all", "poorest fifth": "poorest fifth", "the middle": "the middle",
           "best-off tenth": "best-off tenth", "tenants": "tenants", "home owners": "home owners"}
    for case, color, marker, text in (
            ("mild on low pay", blue, "o", "milder tax on low pay"),
            ("land", red, "D", "tax on land")):
        ax.scatter([100 * r.vote(case, "yes: " + g)[..., 0].mean() for g in who], range(len(who)),
                   color=color, marker=marker, s=30, label=text, zorder=3)
    ax.axvline(50, color="#999", lw=0.8)
    ax.set(yticks=range(len(who)), yticklabels=who.values(), xlabel="want to keep it, of 100")
    ax.invert_yaxis()
    ax.set_title("b  The first election", pad=50)
    ax.legend(frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(-0.02, 0.99),
              borderpad=0, handletextpad=0.2)

    names = {"work": "Tax on work", "mild on low pay": "... milder on low pay (M)",
             "land": "Tax on land", "land: only the bill": "... cheaper homes go unnoticed",
             "all four": "High pay, land, estates, profits",
             "no fund": "Only the base", "base by need": "Base by need",
             "only a fund, paid out": "Only a fund, paid out to all",
             "only a fund, unseen": "... nobody notices",
             "mild: in ten years": "M in ten years, not 25",
             "mild: in forty years": "M in forty years", "mild: no campaign": "M, no campaign",
             "mild: strong campaign": "M, strong campaign",
             "mild: owners afraid": "M, owners afraid",
             "mild: a slump": "M, a slump in the second year",
             "mild: undone after two": "M, two votes needed to undo it",
             "mild: people know": "M, people know what else would be",
             "mild: no habit": "M, people never get used to it",
             "mild: losses count twice": "M, losses count twice",
             "mild: 45 like the idea": "M, 45 of 100 like the idea",
             "mild: 55 like the idea": "M, 55 of 100 like the idea"}
    ax = fig.add_subplot(grid[1, :])
    for y, case in enumerate(names):
        lasts = 100 * r.alive(case, YEARS).mean()
        far = 100 * r.path(case, "level")[..., YEARS].mean()
        ax.plot([far, lasts], [y, y], color="#cfcfcf", lw=2, zorder=1)
        ax.scatter(lasts, y, color=blue, s=30, zorder=3, label="still there after 50 years, of 100")
        ax.scatter(far, y, color="white", edgecolor=red, marker="D", s=46, lw=1.4, zorder=2,
                   label="how far it has come, on average (100 = all of it)")
    ax.legend(*(x[:2] for x in ax.get_legend_handles_labels()), frameon=False, fontsize=7.5,
              ncols=2, loc="lower left", bbox_to_anchor=(-0.01, 0.995), handletextpad=0.2)
    ax.set(yticks=range(len(names)), yticklabels=names.values(), xlim=(-3, 103),
           xticks=[0, 25, 50, 75, 100])
    ax.grid(axis="x", color="#e6e6e6", lw=0.7)
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_title("c  What makes it last, and how far does it get?", pad=22, x=-0.42)
    for ax in fig.axes:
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
    with open("v018_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v018_votes.png")
