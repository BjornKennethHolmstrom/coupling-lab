"""Nature together with homes, companies, trade and votes. (v0.22)

    python3 nature_and_economy.py                 all of it (about 2 hours on 2 cores)
    python3 nature_and_economy.py --quick         a rough look
    python3 nature_and_economy.py --redraw        tables and figure from saved results

Until now nature lived in a small society without companies, trade or elections, and only what
people bought for themselves took anything from it. Here machines and what is sold abroad take
from it, too, and what is bought abroad takes from nature there. We ask three things. Do limits
and charges protect nature in a whole economy? How much of the use moves abroad? And do the
people who live with the protection vote to keep it?

The society is that of other_countries.py, where owners can leave. Nature is that of
paying_for_nature.py, in places where we take more than it can give. Protection grows for ten
years. In half of the runs there is an election every fourth year, as in making_it_last.py.
"""
import argparse
import copy
import os

import numpy as np

import check
import paying_for_nature
import slumps
import way_there
import who_pays
from coupling import nature
from coupling.voting import KINDS, REASONS, TERM
from coupling.world import World
from making_it_last import ASKED, asked
from other_countries import MOVES
from slumps import SWEDISH
from unpaid_care import in_parallel
from who_pays import BOTH, MILD

BEFORE, YEARS, GROWS, UNDO = 50, 50, 10, 4           # years: to settle, to follow, to grow, to undo
PEOPLE = 1000
DRAWS = 2                                            # different luck in the elections
WHOLE = {**MOVES, "nature_whole": True}

LIMITS = {"nature_rule": "both"}
CHARGE = {"nature_charge": 0.5}                      # using nature costs half as much again
TAX = {**CHARGE, "charge_to": "tax"}                 # ... and work is taxed less for it
LEAVES = {**CHARGE, "charge_to": "leaves", "leaves": "results"}
FOUR = {"limits": LIMITS, "charge": CHARGE, "charge, lower tax": TAX,
        "limits and charge": {**LIMITS, **CHARGE}}

# the protection, and what else is different
CASES = {
    # nobody votes
    "nature stays as it is": ({}, {"still": True}),
    "nothing": ({}, {}),
    "nothing, and none to buy": ({"buys_raw": False}, {}),
    **{k: (v, {}) for k, v in FOUR.items()},
    "Leaves": (LEAVES, {}),
    "limits and Leaves": ({**LIMITS, **LEAVES}, {}),
    "both, at the border": ({**LIMITS, **CHARGE, "border": True}, {}),
    "both, all do the same": ({**LIMITS, **CHARGE, "nature_leaks": 0.0}, {}),
    "both, 25 years late": ({**LIMITS, **CHARGE, "gentle_limits": True}, {"late": 25}),
    "a base for all": ({}, {"base": True}),
    "a base, and both": ({**LIMITS, **CHARGE}, {"base": True}),
    # people vote
    **{"vote: " + k: (v, {"votes": True}) for k, v in FOUR.items()},
    "vote: limits and Leaves": ({**LIMITS, **LEAVES}, {"votes": True}),
}
BOTH_KINDS = {**LIMITS, **CHARGE}
CASES.update({"both: " + k: (BOTH_KINDS, {"votes": True, **how}) for k, how in {
    "all see what they get": {"back": 1.0}, "nobody sees it": {"back": 0.0},
    "users do not mind": {"users": 0.0},
    "people look back 10 years": {"sees": 0.5, "looks_back": 10},
    "people remember the start": {"sees": 0.5},
    "it can come back": {"returns": True},
    "remembered, can come back": {"sees": 0.5, "returns": True},
    "45 like the idea": {"begins": 0.45}, "55 like the idea": {"begins": 0.55},
    "60 like the idea": {"begins": 0.60},
}.items()})
RIVALS = [k for k in KINDS if k != "habit"]
CASES.update({f"{kind}: {k}": (v, {"votes": True, "kind": kind})
              for kind in RIVALS for k, v in FOUR.items()})
# added after the first full run, which let only "both" come back or be liked by more people
ONE_KIND = [k for k in FOUR if k != "limits and charge"]
CASES.update({f"{k}: {name}": (FOUR[k], {"votes": True, **how}) for k in ONE_KIND for name, how in {
    "it can come back": {"returns": True}, "55 like the idea": {"begins": 0.55},
    "60 like the idea": {"begins": 0.60}}.items()})
NAMES = list(CASES)
SEEN = ["alive", "waters", "forests", "goods", "secure", "in work", "cost of goods", "taken here",
        "taken abroad", "taken in all", "bought abroad", "sold abroad", "the krona", "tax",
        "charge", "homes", "machines", "profits", "public debt", "inflation", "break the rules",
        "level"] + ["goods: " + k for k in ASKED]
VOTES = ["year", "level", "keep", "more"] + ["yes: " + k for k in ASKED] \
    + ["purse: " + k for k in ASKED] + REASONS
SAVED = "v022_scores.npz"

LEAKS = (0.05, 0.50)    # part of what is spared here that is taken elsewhere instead. Carbon: 5-25%
#                         (Branger and Quirion 2014); wood from Vietnam's neighbours: about 39%
#                         (Meyfroidt and Lambin 2009); soy: 43-50% within Brazil, but less than 3%
#                         to other countries (Villoria et al. 2022)


def fitting(most):
    """A society that fits Sweden, paired with a nature that fits fisheries, forests and trials."""
    r = np.random.default_rng(220)
    rows, seen = [], set()
    for x, place in paying_for_nature.fitting(177):      # one for each kind of nature
        if place not in seen:
            seen.add(place)
            rows.append({**{k: x[k] for k in paying_for_nature.NATURE + paying_for_nature.LEAVES},
                         "nature_leaks": r.uniform(*LEAKS)})
    sets, _ = slumps.fitting(200)
    return [{**a, **b} for a, b in zip(sets, rows)][:most]


# ---- fifty years ---------------------------------------------------------------------------------
def step(w, way, level):
    """The protection as it is this year. `level`: how much of it is in place, from 0 to 1."""
    way = dict(way)
    before = w.s.nature_charge if w.s.charge_to == "tax" else 0.0
    if "nature_charge" in way:
        way["nature_charge"] *= level
    if "nature_rule" in way:
        way["limits_part"] = level
        way["nature_rule"] = way["nature_rule"] if level > 0 else "none"
    if "use_limit" in way:                   # the way to a limit on use takes longer (v0.25)
        way["use_part"] = level
        way["use_limit"] = way["use_limit"] if level > 0 else 0.0
    if "leaves" in way and level == 0:
        way["leaves"] = "none"
    w.s = w.s.with_changes(**way)
    if way.get("charge_to") == "tax":        # what it will bring in: work can be taxed less
        brings = (w.s.nature_charge - before) * w.s.nature_work * w.price * float(w.taken.sum())
        if "use_limit" in way:               # what permits bring in is known when they are sold
            brings = w.charge_paid - getattr(w, "lowered_for", 0.0)
            w.lowered_for = w.charge_paid
        w.tax = max(0.0, w.tax - brings / way_there.pay_sum(w))


def look(w, level):
    made = max(w.output, 1e-9)
    return [w.alive.mean(), *w.alive.mean(axis=1), w.goods_each.mean(), w.secure().mean(),
            (w.employed | w.in_jg).mean(), w.goods_cost, w.taken.sum() / w.n, w.elsewhere / w.n,
            w.taken_in_all / w.n, w.imports / made, w.exports / made, w.weak, w.tax,
            w.charge_paid / (made * w.price), w.land_value / w.price, w.machines,
            w.yearly_profit / w.n, w.debt / (12 * made * w.price), w.inflation * 12,
            (w.tempted & ~w.keeps_rules).mean() if w.s.nature_rule != "none" else 0.0, level]


def goods_of(w):
    return [w.goods_each]


def live(w, way, how, luck=0, seed=0, plain=None, look=look, by_group=goods_of):
    """Fifty years. `plain`: the tax on work each year where nothing protects nature. `look` and
    `by_group`: what to write down, for all and for each person."""
    still, votes, late = how.get("still"), how.get("votes"), how.get("late", 0)
    w.s = w.s.with_changes(nature=True)
    nature.start(w)
    start = copy.deepcopy(w.alive)
    if votes:
        voters = KINDS[how.get("kind", "habit")](w, seed=1000 * seed + luck, **{
            k: how[k] for k in ("begins",) if k in how})
        for k in ("back", "users", "sees", "looks_back", "rule_habit", "loves", "only_nature",
                  "minds_less"):
            if k in how:
                setattr(voters, k, how[k])
    level, going, falls = 0.0, 1 if way else 0, 0.0
    rows, said = [], []
    for year in range(YEARS):
        if year >= late:
            level = min(1.0, level + 1 / GROWS) if going > 0 else level
        if going < 0:
            level = max(0.0, level - falls)
            level = 0.0 if level < 1e-6 else level
        if how.get("base"):
            who_pays.change(w, {**BOTH, **MILD}, year)
        if way:
            step(w, way, level)
        seen, each = 0.0, 0.0
        for _ in range(12):
            w.one_month()
            if still:
                w.alive = start.copy()
            seen = seen + np.array(look(w, level), float)
            each = each + np.array(by_group(w), float) / 12
            if votes:
                voters.tax = plain[year]     # what the tax would have been anyway
                voters.month(w)
        rows.append([*(seen / 12), *(x for k in each for x in asked(w, k))])
        if not votes:
            continue
        voters.year_ends(w)
        voters.looks(w)
        voters.lives_with_it(w, level)
        if (year + 1) % TERM:
            continue
        gone, voters.level = level == 0.0, level
        more_soon = TERM / GROWS / max(level, 1 / GROWS)
        keep, more, yes = voters.election(w, more_soon)
        said.append((year + 1, level, keep, more, *asked(w, yes), *asked(w, voters.share),
                     *voters.why))
        if voters.comes_back:                # those who govern decide
            going, falls = voters.decides(keep, more), level / UNDO
            going = 0 if going < 0 and gone else going if level < 1 or going < 0 else 0
        elif gone and not how.get("returns"):
            continue
        elif keep < 0.5:
            going, falls = -1, level / UNDO
        elif going < 0:                      # they changed their minds in time
            going = 0
        else:
            going = 1 if more >= 0.5 and level < 1 else 0
    said = said if votes else np.full((YEARS // TERM, len(VOTES)), np.nan)
    return np.array(rows), np.array(said), [w.books_error, w.goods_error, w.money_error]


def one(job):
    """All cases, for one combination of numbers."""
    numbers, seed, draws = job
    w = World(slumps.build(numbers, SWEDISH, **WHOLE), PEOPLE, seed)
    for _ in range(12 * BEFORE):
        w.one_month()
    found, plain = [], None
    for name, (way, how) in CASES.items():
        runs = [live(copy.deepcopy(w), way, how, luck, seed, plain)
                for luck in range(draws if how.get("votes") else 1)]
        if name == "nothing":
            plain = runs[0][0][:, SEEN.index("tax")]
        found.append(runs * (draws if len(runs) == 1 else 1))
    return found


def run_all(a):
    sets = fitting(4 if a.quick else a.combinations)
    draws = 1 if a.quick else DRAWS
    lived = in_parallel(one, [(x, i, draws) for i, x in enumerate(sets)], a.jobs)
    np.savez_compressed(SAVED, room=[x["nature_room"] for x in sets], **{
        kind: np.array([[[run[k] for run in runs] for runs in cases] for cases in lived])
        for k, kind in enumerate(("years", "votes", "errors"))})


# ---- tables and figure ---------------------------------------------------------------------------
WORN = 0.30                                          # less alive than this: worn down
KEPT = 0.05                                          # less in place than this: gone


class Results:
    """Saved results, looked up by name: combinations x draws of luck."""
    def __init__(self, z):
        self.z = {k: z[k] for k in z.files}
        self.count, _, self.draws = self.z["years"].shape[:3]

    def path(self, case, what):
        return self.z["years"][:, NAMES.index(case), :, :, SEEN.index(what)]

    def when(self, case, what, first, last):
        """The average of some years, counted from the year when protection begins (1)."""
        return self.path(case, what)[..., first - 1:last].mean(axis=-1)

    def more(self, case, what, first, last, than="nothing"):
        """0.05 = 5% more"""
        return self.when(case, what, first, last) / self.when(than, what, first, last) - 1

    def worn(self, case):
        return self.when(case, "alive", 41, 50) < WORN

    def lasts(self, case, year=YEARS):
        return self.path(case, "level")[..., year - 1] > KEPT

    def spared(self, case, first=1, last=YEARS):
        """Of what is spared here, the part that is spared for the whole world"""
        less = [self.when("nothing", k, first, last).mean() - self.when(case, k, first, last).mean()
                for k in ("taken in all", "taken here")]
        return less[0] / less[1] if less[1] else np.nan

    def vote(self, case, what):
        """... x elections: the first is after four years"""
        return self.z["votes"][:, NAMES.index(case), :, :, VOTES.index(what)]


ALONE = [k for k in NAMES if not CASES[k][1].get("votes")]
PROTECTS = [k for k in ALONE if CASES[k][0] and k != "nothing, and none to buy"]
VOTED = [k for k in NAMES if CASES[k][1].get("votes")]


def report(z, checks, out=print):
    r = Results(z)

    def mid(x, f=".1f", times=100):
        x = times * np.asarray(x).mean(axis=1)       # one number per combination
        a, b, c = np.nanpercentile(x, [50, 5, 95])
        return f"{a:+{f}} ({b:+{f}} to {c:+{f}})" if times < 0 or b < 0 else \
            f"{a:{f}} ({b:{f}} to {c:{f}})"

    def table(rows, columns, head=36):
        out(" " * head + "".join(f"{k:>25}" for k in columns))
        for row in rows:
            out(f"  {row:{head - 2}}" + "".join(f"{f(row):>25}" for f in columns.values()))

    out("Coupling model v0.22: nature together with homes, companies, trade and votes\n"
        f"{r.count} combinations of numbers, all from places where we take more than nature can "
        f"give;\n{r.draws} draws of luck in the elections; {PEOPLE} people; {BEFORE} years as "
        f"today, then {YEARS} years. Simulated.\nMedians, with the middle 90% in brackets.\n\n"
        "CHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    still = ALONE[0]
    out("\nNOBODY VOTES: how alive nature is in years 41-50 (100 = untouched), and what people get")
    table(ALONE, {
        "alive": lambda k: mid(r.when(k, "alive", 41, 50)),
        "worn down, of 100": lambda k: f"{100 * r.worn(k).mean():.0f}",
        "goods 1-10, %": lambda k: mid(r.more(k, "goods", 1, 10, still)),
        "goods 41-50, %": lambda k: mid(r.more(k, "goods", 41, 50, still)),
        "secure 41-50": lambda k: mid(r.when(k, "secure", 41, 50)),
        "in work 41-50": lambda k: mid(r.when(k, "in work", 41, 50), ".0f")})
    out("  goods: compared with where nature stays as it is")
    out("\n... HERE AND ABROAD, years 41-50 compared with where nothing protects nature, %")
    table(PROTECTS, {
        "taken here": lambda k: mid(r.more(k, "taken here", 41, 50), ".0f"),
        "taken abroad": lambda k: mid(r.more(k, "taken abroad", 41, 50), ".0f"),
        "the whole world": lambda k: mid(r.more(k, "taken in all", 41, 50), ".0f"),
        "goods 1-10": lambda k: mid(r.more(k, "goods", 1, 10)),
        "goods 41-50": lambda k: mid(r.more(k, "goods", 41, 50)),
        "spared here, also in all": lambda k: f"{100 * r.spared(k):.0f} "
                                              f"({100 * r.spared(k, 1, 25):.0f})"})
    out("  the last column: of 100 spared here over fifty years, so many are spared in the world\n"
        "  (in brackets: the first 25 years)")

    out("\nWHERE NATURE IS WORN DOWN IF NOTHING PROTECTS IT, years 41-50")
    bad = r.worn("nothing").mean(axis=1) > 0.5
    out(f"  {bad.sum()} of {r.count} combinations; years 41-50 with nothing, compared with where "
        "nature stays as it is:")
    for k in ("nothing", "nothing, and none to buy", "limits and charge"):
        x = [100 * np.median(f(k)[bad]) for f in (
            lambda k: r.more(k, "goods", 41, 50, still),
            lambda k: r.when(k, "secure", 41, 50), lambda k: r.when(k, "in work", 41, 50),
            lambda k: r.more(k, "taken abroad", 41, 50, still),
            lambda k: r.when(k, "the krona", 41, 50))]
        out(f"  {k:28} goods {x[0]:+.1f}%   secure {x[1]:.1f}   in work {x[2]:.0f}   taken abroad "
            f"{x[3]:+.0f}%   price of other money {x[4]:.0f}")

    out("\nTHE WHOLE ECONOMY, years 41-50, compared with where nature stays as it is, %")
    table([k for k in ALONE if k != still], {
        k: (lambda k: lambda case: mid(r.more(case, k, 41, 50, still)))(k)
        for k in ("homes", "machines", "profits", "cost of goods", "sold abroad",
                  "bought abroad")})
    out("\nWHO PAYS? Goods in years 1-10, compared with where nothing protects nature, %")
    table(PROTECTS, {k: (lambda k: lambda case: mid(r.more(case, "goods: " + k, 1, 10)))(k)
                     for k in ASKED})

    out("\nWITH ELECTIONS. Of 100 societies: is the protection there, and is nature worn down?")
    table(VOTED, {
        "there after 8 years": lambda k: f"{100 * r.lasts(k, 8).mean():.0f}",
        "after 25": lambda k: f"{100 * r.lasts(k, 25).mean():.0f}",
        "after 50": lambda k: f"{100 * r.lasts(k).mean():.0f}",
        "how much of it, 50": lambda k: f"{100 * r.path(k, 'level')[..., -1].mean():.0f}",
        "worn down, 41-50": lambda k: f"{100 * r.worn(k).mean():.0f}",
        "keep / more, 1st vote": lambda k: f"{100 * r.vote(k, 'keep')[..., 0].mean():.1f} / "
                                           f"{100 * r.vote(k, 'more')[..., 0].mean():.1f}",
        "nature alive, 41-50": lambda k: f"{100 * np.median(r.when(k, 'alive', 41, 50)):.0f}"})
    out("  the nine last ones were added after the first full run")
    out("\nWHY DO THEY VOTE AS THEY DO? Votes of 100 gained or lost, first election | after 24 "
        "years")
    out(" " * 36 + "".join(f"{k:>12}" for k in REASONS) + "  |" + "".join(
        f"{k:>12}" for k in REASONS))
    for k in VOTED:
        out(f"  {k:34}" + "  |".join("".join(
            f"{100 * r.vote(k, why)[..., at].mean() / 2.5:12.1f}" for why in REASONS)
            for at in (0, 5)))
    out("\nWHAT THEIR PURSE TELLS THEM, % of income: first election")
    table(VOTED[:5], {k: (lambda k: lambda case:
                          f"{100 * r.vote(case, 'purse: ' + k)[..., 0].mean():+.2f}")(k)
                      for k in ASKED})
    answer(r, out)


def answer(r, out):
    """The predictions in PREDICTIONS_v022.md, one by one."""
    out("\nPREDICTIONS (see PREDICTIONS_v022.md)")
    still, both = ALONE[0], "limits and charge"

    def worn(k):
        return 100 * r.worn(k).mean()

    def med(x):
        return 100 * float(np.median(np.asarray(x).mean(axis=1)))
    bad = r.worn("nothing").mean(axis=1) > 0.5
    felt = [100 * float(np.median(r.more(k, "goods", 41, 50, still)[bad]))
            for k in ("nothing", "nothing, and none to buy")]
    lasts = {k: 100 * r.lasts(k).mean() for k in VOTED}
    four = {k: lasts["vote: " + k] for k in FOUR}
    out(f"  1 worn down without protection: {worn('nothing'):.0f} (at least 45)")
    out(f"  2 limits and a charge: {worn(both):.0f} (at most 5)")
    out(f"  3 charge {worn('charge'):.0f}, limits {worn('limits'):.0f} (the charge does worse)")
    out(f"  4 goods where nature is worn down: {felt[0]:+.1f}% (less than a tenth fewer)")
    out(f"  5 ... if there is none to buy: {felt[1]:+.1f}% (at least a fifth fewer)")
    out(f"  6 cost in the first ten years: {med(r.more(both, 'goods', 1, 10)):+.1f}% (less than 5)")
    out(f"  7 goods in years 41-50: {med(r.more(both, 'goods', 41, 50)):+.1f}% (within 3)")
    out(f"  8 spared in all: {100 * r.spared(both):.0f} of 100 (at least 67); taken abroad in "
        f"years 41-50 {med(r.more(both, 'taken abroad', 41, 50)):+.0f}% (less)")
    out(f"  9 a base takes {med(r.more('a base for all', 'taken here', 1, 10)):+.1f}% from nature "
        f"in years 1-10; worn down {worn('a base for all'):.0f}")
    out(" 10 there after 50 years: " + ", ".join(f"{k} {v:.0f}" for k, v in four.items())
        + " (all below 50)")
    out(f" 11 charge {four['charge']:.0f}, limits {four['limits']:.0f} (the charge lasts longer)")
    out(f" 12 all see what they get {lasts['both: all see what they get']:.0f}, half of it "
        f"{lasts['vote: ' + both]:.0f}, nobody {lasts['both: nobody sees it']:.0f} (at least ten "
        "points)")
    out(f" 13 remember the start {lasts['both: people remember the start']:.0f}, look back ten "
        f"years {lasts['both: people look back 10 years']:.0f}")
    liked = [lasts["both: 45 like the idea"], lasts["vote: " + both],
             lasts["both: 55 like the idea"], lasts["both: 60 like the idea"]]
    out(" 14 45, 50, 55, 60 like the idea: " + ", ".join(f"{x:.0f}" for x in liked)
        + f"; kinds of protection differ by {max(four.values()) - min(four.values()):.0f}")
    out(" 15 lasts best: " + "; ".join(
        f"{kind}: " + max(FOUR, key=lambda k: lasts[f"{kind}: {k}" if kind != "habit"
                                                    else "vote: " + k]) for kind in KINDS))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, amber, grey = "#257de0", "#b93c07", "#e0a32e", "#6b6b6b"
    r, years = Results(z), np.arange(1, YEARS + 1)
    fig = plt.figure(figsize=(7.2, 9.0))
    grid = fig.add_gridspec(2, 2, height_ratios=[1, 1.85], hspace=0.36, wspace=0.32)

    ax = fig.add_subplot(grid[0, 0])
    for case, color, line, text in (
            ("limits and charge", blue, "-", "limits and a charge"),
            ("charge", amber, "--", "only a charge"),
            ("vote: limits and charge", grey, ":", "both, if people vote"),
            ("nothing", red, "-.", "no protection")):
        worn = (r.path(case, "alive") < WORN).mean(axis=(0, 1))
        ax.plot(years, 100 * worn, color=color, ls=line, lw=1.7, label=text)
    ax.set(xlabel="year", ylabel="of 100 societies", xticks=[1, 10, 20, 30, 40, 50],
           ylim=(-2, None))
    ax.set_title("a  Nature is worn down", pad=50)
    ax.legend(frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(-0.02, 0.99),
              borderpad=0)

    ax = fig.add_subplot(grid[0, 1])
    for case, color, line, text in (
            ("nothing", red, "-.", "no protection"),
            ("limits and charge", blue, "-", "limits and a charge")):
        change = 100 * (r.path(case, "taken abroad") / r.path(case, "taken abroad")[..., :1] - 1)
        ax.plot(years, np.median(change[:, 0], axis=0), color=color, ls=line, lw=1.7, label=text)
    ax.axhline(0, color="#999", lw=0.8)
    ax.set(xlabel="year", ylabel="% compared with the first year", xticks=[1, 10, 20, 30, 40, 50])
    ax.set_title("b  What we take from nature abroad", pad=50)
    ax.legend(frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(-0.02, 0.99),
              borderpad=0)

    names = {}
    for case, text in (("limits", "Limits"), ("charge", "A charge, shared out"),
                       ("charge, lower tax", "A charge, and lower tax on work"),
                       ("limits and charge", "Limits and a charge (B)")):
        kind = "both" if case == "limits and charge" else case
        names["vote: " + case] = text
        names[kind + ": 55 like the idea"] = "... if 55 of 100 like the idea, not 50"
        names[kind + ": 60 like the idea"] = "... if 60 do"
    names |= {"both: all see what they get": "B, all see what they get back",
              "both: nobody sees it": "B, nobody sees it",
              "both: users do not mind": "B, users of nature do not mind",
              "both: it can come back": "B, it can come back",
              "both: remembered, can come back": "B, and people remember how nature was"}
    ax = fig.add_subplot(grid[1, :])
    for y, case in enumerate(names):
        there, worn = 100 * r.lasts(case).mean(), 100 * r.worn(case).mean()
        ax.scatter(there, y, color=blue, s=30, zorder=3,
                   label="protection still there after 50 years")
        ax.scatter(worn, y, color="white", edgecolor=red, marker="D", s=40, lw=1.4, zorder=2,
                   label="nature worn down in years 41-50")
    ax.legend(*(x[:2] for x in ax.get_legend_handles_labels()), frameon=False, fontsize=7.5,
              ncols=2, loc="lower left", bbox_to_anchor=(-0.01, 0.995), handletextpad=0.2)
    ax.set(yticks=range(len(names)), yticklabels=names.values(), xlim=(-3, 103),
           xticks=[0, 25, 50, 75, 100], xlabel="of 100 societies")
    ax.grid(axis="x", color="#e6e6e6", lw=0.7)
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_title("c  If people vote every fourth year", pad=22, x=-0.42)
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
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v022_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v022_nature.png")
