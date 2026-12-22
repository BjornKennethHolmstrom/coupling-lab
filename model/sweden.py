"""Do our conclusions hold in societies that look like Sweden? (v0.8)

    python3 sweden.py               all of it (about 25 min on 2 cores)
    python3 sweden.py --quick       a rough look
    python3 sweden.py --redraw      tables and figure from saved results

Uses the combinations of numbers that calibrate.py found (swedish_numbers.csv). In each of them
we change one thing about the Swedish-like society and see what happens. The spread between
combinations shows how much we do not know.
"""
import argparse
import os
from multiprocessing import get_context

import numpy as np

import check
from calibrate import REPAIRED, TARGETS, load, look_at
from coupling.conclusions import CLAIMS, judge, run_societies, spread, way_back
from coupling.measure import average_inflation, follow, warmed_up, with_and_without
from coupling.people import SEEKING
from coupling.settings import Settings

NEVER = float("inf")
FREE = {"must_search": False, "savings_limit": NEVER, "benefit_wait": 0, "benefit_paperwork": 0.15}
NO_INSURANCE = {"insurance": (), "insurance_after": 0.0}
STRICT = {"exempt_unwell": False, "sanction_months": 3, "sick_pay": 0.0, "sick_floor": 0.0}
# name: (ready-made society, what is changed in it)
SOCIETIES = {
    "Swedish-like": ("Swedish-like", {}),
    "no search requirement": ("Swedish-like", {"must_search": False}),
    "no savings limit": ("Swedish-like", {"savings_limit": NEVER}),
    "stricter requirement": ("Swedish-like", STRICT),
    "no unemployment insurance": ("Swedish-like", NO_INSURANCE),
    "stricter, no insurance": ("Swedish-like", {**STRICT, **NO_INSURANCE}),
    "assistance without conditions": ("Swedish-like", FREE),
    "job guarantee added": ("Swedish-like", {"job_guarantee": True}),
    "guarantee, no insurance": ("Top-up", {}),
    "basic income, no insurance": ("Basic income", {"tax": 0.4}),
    "our old means-tested": ("Means-tested", {}),
}
YEARS = ["secure", "in work", "support", "tax", "inflation", "homeless", "in want", "unemployed"]
PEOPLE = 2000


def build(name, numbers):
    society, changes = SOCIETIES[name]
    return Settings(society, **{"productivity": 2.0, "tax": 0.05, **REPAIRED, **numbers,
                                **({} if society == "Swedish-like" else {"search_push": 0.0}),
                                **changes})


def _one(job):
    """One society with one combination of numbers: two shocks, and ten ordinary years."""
    name, numbers, seed = job
    if SOCIETIES[name][0] == "Means-tested":            # it has its own rules for rehousing
        numbers = {k: v for k, v in numbers.items() if k != "rehouse"}
    w = warmed_up(build(name, numbers), PEOPLE, seed)
    shocks = [spread(with_and_without(w, "job loss", 60, seed=seed)),
              way_back(with_and_without(w, "step out", 36, seed=seed))]
    notes = follow(w, 120)
    out = ~w.employed & (w.path == SEEKING) & ~w.on_sick_pay
    return shocks + [notes["secure"].mean(), notes["employed"].mean(), notes["support"].mean(),
                     notes["tax"].mean(), average_inflation(notes["price"]), w.homeless.mean(),
                     (w.shortfall > w.line[:, 0]).mean(), out.sum() / (w.employed | out).sum()]


def _claims(job):
    numbers, seed = job
    numbers = {k: v for k, v in numbers.items() if k not in ("rehouse", "search_push")}
    scores = judge(run_societies({**numbers, **REPAIRED}, 1500, seed))
    return [scores[c.id] for c in CLAIMS]


def in_parallel(function, work, jobs):
    with get_context("fork").Pool(jobs) as pool:
        return np.array(pool.map(function, work, chunksize=4))


def run_all(a):
    fitting = load()[:20 if a.quick else a.combinations]
    work = [(name, numbers, i) for i, numbers in enumerate(fitting) for name in SOCIETIES]
    found = in_parallel(_one, work, a.jobs).reshape(len(fitting), len(SOCIETIES), -1)
    print("  societies done", flush=True)
    claims = in_parallel(_claims, [(numbers, i) for i, numbers in enumerate(fitting)], a.jobs)
    print("  the twelve conclusions done", flush=True)
    before = look_at({}, society="Means-tested")
    np.savez(SAVED, found=found, claims=claims,
             look=np.array([list(look_at({**n, **REPAIRED}, i).values())
                            for i, n in enumerate(fitting)]),
             before=np.array(list(before.values())))


def middle(x):
    """Median, and the range that holds the middle 90% of the combinations."""
    lo, mid, hi = np.quantile(x, [0.05, 0.5, 0.95])
    return mid, lo, hi


def report(z, checks, out=print):
    found, names = z["found"], list(SOCIETIES)
    n = len(found)
    out("Coupling model v0.8: do our conclusions hold in societies that look like Sweden?\n"
        f"{n} combinations of numbers that fit the Swedish figures and the trials; {PEOPLE} "
        "people. Simulated.\n"
        "Numbers are medians, with the middle 90% of the combinations in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)

    out("\nDOES IT LOOK LIKE SWEDEN?")
    out(f"  {'':<18}{'Sweden':>8}{'accepted':>16}{'model':>9}{'':>18}{'our old means-tested':>22}")
    for i, (k, (value, low, high, source)) in enumerate(TARGETS.items()):
        mid, lo, hi = middle(z["look"][:, i])
        d = 2 if k == "health gap" else 1
        show = (lambda v: f"{v:.2f}") if k == "health gap" else (lambda v: f"{100 * v:.{d}f}%")
        out(f"  {k:<18}{show(value):>8}{show(low) + ' to ' + show(high):>16}{show(mid):>9}"
            f"{'(' + show(lo) + ' to ' + show(hi) + ')':>18}{show(z['before'][i]):>22}")
        out(f"      {source}")

    base = found[:, names.index("Swedish-like")]
    out("\nWHAT IF WE CHANGE ONE THING?")
    out("  job loss = extra months of insecure housing, poor health or exhaustion in five years;\n"
        "  year out = change in the share who are back on their feet two years after a year out")
    out(f"\n  {'':<32}{'job loss':>9}{'':>16}{'year out':>10}{'':>18}"
        f"{'worse / better than now':>26}")
    for j, name in enumerate(names):
        a, b = middle(found[:, j, 0]), middle(found[:, j, 1])
        worse = (found[:, j, 0] - base[:, 0] > 0.5).mean()
        better = (base[:, 0] - found[:, j, 0] > 0.5).mean()
        out(f"  {name:<32}{a[0]:>9.1f}{f'({a[1]:.1f} to {a[2]:.1f})':>16}{b[0]:>+10.2f}"
            f"{f'({b[1]:+.2f} to {b[2]:+.2f})':>18}"
            + (f"{worse:>17.0%} /{better:>7.0%}" if j else ""))
    out("  (worse or better by at least half a month, share of the combinations)")
    top_up = found[:, names.index("guarantee, no insurance")]
    trouble, back = base[:, 0] - top_up[:, 0], top_up[:, 1] - base[:, 1]
    out("\n  C1 and C2 when the Swedish-like society, not our old one, is compared with a "
        "guarantee:")
    for name, x, limit in (("C1, extra months", trouble, 5), ("C2, share back", back, 0.10)):
        out(f"    {name:<18}{middle(x)[0]:.2f} ({middle(x)[1]:.2f} to {middle(x)[2]:.2f}); above "
            f"the limit of {limit:g} in {(x > limit).mean():.0%} of the combinations")

    out("\nTEN ORDINARY YEARS (medians)")
    out(f"  {'':<32}" + "".join(f"{y:>11}" for y in YEARS))
    for j, name in enumerate(names):
        out(f"  {name:<32}" + "".join(f"{v:>11.1%}" for v in np.median(found[:, j, 2:], axis=0)))

    out("\nTHE TWELVE CONCLUSIONS, WITH NUMBERS THAT FIT SWEDEN AND WITHOUT THE HEALTH TRAP")
    for i, c in enumerate(CLAIMS):
        v = z["claims"][:, i]
        mid, lo, hi = middle(v)
        out(f"  {c.id:<4}{c.text}\n      holds in {(v > c.limit).mean():>4.0%}   {c.unit}: "
            f"{mid:.2f} ({lo:.2f} to {hi:.2f}), must exceed {c.limit:g}")


def draw(z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, orange, dark = "#257de0", "#d9480f", "#333333"
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 7.6),
                               gridspec_kw={"height_ratios": [1, 1.1]})
    # a: every figure as a multiple of the Swedish one
    keys = list(TARGETS)
    for i, k in enumerate(keys):
        value, low, high, _ = TARGETS[k]
        a.plot([low / value, high / value], [i, i], color="#dddddd", lw=9, solid_capstyle="butt")
        mid, lo, hi = middle(z["look"][:, i] / value)
        a.plot([max(lo, 0.01), hi], [i, i], color=blue, lw=2)
        a.plot(mid, i, "o", color=blue, ms=5.5)
        old = z["before"][i] / value
        a.plot(np.clip(old, 0.034, 60), i, "s" if old > 0.034 else "<", color=orange, ms=5)
    a.axvline(1, color=dark, lw=1)
    a.set(xscale="log", xlim=(0.03, 70), yticks=range(len(keys)),
          yticklabels=[LONG[k] for k in keys], xticks=[0.1, 0.5, 1, 2, 10, 50],
          xticklabels=["a tenth", "half", "Sweden", "twice", "10 times", "50 times"])
    a.minorticks_off()
    a.invert_yaxis()
    a.set_title("a  Does it look like Sweden?", pad=22)
    a.plot([], [], color="#dddddd", lw=8, label="accepted")
    a.plot([], [], "o-", color=blue, ms=5, label="Swedish-like society")
    a.plot([], [], "s", color=orange, ms=5, label="our old means-tested society")
    a.legend(frameon=False, ncols=3, loc="lower right", bbox_to_anchor=(1.02, 0.98))
    # b: what a lost job does
    names = list(SOCIETIES)
    data = [z["found"][:, j, 0] for j in range(len(names))]
    colours = [dark] + [blue] * (len(names) - 2) + [orange]
    for i, (v, colour) in enumerate(zip(data, colours)):
        lo, q1, mid, q3, hi = np.quantile(v, [0.05, 0.25, 0.5, 0.75, 0.95])
        b.plot([lo, hi], [i, i], color=colour, lw=1)
        b.plot([q1, q3], [i, i], color=colour, lw=6, alpha=0.35, solid_capstyle="butt")
        b.plot(mid, i, "o", color=colour, ms=5.5)
        b.text(max(hi, 0) + 0.6, i, f"{mid:.1f}", va="center", color=colour,
               bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
    b.axvline(np.median(data[0]), color=dark, lw=0.8, ls=":")
    b.set(yticks=range(len(names)), yticklabels=[n[0].upper() + n[1:] for n in names],
          xlabel="extra months of insecure housing, poor health or exhaustion after a job loss")
    b.invert_yaxis()
    b.set_title("b  What if we change one thing?")
    for axis in (a, b):
        axis.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


LONG = {"unemployed": "unemployed", "long-term": "of them over half a year",
        "find a job": "find a job within a quarter",
        "find, long-term": "... if long-term unemployed",
        "insured": "unemployed with insurance", "homeless": "homeless",
        "in want": "unable to meet basic needs", "no buffer": "without a savings buffer",
        "health gap": "health gap, unemployed", "on sick pay": "on sick pay"}
SAVED = "v08_scores.npz"

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=200)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v08_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v08_sweden.png")
