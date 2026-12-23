"""What happens when one falls ill, if there is no sick pay? (v0.9.3)

    python3 sick_pay.py                 all of it (about 12 min on 2 cores)
    python3 sick_pay.py --quick         a rough look
    python3 sick_pay.py --keep-numbers  no new search for numbers that fit
    python3 sick_pay.py --redraw        tables and figure from saved results

Until now, people in the model who fell ill while they had a job went on working for full pay.
Here they stay at home, if they can afford it. We compare a society with Swedish-style sick pay
with others that lack all or part of it, and with what has been seen after hospital stays in
Denmark, the Netherlands and the United States.
"""
import argparse
import copy
import csv
import os

import numpy as np

import check
import unpaid_care
from calibrate import REPAIRED, SICKNESS, TRIALS, fits, look_at, repeat_trials
from care_currency import BASIC
from coupling import shocks
from coupling.measure import public_money, troubles
from coupling.world import World
from unpaid_care import EVIDENCE, in_parallel, look_at_care, run_for
from who_decides import middle

PEOPLE, MONTHS = 2000, 36
LEAVE = {"sick_leave": True}             # 78% of the lost pay, and the job is kept
RANGES = {"absent_share": (0.3, 1.0), "ill_at_work": (0.0, 0.5), "leave_absent": (0.0, 0.1)}
FITTING = "sickness_numbers.csv"
KEPT = unpaid_care.KEPT + SICKNESS


# ---- does it still look like Sweden when people stay at home? ----------------------------------
def try_numbers(job):
    numbers, seed = job
    care = look_at_care(numbers, seed, **LEAVE)
    if not all(fits(care, EVIDENCE).values()):
        return False
    more = {**unpaid_care.SWEDISH, **LEAVE}
    seen = {**look_at({**numbers, **REPAIRED}, seed, **more),
            **repeat_trials({**numbers, **REPAIRED}, seed, **more)}
    return all(fits(seen).values()) and all(fits(seen, TRIALS).values())


def search(jobs, draws):
    """Numbers about illness at work for each combination that already fits everything else."""
    r = np.random.default_rng(93)
    base, _ = unpaid_care.fitting(10 ** 6)
    work = [({**numbers, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for _ in range(draws) for i, numbers in enumerate(base)]
    good = in_parallel(try_numbers, work, jobs, 4)
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(KEPT)
        for (numbers, _), ok in zip(work, good):
            if ok:
                out.writerow([f"{numbers[k]:.5g}" for k in KEPT])
    print(f"{sum(good)} of {len(work)} combinations still fit")


def fitting(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    rows = [rows[i] for i in np.unique(np.linspace(0, len(rows) - 1, most).astype(int))]
    return [{k: float(r[k]) for k in KEPT} for r in rows]


# ---- with and without --------------------------------------------------------------------------
NONE = {"absence_pay": 0.0, "sick_pay": 0.0, "sick_floor": 0.0, "job_kept_when_ill": False}
SOCIETIES = {
    "Swedish-like": {},
    "sick pay only with a job": {"sick_pay": 0.0, "sick_floor": 0.0},
    "no sick pay": NONE,
    "... but the job is kept": {**NONE, "job_kept_when_ill": True},
    "... and ill people must search": {**NONE, "exempt_unwell": False},
    "... and care only with a job": {**NONE, "care_for_all": False},
    "... and hardly any safety net": {**NONE, "exempt_unwell": False, "care_for_all": False,
                                      "insurance": (), "insurance_after": 0.0},
    "a basic income instead": {**BASIC, "guarantee": 0.95, **NONE},
}
LASTING = 0.13                           # share of full health that never comes back, set so that
                                         # pay falls about as much as after hospital stays
ILLNESSES = {"passing illness": 0.0, "lasting illness": LASTING}
EFFECTS = ["not secure", "ill or exhausted", "not in work", "too long days", "income lost",
           "others in trouble", "pay lost, third year", "income lost, third year",
           "less in work, third year", "public money", "pay lost a month", "income lost a month"]
LEVELS = ["secure", "unwell", "in work", "output", "public money", "at home ill", "at work ill"]


def build(numbers, **more):
    return unpaid_care.build(numbers, **{**LEAVE, **more})


def watch(w):
    """Three years. Per person: months of trouble, income lost, and pay after tax, income and
    months out of work in the third year. For everyone: public money."""
    months, late, money = 0, 0, 0
    for month in range(MONTHS):
        w.one_month()
        months, money = months + troubles(w), money + public_money(w)
        if month >= MONTHS - 12:
            late = late + np.stack([w.earnings / w.price, w.income / w.price,
                                    ~(w.employed | w.in_jg)], axis=1)
    return months, late, money


def _one(job):
    """One society, one combination: eleven calm years, then illness strikes 5% of those in
    work, in a world of its own."""
    name, numbers, seed = job
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), 132)
    lot = np.random.default_rng(190_000 + seed).random(PEOPLE)
    hit = w.employed & ~w.on_leave & ~w.unwell & (lot < 0.05)
    calm = copy.deepcopy(w)
    without, late0, money0 = watch(calm)
    effects = []
    for lasting in ILLNESSES.values():
        if not hit.any():
            effects.append([np.nan] * len(EFFECTS))
            continue
        ill = copy.deepcopy(w)
        shocks.hit(ill, "illness", hit)
        ill.best_health[hit] -= lasting
        months, late, money = watch(ill)
        more, less = months - without, late0 - late
        pay, income = late0[hit, 0].sum(), late0[hit, 1].sum()
        effects.append([*more[hit, :5].mean(axis=0), more[~hit, 5].sum() / hit.sum(),
                        less[hit, 0].sum() / pay, less[hit, 1].sum() / income,
                        -less[hit, 2].mean() / 12, (money - money0) / hit.sum(),
                        *less[hit, :2].mean(axis=0) / 12])
    levels = without.mean(axis=0) / MONTHS
    return effects, [1 - levels[0], levels[1], 1 - levels[2], calm.output / calm.n,
                     money0 / MONTHS / calm.n, (calm.absent > 0).mean(),
                     calm.works_ill.mean()], [calm.books_error, calm.goods_error]


SAVED = "v093_scores.npz"


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs, 2)
    sets = fitting(12 if a.quick else a.combinations)
    found = in_parallel(_one, [(name, numbers, i) for i, numbers in enumerate(sets)
                               for name in SOCIETIES], a.jobs, 4)
    effects, levels, errors = (np.array(x).reshape(len(sets), len(SOCIETIES), *np.shape(x[0]))
                               for x in zip(*found))
    np.savez_compressed(SAVED, effects=effects, levels=levels, errors=errors,
                        unknown=[[s[k] for k in SICKNESS] for s in sets])


# ---- tables and figure -------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.names = z, list(SOCIETIES)
        self.whole = np.isfinite(z["effects"]).all(axis=(1, 2, 3))   # somebody was hit everywhere

    def effect(self, name, illness, what):
        return self.z["effects"][self.whole, self.names.index(name),
                                 list(ILLNESSES).index(illness), EFFECTS.index(what)]

    def level(self, name, what):
        return self.z["levels"][:, self.names.index(name), LEVELS.index(what)]

    def made_good(self, name, illness="lasting illness", among=slice(None)):
        """Share of the pay (after tax) lost in the third year that something else replaces."""
        return 1 - self.effect(name, illness, "income lost a month")[among].sum() \
            / self.effect(name, illness, "pay lost a month")[among].sum()


# after hospital stays, in people of working age: (place, pay or work, income)
SEEN = [
    ("Denmark, heart attack or stroke", "pay -15 to -20%", "household income -2 to -4%"),
    ("Netherlands, acute stay", "7 points fewer in work after two years", "own income -5%"),
    ("United States, ages 50-64", "pay -17%",
     "30% of the loss made good, household income -11%"),
]


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.9.3: falling ill with and without sick pay\n"
        f"{len(z['effects'])} combinations of numbers that fit Sweden, six trials and the care "
        f"figures, also when\npeople stay at home ill; {PEOPLE} people. Simulated. Medians, with "
        "the middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    out("\nTHE SOCIETIES")
    out(f"  {'':<33}" + "".join(f"{h:>14}" for h in LEVELS))
    for name in r.names:
        out(f"  {name:<33}" + "".join(
            f"{np.median(r.level(name, h)):>14{'.2f' if h in LEVELS[3:5] else '.1%'}}"
            for h in LEVELS))
    out("  output and public money: months of basic need a month, per person; at home, at work = "
        "ill people\n  with a job who stay at home, and who go to work because they cannot "
        "afford to stay")
    out("  Change from the Swedish-like society, in points: secure; unwell")
    for name in r.names[1:]:
        out(f"  {name:<33}" + "".join(
            f"{middle(r.level(name, h) - r.level(r.names[0], h), 100):>26}"
            for h in ("secure", "unwell")))

    units = {"not secure": "months", "ill or exhausted": "months", "not in work": "months",
             "income lost": "months of basic need", "public money": "months of basic need"}
    for illness in ILLNESSES:
        out(f"\nA {illness.upper()}: the three years after, per person who had a job")
        for what, unit in units.items():
            out(f"  more {what} ({unit})")
            for name in r.names:
                out(f"    {name:<33}{middle(r.effect(name, illness, what), 1, '{:.1f}'):>24}")

    out("\nDOES IT RESEMBLE REAL HOSPITAL STAYS? The third year after a lasting illness")
    out("  How much health never comes back was set so that pay falls about as much. Nothing "
        "else was fitted.")
    for name in r.names[:4]:
        pay, income, work = (np.median(r.effect(name, "lasting illness", f"{h}, third year"))
                             for h in ("pay lost", "income lost", "less in work"))
        out(f"  {name:<33}pay -{pay:.0%}, in work -{work * 100:.0f} points, own income "
            f"-{income:.0%}, {r.made_good(name):.0%} of the loss made good")
    for place, pay, income in SEEN:
        out(f"  {place:<33}{pay}; {income}")
    out("  How much of the loss is made good, by what we assumed about missing work when ill")
    share = z["unknown"][r.whole, SICKNESS.index("absent_share")]
    for text, among in (("little", share < 0.55), ("much", share > 0.75)):
        out(f"    {text:<8}" + "; ".join(f"{name} {r.made_good(name, among=among):.0%}"
                                          for name in (r.names[0], r.names[2])))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red = "#257de0", "#b93c07"
    r = Results(z)
    shown = {"Swedish-like": "Sick pay as in Sweden", "sick pay only with a job":
             "Only for those\nwith a job", "no sick pay": "No sick pay",
             "... and ill people must search": "... and ill people\nmust look for work",
             "... and hardly any safety net": "... and hardly any\nsafety net",
             "a basic income instead": "A basic income\ninstead"}
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.4), sharey=True)
    y = np.arange(len(shown))

    def bars(ax, title, label, values, form="{:.1f}"):
        ax.barh(y, values, 0.6, color=[blue] + [red] * 4 + [blue])
        for i, value in enumerate(values):
            ax.text(max(value, 0) + 0.02 * max(values), i, form.format(value), va="center")
        ax.set(yticks=y, yticklabels=shown.values(), ylim=(len(shown) - 0.5, -0.5),
               xlabel=label, xlim=(0, 1.15 * max(values)))
        ax.set_title(title)
        ax.spines[["top", "right"]].set_visible(False)

    def of(illness, what):
        return [abs(np.median(r.effect(n, illness, what))) for n in shown]
    bars(axes[0, 0], "a  Income lost to a passing illness",
         "months of basic need, over three years", of("passing illness", "income lost"))
    bars(axes[0, 1], "b  Security lost to a lasting illness",
         "months without secure basics, of 36", of("lasting illness", "not secure"))
    bars(axes[1, 0], "c  Lost pay that is made good", "% of the pay lost in the third year",
         [100 * r.made_good(n) for n in shown], "{:.0f}")
    axes[1, 0].axvline(30, color="#333333", lw=1, ls=":")
    axes[1, 0].text(31, 5.35, "found in the United States", va="center", fontsize=7)
    bars(axes[1, 1], "d  Ill or exhausted, among everyone", "% of all people",
         [100 * np.median(r.level(n, "unwell")) for n in shown])
    fig.tight_layout(w_pad=1.5, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=200)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use sickness_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v093_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v093_sick_pay.png")
