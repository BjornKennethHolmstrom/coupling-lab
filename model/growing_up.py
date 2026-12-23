"""Does insecurity pass from parents to children, and what breaks it? (v0.12)

    python3 growing_up.py                 all of it (about 45 min on 2 cores)
    python3 growing_up.py --quick         a rough look
    python3 growing_up.py --keep-numbers  no new search for numbers that fit
    python3 growing_up.py --redraw        tables and figure from saved results

Until now, whoever took over a place in working life was a stranger. Here it is someone who grew
up in the model. Some of what children become follows their parents whatever happens. The rest
depends on how much of their childhood was hard. We keep the numbers that give what has been found
in Sweden, where neither lottery prizes nor a parent's lost job seem to do much to the children.
In the United States a century ago a little money to the poorest did a lot. We repeat that too, and
show every result for weak and for strong marks of childhood.
"""
import argparse
import copy
import csv
import os

import numpy as np

import check
import sick_pay
from calibrate import GROWING, REPAIRED, TRIALS, fits, look_at, repeat_trials
from care_currency import BASIC
from coupling import childhood, shocks
from coupling.measure import public_money
from coupling.people import EXPLORING
from coupling.rules import rules_for
from coupling.world import World
from sick_pay import NONE
from unpaid_care import EVIDENCE as CARE_EVIDENCE, SWEDISH, in_parallel, look_at_care, run_for
from who_decides import JOBS, PLANS, middle

PEOPLE = 2000
BENEFIT = 0.106                     # 1,250 kr a month and 150 for the second child; need 12,500
GROW = {"generations": True, "child_benefit": BENEFIT}
UNPROTECTED = {**NONE, "exempt_unwell": False, "care_for_all": False, "insurance": (),
               "insurance_after": 0.0, "child_benefit": 0.0}
NO_MARKS = {"childhood_pay": 0.0, "childhood_health": 0.0}

# what the numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "income follows parents": (0.20, 0.16, 0.25,
        "Sweden, born 1968-1976: ten steps higher among 100 for the parents, two steps higher for "
        "the children (Heidrich 2017)"),
    "a parent's lost job": (0.0, -0.03, 0.01,
        "Sweden: no clear effect on health, school or work when workplaces closed (Mork et al. "
        "2019). Limits are ours; they did not measure the children's incomes"),
    "a lottery prize": (0.0, -0.01, 0.03,
        "Sweden: effects on children's health and schooling close to zero (Cesarini et al. 2016). "
        "Limits are ours; they did not measure adult incomes"),
    "money to the poorest": (0.07, -1, 1,
        "United States 1911-1935: 12-25% more income for three years to poor mothers. Sons earned "
        "14% more (Aizer et al. 2016); a larger sample gives about 7% (Eli et al., abstract). Not "
        "used to choose: nothing in our ranges comes near it"),
}
RANGES = {"child_cost": (0.25, 0.45), "follows_parents": (0.25, 0.75), "childhood_pay": (0.0, 0.9),
          "childhood_health": (0.0, 0.4), "first_hurts_most": (1.0, 1.0),
          "hard_when_short": (0.2, 0.8), "hard_no_home": (0.2, 1.0),
          "hard_parents_ill": (0.0, 0.6), "hard_poor_home": (0.0, 0.3),
          "early_years": (1.0, 2.5), "preschool_helps": (0.0, 0.4)}
FITTING = "childhood_numbers.csv"
KEPT = sick_pay.KEPT + GROWING


def build(numbers, **more):
    return sick_pay.build(numbers, **{**GROW, **more})


# ---- does it agree with the studies? -----------------------------------------------------------
def slope(lives, pay=False):
    """Ranks of children's incomes at 32-34 against ranks of their parents' at 34-50. Or the same
    for full-time pay, whatever hours they work."""
    parents, own = (lives[:, 7], lives[:, 8]) if pay else (lives[:, 2], lives[:, 3])
    known = np.isfinite(parents)

    def rank(x):
        return np.argsort(np.argsort(x)) / len(x)
    return float(np.polyfit(rank(parents[known]), rank(own[known]), 1)[0])


def pay_they_can_get(w, months, places):
    """Full-time pay at 20, for the children who grow up in these places. The same children, with
    the same luck, take over the same jobs in the twin world. Effects on health come on top."""
    pay = np.full(w.n, np.nan)
    destitute = w.trial_pay > 0
    for month in range(months):
        if month < 36 and destitute.any():   # three years without work, savings or other help
            w.employed[destitute], w.savings[destitute], w.barred_months[destitute] = False, 0, 0
            w.path[destitute], w.path_months[destitute] = EXPLORING, 2
        if month == 36:
            w.trial_pay = np.zeros(w.n)
        w.one_month()
        new = (w.life == 0) & np.isin(w.parents_place, places)
        pay[new] = w.wage[new]
    return pay


def difference(w, change, places, months=240):
    plain = pay_they_can_get(copy.deepcopy(w), months, places)
    other = copy.deepcopy(w)
    change(other)
    other = pay_they_can_get(other, months, places)
    both = np.isfinite(plain) & np.isfinite(other)
    return other[both].sum() / plain[both].sum() - 1 if both.sum() > 9 else np.nan


def with_children(w, young, old):
    age = childhood.ages(w)
    return ((age >= 12 * young) & (age < 12 * old)).any(axis=1)


def lose_job(w, places, lot):
    """One of the parents in each family loses a job."""
    shocks.hit(w, "job loss", np.isin(w.pair, places) & w.employed
               & (w.first == (lot[w.pair] < 0.25)))


def studies(numbers, seed, more=False):
    """Repeat the studies: the same families with and without the change, in twin worlds."""
    lot = np.random.default_rng(280_000 + seed).random(PEOPLE // 2)

    def win(w):                              # a million kronor: 80 months of basic need
        w.savings[np.isin(w.pair, chosen) & w.first] += 80 * w.price

    def live_on(share):                      # ... of what the family needs, for three years
        def change(w):
            w.trial_pay = share * np.isin(w.pair, poor)
        return change
    w = run_for(World(build(numbers), PEOPLE, seed), 480)
    chosen = np.nonzero(with_children(w, 2, 18) & (lot < 0.5))[0]
    found = {"a parent's lost job": difference(w, lambda x: lose_job(x, chosen, lot), chosen),
             "a lottery prize": difference(w, win, chosen)}
    run_for(w, 480)
    lives = np.array(w.lives)
    found["income follows parents"] = slope(lives[lives[:, 0] > 360])

    w = run_for(World(build(numbers, **UNPROTECTED), PEOPLE, seed), 480)
    poor = np.nonzero(with_children(w, 0, 14) & (lot < 0.3))[0]
    live_on(0.6)(w)                          # they have little, and some get a fifth more
    found["money to the poorest"] = difference(w, live_on(0.72), poor)
    w.trial_pay = np.zeros(w.n)
    if more:                                 # not used to choose numbers
        chosen = np.nonzero(with_children(w, 2, 18) & (lot < 0.5))[0]
        found["a parent's lost job, no safety net"] = difference(
            w, lambda x: lose_job(x, chosen, lot), chosen)
    return found


FAMILY = {**SWEDISH, "sick_leave": True, **GROW}


def try_numbers(job):
    """Does it still look like Sweden when children grow up? If so, what do the studies give?"""
    numbers, seed = job
    seen = look_at({**numbers, **REPAIRED}, seed, settle=480, **FAMILY)
    if not all(fits(seen).values()):
        return None
    if not all(fits(look_at_care(numbers, seed, sick_leave=True, **GROW), CARE_EVIDENCE).values()):
        return None
    trials = repeat_trials({**numbers, **REPAIRED}, seed, **FAMILY)
    if not all(fits(trials, TRIALS).values()):
        return None
    return studies(numbers, seed, more=True)


def search(jobs, draws):
    r = np.random.default_rng(120)
    base = sick_pay.fitting(10 ** 6)
    work = [({**numbers, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for _ in range(draws) for i, numbers in enumerate(base)]
    found = in_parallel(try_numbers, work, jobs, 2)
    like_sweden = [(x, f) for (x, _), f in zip(work, found) if f]
    good = [(x, f) for x, f in like_sweden if all(fits(f, EVIDENCE).values())]
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(KEPT + STUDIES)
        for numbers, seen in good:
            out.writerow([f"{numbers[k]:.5g}" for k in KEPT] + [f"{seen[k]:.5f}" for k in STUDIES])
    print(f"{len(work)} tried, {len(like_sweden)} still look like Sweden, {len(good)} also give "
          "what the Swedish studies of children found")


STUDIES = list(EVIDENCE) + ["a parent's lost job, no safety net"]


# ---- the societies, over 150 years --------------------------------------------------------------
ALL = {"child_benefit": "all"}                       # covers everything that a child needs
SOCIETIES = {
    "Swedish-like": {},
    "no child benefit": {"child_benefit": 0.0},
    "double child benefit": {"child_benefit": 2 * BENEFIT},
    "all children's needs covered": ALL,
    "families carry the care": {"preschool": False, "leave_pay": 0.0, "elder_care": 0.10},
    "stricter demands": {"exempt_unwell": False, "sanction_months": 3},
    "good homes for all": {"home_first": True, "homes_for_all": True, "mend_homes": 0.02},
    "own word is enough": PLANS,
    "job guarantee": JOBS,
    "full basic income": {**BASIC, "guarantee": 0.95},
    "inheritance shared at 20": {"inheritance": "all"},
    "hardly any safety net": UNPROTECTED,
    "... but children covered": {**UNPROTECTED, **ALL},
    "... but others help": {**UNPROTECTED, "relief": 0.5, "relief_reach": 0.7},
}
WITHOUT_MARKS = ["Swedish-like", "full basic income", "hardly any safety net",
                 "... but children covered"]
RUNS = [(name, True) for name in SOCIETIES] + [(name, False) for name in WITHOUT_MARKS]
SEEN = ["secure", "unwell", "in work", "output", "public money", "hard for children",
        "short of money", "children's families short", "young secure", "childhood"]
SAID = ["income follows", "pay follows", "hard childhood again", "insecure after a hard one",
        "insecure after others", "income after a hard one"]
YEARS, LATE = 150, 50                                # we look at the last fifty years


def society(name, numbers, marks=True):
    changes = dict(SOCIETIES[name])
    if changes.get("child_benefit") == "all":
        changes["child_benefit"] = numbers["child_cost"]
    return build(numbers, **changes, **({} if marks else NO_MARKS))


def now(w):
    secure, kids = w.secure(), w.kids[::2] > 0
    short = w.shortfall > w.line[:, 0]
    return [secure.mean(), w.unwell.mean(), (w.employed | w.in_jg).mean(), w.output / w.n,
            public_money(w) / w.n, w.hard_now[kids].mean(), short.mean(), short[w.kids > 0].mean(),
            secure[w.life < 180].mean(), np.nan_to_num(np.nanmean(w.childhood))
            if np.isfinite(w.childhood).any() else 0.0]


def one(job):
    """One society, one combination of numbers, 150 years. One row per year, and what the lives of
    parents and children say."""
    (name, marks), numbers, seed = job
    w = World(society(name, numbers, marks), PEOPLE, seed)
    rows = []
    for _ in range(YEARS):
        rows.append(np.mean([(w.one_month(), now(w))[1] for _ in range(12)], axis=0))
    return np.array(rows), what_lives_say(np.array(w.lives)), [w.books_error, w.goods_error]


def what_lives_say(lives):
    """Children compared with each other: the fifth with the hardest childhood, and the others."""
    lives = lives[(lives[:, 0] > 12 * (YEARS - 90)) & np.isfinite(lives[:, 5])]
    childhood_, before, insecure, income = lives[:, 4], lives[:, 5], lives[:, 6], lives[:, 3]
    hard = childhood_ >= np.quantile(childhood_, 0.8)
    hard_before = before >= np.quantile(before, 0.8)
    again = hard[hard_before].mean() / hard[~hard_before].mean()
    return [slope(lives), slope(lives, True), again,
            insecure[hard].mean(), insecure[~hard].mean(),
            income[hard].mean() / income[~hard].mean() - 1]


# ---- one bad generation, and one good ------------------------------------------------------------
TURNS = {"a bad time": ("Swedish-like", "hardly any safety net"),
         "a good time": ("hardly any safety net", "Swedish-like")}
BEFORE, DURING, AFTER = 80, 20, 100


def turn(job):
    """Twenty years under other rules, then the old ones again. A twin never changes."""
    (name, marks), numbers, seed = job
    usual, other = (society(x, numbers, marks) for x in TURNS[name])
    twin = run_for(World(usual, PEOPLE, seed), 12 * BEFORE)
    w = copy.deepcopy(twin)
    w.s, w.rules = other, rules_for(other)
    rows = []
    for year in range(DURING + AFTER):
        if year == DURING:
            w.s, w.rules = usual, rules_for(usual)
        rows.append(np.mean([(w.one_month(), twin.one_month(), np.subtract(now(w), now(twin)))[2]
                             for _ in range(12)], axis=0))
    return np.array(rows)


SAVED = "v012_scores.npz"


def fitting(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    r = np.random.default_rng(121)
    rows = [rows[i] for i in np.sort(r.permutation(len(rows))[:most])]
    return ([{k: float(x[k]) for k in KEPT} for x in rows],
            np.array([[float(x[k]) for k in STUDIES] for x in rows]))


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs, 2)
    sets, found = fitting(6 if a.quick else a.combinations)
    lived = in_parallel(one, [(run, x, i) for i, x in enumerate(sets) for run in RUNS], a.jobs)
    years, lives, errors = (np.array(x).reshape(len(sets), len(RUNS), *np.shape(x[0]))
                            for x in zip(*lived))
    kinds = [(name, marks) for name in TURNS for marks in (True, False)]
    turns = np.array(in_parallel(turn, [(kind, x, i) for i, x in enumerate(sets)
                                        for kind in kinds], a.jobs))
    np.savez_compressed(SAVED, years=years, lives=lives, errors=errors, studies=found,
                        turns=turns.reshape(len(sets), len(kinds), *turns.shape[1:]),
                        unknown=np.array([[x[k] for k in GROWING] for x in sets]))


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z = z
        self.strength = z["studies"][:, STUDIES.index("money to the poorest")]
        ranks = np.argsort(np.argsort(self.strength)) / len(self.strength)
        self.weak, self.strong = ranks < 1 / 3, ranks >= 2 / 3
        self.all = np.ones(len(ranks), bool)

    def of(self, name, what, marks=True, first=YEARS - LATE, last=YEARS):
        x = self.z["years"][:, RUNS.index((name, marks)), first:last, SEEN.index(what)]
        return x.mean(axis=1)

    def curve(self, name, what, marks=True):
        x = self.z["years"][:, RUNS.index((name, marks)), :, SEEN.index(what)]
        return np.median(x, axis=0)

    def life(self, name, what, marks=True):
        return self.z["lives"][:, RUNS.index((name, marks)), SAID.index(what)]

    def marks(self, name, what, first=YEARS - LATE, last=YEARS):
        """What the marks of childhood do: with them, minus without them."""
        return self.of(name, what, True, first, last) - self.of(name, what, False, first, last)

    def turned(self, which, what, marks=True):
        """The change after a bad or a good time, year by year, per combination."""
        kinds = [(name, m) for name in TURNS for m in (True, False)]
        return self.z["turns"][:, kinds.index((which, marks)), :, SEEN.index(what)]


def around(x, year):
    return x[:, year - 2:year + 3].mean(axis=1)


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.12: children and generations\n"
        f"{len(r.all)} combinations of numbers that still look like Sweden when children grow up; "
        f"{PEOPLE} people, {YEARS} years.\nSimulated. Medians, with the middle 90% in brackets. "
        f"Levels are averages of the last {LATE} years.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    out("\nTHE STUDIES, REPEATED IN THE MODEL")
    for k, name in enumerate(STUDIES):
        real = EVIDENCE.get(name, (-0.09,))[0]
        x = z["studies"][:, k]
        out(f"  {name:<38}{middle(x, 1, '{:+.3f}'):>28}   found: {real:+.2f}")
    out("  income: steps up among 100 for each step of the parents. The others: change in the pay "
        "that the\n  children can get as adults. 'No safety net' is compared with Canada in 1982 "
        "(Oreopoulos et al. 2008),\n  which was not that bare. Effects through health come on top.")

    out("\nTHE SOCIETIES")
    shown = [("secure", 100, ".1f"), ("young secure", 100, ".1f"), ("unwell", 100, ".1f"),
             ("hard for children", 100, ".1f"), ("children's families short", 100, ".1f"),
             ("in work", 100, ".0f"), ("output", 1, ".2f"), ("public money", 1, ".2f")]
    heads = ["secure", "at 20-35", "unwell", "hard", "short", "in work", "output", "money"]
    out(f"  {'':<30}" + "".join(f"{h:>10}" for h in heads))
    for name in SOCIETIES:
        out(f"  {name:<30}" + "".join(
            f"{format(np.median(r.of(name, h)) * scale, form):>10}" for h, scale, form in shown))
    out("  hard = how hard childhood is, 0 to 100; short = parents who cannot cover the family's "
        "needs, %;\n  output, money (support and public care): months of basic need per person "
        "and month")
    out("  Change from the Swedish-like society: secure (points); hard childhood (%); output (%)")
    for name in list(SOCIETIES)[1:]:
        base = "hardly any safety net" if name.startswith("...") else "Swedish-like"
        secure = r.of(name, "secure") - r.of(base, "secure")
        hard = r.of(name, "hard for children") / r.of(base, "hard for children") - 1
        made = r.of(name, "output") / r.of(base, "output") - 1
        out(f"  {name:<30}{middle(secure, 100):>22}{middle(hard, 100, '{:+.0f}'):>22}"
            f"{middle(made, 100):>22}" + ("   (than without)" if name.startswith("...") else ""))

    out("\nWHAT THE MARKS OF CHILDHOOD DO: with them minus without them")
    out(f"  {'':<30}{'secure, years 20-40':>24}{'secure, last 50':>24}{'unwell, last 50':>24}"
        f"{'output, %':>22}")
    for name in WITHOUT_MARKS:
        made = r.of(name, "output") / r.of(name, "output", False) - 1
        out(f"  {name:<30}{middle(r.marks(name, 'secure', 20, 40), 100):>24}"
            f"{middle(r.marks(name, 'secure'), 100):>24}{middle(r.marks(name, 'unwell'), 100):>24}"
            f"{middle(made, 100):>22}")
    out("  the third of the combinations where money to the poorest did least (weak) and most "
        "(strong)")
    for name in WITHOUT_MARKS:
        out(f"  {name:<30}" + "; ".join(
            f"{text}: {np.median(r.marks(name, 'secure')[who]) * 100:+.1f} secure, "
            f"{np.median((r.of(name, 'output') / r.of(name, 'output', False) - 1)[who]):+.1%} "
            "output" for text, who in (("weak", r.weak), ("strong", r.strong))))

    out("\nFROM PARENTS TO CHILDREN")
    out(f"  {'':<34}{'income':>9}{'pay':>9}{'again':>9}{'insecure':>10}{'others':>9}"
        f"{'income':>9}")
    for name, marks in RUNS:
        row = [np.median(r.life(name, h, marks)) for h in SAID]
        out(f"  {name + ('' if marks else ', no marks'):<34}{row[0]:>9.2f}{row[1]:>9.2f}"
            f"{row[2]:>9.1f}{row[3]:>10.1%}{row[4]:>9.1%}{row[5]:>+9.0%}")
    out("  steps up among 100 for each step of the parents (income; full-time pay); how many times "
        "more likely\n  a hard childhood is if the parents had one (hardest fifth); months "
        "without secure basics at 20-34\n  after a hard childhood, and for the others; income "
        "at 32-34, compared with the others")

    out("\nHOW OFTEN IT ALL FALLS APART: combinations where fewer than half are secure in the end")
    for name, marks in RUNS:
        fell = (r.of(name, "secure", marks) < 0.5).sum()
        if fell:
            out(f"  {name + ('' if marks else ', no marks'):<34}{fell} of {len(r.all)}")
    out("\nDOES IT PAY? Compared with the Swedish-like society, per person and month")
    for name in ("no child benefit", "double child benefit", "all children's needs covered",
                 "... but children covered"):
        base = "hardly any safety net" if name.startswith("...") else "Swedish-like"
        money = r.of(name, "public money") - r.of(base, "public money")
        made = r.of(name, "output") - r.of(base, "output")
        out(f"  {name:<30}public money {middle(money, 1, '{:+.3f}'):>26}   produced "
            f"{middle(made, 1, '{:+.3f}'):>26}")

    out("\nTWENTY YEARS UNDER OTHER RULES, THEN BACK. Difference from a twin that never changed, "
        "points secure")
    out(f"  {'':<34}" + "".join(f"{h:>12}" for h in (
        "last year", "+10 years", "+30", "+60", "+90")) + f"{'left +60':>12}")
    for which in TURNS:
        for marks in (True, False):
            x = r.turned(which, "secure", marks)
            row = [around(x, DURING - 3)] + [around(x, DURING + k) for k in (10, 30, 60, 90)]
            left = np.median(around(x, DURING + 60)) / np.median(around(x, DURING - 3))
            out(f"  {which + ('' if marks else ', no marks'):<34}" + "".join(
                f"{np.median(v) * 100:>+12.2f}" for v in row) + f"{left:>12.0%}")
    for which in TURNS:
        x = r.turned(which, "output")
        out(f"  {which + ', output':<34}" + "".join(
            f"{np.median(around(x, k)):>+12.3f}" for k in (DURING - 3, DURING + 10, DURING + 30,
                                                          DURING + 60, DURING + 90)))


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
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.2))

    def smooth(x):
        return np.convolve(np.pad(x, 2, mode="edge"), np.ones(5) / 5, "valid")
    ax, years = axes[0, 0], np.arange(1, YEARS + 1)
    for name, color, label in (("Swedish-like", blue, "Swedish-style rules"),
                               ("hardly any safety net", red, "Hardly any safety net")):
        ax.plot(years, 100 * smooth(r.curve(name, "secure")), color=color, lw=1.8)
        ax.plot(years, 100 * smooth(r.curve(name, "secure", False)), color=color, lw=1.1, ls="--")
        ax.text(YEARS, 100 * r.curve(name, "secure", False)[-60:].max() + 0.5, label,
                color=color, ha="right", va="bottom")
    ax.set(xlabel="years", ylabel="% of all people", xlim=(1, YEARS))
    ax.text(0.03, 0.03, "dashed: if childhood\nleft no mark", transform=ax.transAxes, color=grey)
    ax.set_title("a  Secure basics")

    shown = {"full basic income": "Full basic income", "all children's needs covered":
             "Children's needs covered", "double child benefit": "Double child benefit",
             "job guarantee": "Job guarantee", "Swedish-like": "Swedish-style rules",
             "no child benefit": "No child benefit",
             "families carry the care": "Families carry the care",
             "... but children covered": "Hardly any safety net,\nbut children covered",
             "... but others help": "... but others help",
             "hardly any safety net": "Hardly any safety net"}

    def bars(ax, values, title, label, form, edge=0.0):
        colors = [red if k in ("families carry the care", "... but children covered",
                               "... but others help", "hardly any safety net") else blue
                  for k in shown]
        y = np.arange(len(shown))
        ax.barh(y, values, 0.64, color=colors)
        for k, value in enumerate(values):
            ax.text(max(value, edge) + 0.015 * max(values), k, form.format(value), va="center")
        ax.set(yticks=y, yticklabels=shown.values(), ylim=(len(shown) - 0.5, -0.5),
               xlim=(0, 1.16 * max(values)), xlabel=label)
        ax.set_title(title)
    bars(axes[0, 1], [100 * np.median(r.of(k, "hard for children")) for k in shown],
         "b  How hard childhood is", "0 = nothing lacking, 100 = as hard as it gets", "{:.1f}")
    bars(axes[1, 0], [np.median(r.life(k, "hard childhood again")) for k in shown],
         "c  A hard childhood, once again",
         "times more likely if the parents had one", "{:.1f}", edge=1.0)
    axes[1, 0].axvline(1, color="#333333", lw=1, ls=":")

    ax, years = axes[1, 1], np.arange(1, DURING + AFTER + 1)
    ax.axvspan(0, DURING, color="#eeeeee", lw=0)
    ax.axhline(0, color="#333333", lw=0.8)
    for which, color, label in (("a bad time", red, "A bad time in a\nprotected society"),
                                ("a good time", blue, "A good time in an\nunprotected one")):
        x = 100 * np.median(r.turned(which, "secure"), axis=0)
        ax.plot(years, x, color=color, lw=1.8)
        ax.text(DURING + 20, np.sign(x[10]) * 0.55 * abs(x).max(), label, color=color, va="center")
    ax.set(xlabel="years (grey: twenty years of other rules)",
           ylabel="points, compared with no change", xlim=(0, DURING + AFTER))
    ax.set_title("d  Secure basics after twenty other years")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=1.5, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=60)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use childhood_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v012_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v012_growing_up.png")
