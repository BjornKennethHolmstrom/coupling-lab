"""A land tax that starts when a home gets a new owner. Is it kinder, and does it last? (v0.24)

    python3 a_kinder_land_tax.py            all of it (about 45 minutes on 2 cores)
    python3 a_kinder_land_tax.py --quick    a rough look
    python3 a_kinder_land_tax.py --redraw   tables and figure from saved results

In v0.17 a tax on land hurt many who are poor, because they own their home and it became cheaper
the day the tax was decided. In v0.18 most societies voted it away. Here are four ways to be
kinder. The tax starts for each home when it gets a new owner. Or it may only take a small part of
what a household has to live on. Or it is shared out alike, instead of lowering the tax on work. Or
the first part of the land under every home is free of tax, so that cheap homes are hardly taxed.

Everything else is as in making_it_last.py: a base income, a fund that owns half of the companies,
and owners who can move their money abroad. Some owners now move to another home now and then. And
buyers may, or may not, think of the tax when they decide what to pay.
"""
import argparse
import copy
import os

import numpy as np

import check
import making_it_last
import slumps
import way_there
import who_pays
from coupling import ownership
from coupling.voting import REASONS, TERM, VOTE
from coupling.world import World
from making_it_last import SEEN as SEEN_BEFORE
from making_it_last import VOTES, asked, live
from other_countries import MOVES
from other_countries import more as see_more
from slumps import PEOPLE, SWEDISH
from unpaid_care import in_parallel
from way_there import BEFORE, GAINS, YEARS, at_home, gains, left_now
from who_decides import middle
from who_pays import BOTH, GROUPS, LAND, MILD

DRAWS = 4                                            # different luck in the elections
MOVING = (0.015, 0.06)                               # owners who move to another home each year
LOCKS = (0.2, 0.7)                                   # how much a tax that takes all holds them back
NEXT = {"land_spares": "owners"}
ALIKE = {"land_to_all": 1.0}
FREE = 0.7                                           # of what an average place gives
SMALL = 0.35                                         # brings in as much as if that part is free
WAYS = {
    "today": {},
    "work pays": BOTH,
    "milder on low pay": {**BOTH, **MILD},
    "at once": {**BOTH, **LAND},
    "next owner": {**BOTH, **LAND, **NEXT},
    "next owner, or after the children": {**BOTH, **LAND, "land_spares": "heirs"},
    "next owner, landlords at once": {**BOTH, **LAND, **NEXT, "land_spares_lets": False},
    "at most 5% of income": {**BOTH, **LAND, "land_cap": 0.05},
    "first part free": {**BOTH, **LAND, "land_free": FREE},
    "first part free, next owner": {**BOTH, **LAND, "land_free": FREE, **NEXT},
    "at once, a smaller tax": {**BOTH, **LAND, "land_tax": SMALL},
    "at once, shared out": {**BOTH, **LAND, **ALIKE},
    "next owner, shared out": {**BOTH, **LAND, **NEXT, **ALIKE},
}
TAXED = list(WAYS)[3:]
BLIND = {"land_noticed": 0.0}                        # buyers do not think of the tax
USED = {"rule_habit": 0.10}                          # people get used to a rule, see v0.23
NOBODY = {"votes": False}
# the rules of the change, how people vote, and what buyers know
CASES = {k: (way, NOBODY, {}) for k, way in WAYS.items()}
CASES.update({f"{k} (buyers unaware)": (WAYS[k], NOBODY, BLIND)
              for k in ("at once", "next owner", "next owner, shared out")})
CASES.update({f"vote: {k}": (WAYS[k], {}, {}) for k in list(WAYS)[1:]})
CASES.update({
    "vote: at once (buyers unaware)": (WAYS["at once"], {}, BLIND),
    "vote: next owner (buyers unaware)": (WAYS["next owner"], {}, BLIND),
    "vote: at once, only the bill counts": (WAYS["at once"], {"prices": False}, {}),
    "vote: next owner, only the bill counts": (WAYS["next owner"], {"prices": False}, {}),
    "vote: next owner, the spared do not mind": (WAYS["next owner"], {"minds_price": 0.0}, {}),
    "vote: next owner, the spared mind in full": (WAYS["next owner"], {"minds_price": 1.0}, {}),
    "vote: next owner, buyers knew": (WAYS["next owner"], {"minds_bill": 0.0}, {}),
    "vote: at once, used to it": (WAYS["at once"], USED, {}),
    "vote: next owner, used to it": (WAYS["next owner"], USED, {}),
    "vote: first part free, used to it": (WAYS["first part free"], USED, {}),
    "vote: at once, 55 like it": (WAYS["at once"], {"begins": 0.55}, {}),
    "vote: next owner, 55 like it": (WAYS["next owner"], {"begins": 0.55}, {}),
    "vote: first part free, 55 like it": (WAYS["first part free"], {"begins": 0.55}, {}),
})
NAMES = list(CASES)
VOTED = [k for k in NAMES if k.startswith("vote: ")]
OWN = ["land gives", "spared", "a home costs", "moves made", "moves missed", "own their home"]
SEEN = SEEN_BEFORE[:-2] + OWN + SEEN_BEFORE[-2:]
SAVED = "v024_scores.npz"


def see(w):
    """What the tax brings in (part of all pay), the part of the owned homes that it spares yet,
    what a home costs, and how many have moved or stayed since the start."""
    s, place = w.s, w.s.place_rent * w.rent_level * w.price
    free, part = ownership.spared(w)
    lets = ownership.private_homes(w) * w.plot_let
    owns = max(1, int(w.owns_home.sum()))
    return see_more(w) + [
        (float((w.owns_home * w.land_bill).sum()) + s.land_tax * (1 - part) * lets * place)
        / way_there.pay_sum(w),
        float(free.sum()) / owns if s.land_tax > 0 else 1.0, w.land_value / w.price,
        w.moves_made, w.moves_missed, w.owns_home.mean()]


def fitting(most):
    """The societies of v0.14, and for each how often owners move and what holds them back."""
    sets, _ = slumps.fitting(24)
    r = np.random.default_rng(24)
    places = [(r.permutation(24) + 0.5) / 24 for _ in range(2)]
    return [{**x, "owners_move": MOVING[0] + a * (MOVING[1] - MOVING[0]),
             "land_locks": LOCKS[0] + b * (LOCKS[1] - LOCKS[0])}
            for x, a, b in zip(sets, *places)][:most]


def one(job):
    """All cases, for one combination of numbers."""
    numbers, seed, draws = job
    w = World(slumps.build(numbers, SWEDISH, **MOVES), PEOPLE, seed)
    for _ in range(12 * (BEFORE - 1)):
        w.one_month()
    before, _, _, _ = live(w, {}, {}, years=1, see=see)
    before[0, -2:] = 0.0
    w.moves_made = w.moves_missed = 0
    left = np.zeros(w.n)
    probe = copy.deepcopy(w)                         # sorted by the year to come if nothing changes
    for _ in range(12):
        probe.one_month()
        left += (at_home(probe, left_now(probe)) - probe.child_need) / 12
    member = who_pays.groups(w, left, ownership.net_wealth(w))
    _, plain, _, seen_by = live(copy.deepcopy(w), {}, {}, see=see)
    found = []
    for name, (way, how, knows) in CASES.items():
        runs = []
        for luck in range(draws if name in VOTED else 1):
            x = copy.deepcopy(w)
            x.s = x.s.with_changes(**knows)
            rows, each, votes, _ = live(x, way, how, luck, seen_by, seed, see=see)
            gained, later = gains(each, plain, w.life, member)
            votes = votes if len(votes) else np.full((YEARS // TERM, len(VOTES)), np.nan)
            runs.append((np.concatenate([before, rows]), gained, later, votes,
                         [x.books_error, x.goods_error, x.money_error]))
        found.append(runs * (draws if len(runs) == 1 else 1))
    return found


def run_all(a):
    draws = 2 if a.quick else DRAWS
    lived = in_parallel(one, [(x, i, draws)
                              for i, x in enumerate(fitting(2 if a.quick else a.combinations))],
                        a.jobs)
    np.savez_compressed(SAVED, **{
        kind: np.array([[[run[k] for run in runs] for runs in cases] for cases in lived])
        for k, kind in enumerate(("years", "gained", "later", "votes", "errors"))})


class Results(making_it_last.Results):
    """Saved results, looked up by name: combinations x draws of luck."""
    def path(self, case, what):
        return self.z["years"][:, NAMES.index(case), :, :, SEEN.index(what)]

    def gain(self, case, group, what="both"):
        return self.z["gained"][:, NAMES.index(case), :, GROUPS.index(group),
                                GAINS.index(what)].mean(axis=1)

    def later(self, case, what=0):
        return self.z["later"][:, NAMES.index(case), :, what].mean(axis=1)

    def vote(self, case, what):
        return self.z["votes"][:, NAMES.index(case), :, :, VOTES.index(what)]

    def lasts(self, case, year=YEARS):
        return 100 * self.alive(case, year).mean()

    def ends(self, case):
        """In which year did they begin to undo it? For all where they did."""
        went = self.path(case, "goes on")[..., 1:] < 0
        return went.argmax(axis=-1)[went.any(axis=-1)] + 1


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.24: a land tax that starts with the next owner\n"
        f"{r.count} combinations of numbers from v0.14; {r.draws} draws of luck in the elections; "
        f"{PEOPLE} people;\n{BEFORE} years as today, then {YEARS} years. Simulated. Medians, with "
        "the middle 90% in brackets.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")
    quiet = [k for k in NAMES if k not in VOTED]

    out("\nWHAT THE TAX BRINGS IN, % of all pay, and whose homes are still spared (nobody votes)")
    ages = [(1, 5), (6, 10), (11, 15), (16, 20), (21, 25), (26, 30), (41, 50)]
    out(f"  {'years':<40}" + "".join(f"{f'{a}-{b}':>9}" for a, b in ages)
        + "   tax on work, 41-50   price at once   moves missed, %")
    for case in quiet[1:]:
        if "work" in case or "milder" in case:
            continue
        price = r.when(case, "a home costs", 1, 1) / r.when("today", "a home costs", 1, 1) - 1
        if "first part free" in case:                    # an average home, partly free of tax
            price = price * (1 - FREE)
        made, missed = (r.path(case, k)[..., -1] for k in ("moves made", "moves missed"))
        out(f"  {case:<40}" + "".join(
            f"{100 * np.median(r.when(case, 'land gives', a, b)):>9.1f}" for a, b in ages)
            + f"{100 * np.median(r.when(case, 'tax', 41, 50)):>21.1f}"
            + f"{100 * np.median(price):>+16.0f}{100 * np.median(missed / (made + missed)):>18.0f}")
    for case in ("next owner", "next owner, or after the children"):
        out(f"  {'spared, ' + case:<40}" + "".join(
            f"{100 * np.median(r.when(case, 'spared', a, b)):>9.0f}" for a, b in ages))

    groups = [("income 1", "poorest tenth"), ("poorest fifth, tenants", "... fifth, rent"),
              ("poorest fifth, owners", "... fifth, own"), ("income 5", "fifth tenth"),
              ("income 10", "best-off tenth"), ("tenants", "tenants"),
              ("home owners", "home owners"), ("aged 20-34", "aged 20-34"),
              ("aged 50-61", "aged 50-61"), ("all", "all")]
    for what, text in (("both", "Goods until 66 (or for 50 years) and what they own then"),
                       ("goods", "Only the goods")):
        out(f"\nWHO GAINS AND WHO LOSES? {text}, compared with the\nsame person where nothing "
            "changes, in % of that person's goods")
        out(f"  {'':<40}" + "".join(f"{k:>16}" for _, k in groups) + f"{'come later*':>16}")
        for case in quiet[1:]:
            out(f"  {case:<40}" + "".join(
                f"{100 * np.nanmedian(r.gain(case, g, what)):>+16.1f}" for g, _ in groups)
                + f"{100 * np.median(r.later(case)):>+16.1f}")
    out("  * those who are 20 after the change has begun, only what they buy")
    out("\nCOMPARED WITH THE CHANGE PAID FOR BY WORK, points, and in how many of the "
        f"{r.count} combinations it is better")
    out(f"  {'':<40}" + "".join(f"{k:>28}" for _, k in groups[:3] + groups[6:7]))
    for case in quiet[2:]:
        cells = []
        for g, _ in groups[:3] + groups[6:7]:
            d = r.gain(case, g) - r.gain("work pays", g)
            cells.append(f"{middle(d, 100) + f' {(d > 0).sum():>3}':>28}")
        out(f"  {case:<40}" + "".join(cells))

    out("\nDOES IT LAST? Of 100 societies with elections (50 of 100 like the idea from the start), "
        "and why.\nReasons: votes of 100, in the first election and after 24 years")
    out(f"  {'':<40}" + "".join(f"{k:>12}" for k in ("after 8", "after 24", "after 50",
                                                     "all of it")) + "  undone after |"
        + "".join(f"{k:>11}" for k in REASONS) + " |" + "".join(f"{k:>11}" for k in REASONS))
    for case in VOTED:
        ends = r.ends(case)
        out(f"  {case[6:]:<40}" + "".join(f"{r.lasts(case, y):>12.0f}" for y in (8, 24, 50))
            + f"{100 * (r.path(case, 'level')[..., -1] > 0.99).mean():>12.0f}"
            + (f"{np.median(ends):>8.0f} years" if len(ends) else f"{'':>14}") + " |"
            + " |".join("".join(f"{r.vote(case, k)[..., e].mean() / VOTE * 100:>11.1f}"
                                for k in REASONS) for e in (0, 5)))
    out("\nWHO WANTS TO KEEP IT? Of 100, in the first election and after 24 years (what their "
        "purse says, % of income)")
    who = ["all", "poorest fifth", "best-off tenth", "tenants", "home owners"]
    out(f"  {'':<40}" + (" |" + "".join(f"{k:>16}" for k in who)) * 2)
    for case in VOTED:
        out(f"  {case[6:]:<40}" + "".join(" |" + "".join(
            f"{100 * r.vote(case, 'yes: ' + k)[..., e].mean():>8.0f}"
            f" ({100 * r.vote(case, 'purse: ' + k)[..., e].mean():+5.1f})" for k in who)
            for e in (0, 5)))

    answer(r, out)


def answer(r, out):
    """What the predictions said, and what came out."""
    def mid(x):
        return 100 * float(np.nanmedian(x))

    def better(case, group, than, what="both"):
        return mid(r.gain(case, group, what) - r.gain(than, group, what))

    def gives(case, a, b):
        return r.when(case, "land gives", a, b)
    out("\nPREDICTIONS (see PREDICTIONS_v024.md)")
    lose = {k: mid(r.gain(k, "home owners") - r.gain("work pays", "home owners"))
            for k in ("at once", "next owner")}
    out(f"  1 home owners, compared with when work pays: at once {lose['at once']:+.1f}, next "
        f"owner {lose['next owner']:+.1f} (at least half as much)")
    half = [next((y for y in range(1, YEARS + 1) if np.median(
        gives("next owner", y, y) / gives("at once", y, y)) >= 0.5), None)]
    out(f"  2 half as much as at once after {half[0]} years (at least 15)")
    out(f"  3 poorest tenth: {better('next owner', 'income 1', 'at once'):+.1f} than at once, "
        f"{better('next owner', 'income 1', 'work pays'):+.1f} than when work pays (better; not "
        "better)")
    out(f"  4 buyers unaware: home owners "
        f"{better('next owner (buyers unaware)', 'home owners', 'work pays'):+.1f}, poorest tenth "
        f"{better('next owner (buyers unaware)', 'income 1', 'work pays'):+.1f} (nothing; "
        "within 1)")
    out(f"  5 those who come later: {mid(r.later('next owner') - r.later('at once')):+.1f} than at "
        "once (worse)")
    heirs = "next owner, or after the children"
    less = gives(heirs, 41, 50) / gives("next owner", 41, 50) - 1
    out(f"  6 children spared, too: {mid(less):+.0f}% (at least 10 less)")
    made, missed = (r.path("next owner", k)[..., -1] for k in ("moves made", "moves missed"))
    out(f"  7 moves missed: {mid(missed / (made + missed)):.0f}% of all")
    cap = "at most 5% of income"
    out(f"  8 at most 5%: poorest tenth {better(cap, 'income 1', 'next owner'):+.1f} than next "
        f"owner; it brings in {mid(gives(cap, 41, 50) / gives('at once', 41, 50)):.0f}% (more; "
        "less than 50)")
    out("  9 shared out, poorest tenth: " + ", ".join(
        f"{k} {better(k + ', shared out', 'income 1', k):+.1f}" for k in ("at once", "next owner"))
        + " (better)")

    def lasts(k):
        return f"{r.lasts('vote: ' + k):.0f}"
    out(f" 10 at once {lasts('at once')}, next owner {lasts('next owner')} (5 to 20, 40 to 70)")
    for k in ("at once", "next owner"):
        ends = r.ends("vote: " + k)
        out(f" 11 {k}: voted away after 8 years or more in {100 * (ends > 8).mean():.0f} of 100 "
            "(next owner: most)")
    out(f" 12 used to it: {lasts('at once, used to it')}, {lasts('next owner, used to it')} "
        "(30 to 60, at least 80)")
    out(f" 13 shared out: {lasts('at once, shared out')}, {lasts('next owner, shared out')} "
        "(more than in 10)")
    out(f" 14 the spared do not mind {lasts('next owner, the spared do not mind')}, mind in full "
        f"{lasts('next owner, the spared mind in full')} (at least 40 between them)")
    free, owners = "first part free", "poorest fifth, owners"
    out(f" 15 first part free, poor owners: {better(free, owners, 'at once'):+.1f} than at once, "
        f"{better(free, owners, 'work pays'):+.1f} than when work pays (at least 6; worse)")
    out(f" 16 it brings in {mid(gives(free, 41, 50) / gives('at once', 41, 50)):.0f}% (50 to 75)")
    out(f" 17 it lasts in {lasts(free)} (40 to 70)")
    small = "at once, a smaller tax"
    out(f" 18 a smaller tax brings in {mid(gives(small, 41, 50) / gives('at once', 41, 50)):.0f}%; "
        f"with the first part free poor owners do {better(free, owners, small):+.1f} better (at "
        "least 2)")
    out(f" 19 the smaller tax lasts in {lasts(small)} (within 15 of 17)")
    out(f" 20 only the bill counts: {lasts('at once, only the bill counts')}, "
        f"{lasts('next owner, only the bill counts')} (at least 90)")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    r = Results(z)
    ways = {"work pays": ("#6b6b6b", "s", ":", "tax on work"),
            "at once": ("#b93c07", "D", "-", "land tax at once"),
            "next owner": ("#257de0", "o", "--", "from the next owner"),
            "first part free": ("#1a7f5a", "^", "-.", "first part free")}
    fig = plt.figure(figsize=(7.2, 7.8))
    grid = fig.add_gridspec(1, 2, top=0.93, bottom=0.62, left=0.0, right=1.0, wspace=0.62,
                            width_ratios=[1, 1.15])
    below = fig.add_gridspec(1, 1, top=0.45, bottom=0.0, left=0.34, right=1.0)

    ax = fig.add_subplot(grid[0])
    years = np.arange(1, YEARS + 1)
    for case in list(ways)[1:]:
        color, _, line, text = ways[case]
        ax.plot(years, [100 * np.median(r.when(case, "land gives", y, y)) for y in years],
                color=color, ls=line, lw=1.8, label=text)
    ax.set(xlabel="year", ylabel="% of all pay", ylim=(0, None))
    ax.set_title("a  What the tax on land brings in")
    ax.legend(frameon=False, fontsize=7.5, loc="lower right")

    ax = fig.add_subplot(grid[1])
    who = {"poorest fifth, tenants": "poorest fifth,\nwho rent",
           "poorest fifth, owners": "poorest fifth,\nown their home",
           "home owners": "all who own\ntheir home", "all": "everyone"}
    for k, (case, (color, marker, _, text)) in enumerate(ways.items()):
        at = np.arange(len(who)) + 0.17 * (k - 1.5)
        ax.scatter([100 * np.nanmedian(r.gain(case, g, "goods")) for g in who], at, marker=marker,
                   s=22, facecolor="white", edgecolor=color, lw=1.1, zorder=2)
        ax.scatter([100 * np.nanmedian(r.gain(case, g)) for g in who], at, marker=marker, s=26,
                   color=color, zorder=3, label=text)
    ax.axvline(0, color="#999", lw=0.8)
    ax.set(yticks=range(len(who)), yticklabels=who.values(),
           xlabel="% more or less than if nothing changes")
    ax.invert_yaxis()
    ax.set_title("b  Who gains and who loses?\n    Hollow: only what they buy.\n    Filled: and "
                 "what they own")

    names = {"at once": "Land tax at once",
             "at once, only the bill counts": "... if only the bill counts",
             "at once, used to it": "... if people get used to it",
             "next owner": "From the next owner",
             "next owner, the spared mind in full": "... if cheaper homes count in full",
             "next owner, only the bill counts": "... if only the bill counts",
             "next owner, used to it": "... if people get used to it",
             "first part free": "First part free",
             "first part free, used to it": "... if people get used to it",
             "first part free, next owner": "First part free, from the next owner",
             "at once, a smaller tax": "At once, but as small",
             "milder on low pay": "No land tax: milder tax on low pay"}
    ax = fig.add_subplot(below[0])
    colors = {"at": "#b93c07", "ne": "#257de0", "fi": "#1a7f5a", "mi": "#6b6b6b"}
    size = [r.lasts("vote: " + k) for k in names]
    ax.barh(range(len(names)), size, height=0.66, color=[
        colors[k[:2]] if names[k][0] != "." else "white" for k in names],
        edgecolor=[colors[k[:2]] for k in names], lw=1.1)
    for y, x in enumerate(size):
        ax.text(x + 1.2, y, f"{x:.0f}", va="center", fontsize=7.5)
    ax.set(yticks=range(len(names)), yticklabels=names.values(), xlim=(0, 108),
           xticks=[0, 25, 50, 75, 100], xlabel="of 100 societies")
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_title("c  Not voted away after 50 years, if 50 of 100 like the idea from the start",
                 x=-0.51)
    for ax in fig.axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.legend(*fig.axes[1].get_legend_handles_labels(), frameon=False, fontsize=7.5, ncols=4,
               loc="center", bbox_to_anchor=(0.5, 0.535), handletextpad=0.2)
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
    with open("v024_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v024_land.png")
