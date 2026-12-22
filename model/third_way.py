"""Neither job-seeker nor ill: is there room for people whose path lies elsewhere? (v0.8.1)

    python3 third_way.py               all of it (about 20 min on 2 cores)
    python3 third_way.py --quick       a rough look
    python3 third_way.py --redraw      tables and figure from saved results

A system that asks people to look for work, unless they are ill, has two accepted ways of being
without a job. About one person in seven here has a calling outside paid work: care, study, art,
contemplation, shared work. What happens to them, and what does it cost everyone to make room?
"""
import argparse
import os
from multiprocessing import get_context

import numpy as np

import check
from calibrate import REPAIRED, SEARCHED, TARGETS, TRIALS, load
from coupling.conclusions import spread
from coupling.measure import average_inflation, follow, warmed_up, with_and_without
from coupling.settings import Settings
from run import rank_correlation

NEVER = float("inf")
FREE = {"must_search": False, "savings_limit": NEVER, "benefit_wait": 0, "benefit_paperwork": 0.15}
# a plan of one's own is accepted instead of job search, with lighter forms and no wait
PLANS = {"other_ways_count": True, "savings_limit": 1.0, "benefit_paperwork": 0.3,
         "benefit_wait": 0}
SOCIETIES = {
    "Swedish-like": {},
    "getting well is safe": {"grace_months": 12},
    "own plans count": PLANS,
    "... but half are refused": {**PLANS, "plans_accepted": 0.5},
    "own plans + safe recovery": {**PLANS, "grace_months": 12},
    "no search requirement": {"must_search": False},
    "job guarantee": {"job_guarantee": True, "jg_for_unwell": False},
    "job guarantee + own plans": {**PLANS, "grace_months": 12, "job_guarantee": True,
                                  "jg_for_unwell": False},
    "support without conditions": FREE,
    "small basic income added": {"guarantee": 0.5, "withdrawal": 0.0, "tax": 0.25},
    "full basic income": {**FREE, "guarantee": 0.95, "withdrawal": 0.0, "benefit": 0.0,
                          "tax": 0.4},
}
GROUPS = ["ill", "seeking", "own way"]
MEASURES = ["trouble", "secure", "in work", "hours", "output", "support", "tax", "inflation",
            "living as chosen"] \
    + [f"{g}, all" for g in GROUPS] + [f"{g}, calling" for g in GROUPS] \
    + ["in work, calling", "secure, calling", "unwell, calling", "unwell, others",
       "chosen life, calling", "held by illness", "shared work"]
PEOPLE = 2000


def build(name, numbers, **more):
    return Settings("Swedish-like", **{"productivity": 2.0, "tax": 0.05, **REPAIRED, **numbers,
                                       **SOCIETIES[name], **more})


def _one(job):
    """One society with one combination of numbers: a shock, and ten ordinary years."""
    name, numbers, seed, more = job
    w = warmed_up(build(name, numbers, **more), PEOPLE, seed)
    trouble = spread(with_and_without(w, "job loss", 60, seed=seed))
    notes = follow(w, 60)                       # five years to settle, then five to look at
    seen, prices, hours = [], [w.price], []
    c, rest = w.calling, ~w.calling
    for _ in range(60):
        w.one_month()
        groups = w.out_of_work_as()
        chosen = w.living_as_chosen() & w.secure()
        prices.append(w.price)
        seen.append([w.secure().mean(), (w.employed | w.in_jg).mean(),
                     np.where(w.employed, w.hours, w.in_jg * w.s.jg_hours).mean(),
                     w.output / w.n,
                     (w.support_cost + w.jg_cost) / max(w.output_value, 1e-9), w.tax, 0.0,
                     chosen.mean()]
                    + [g.mean() for g in groups] + [g[c].mean() for g in groups]
                    + [(w.employed | w.in_jg)[c].mean(), w.secure()[c].mean(),
                       w.unwell[c].mean(), w.unwell[rest].mean(), chosen[c].mean(),
                       w.locked.mean(), w.shared_work.mean()])
    m = np.mean(seen, axis=0)
    m[6] = average_inflation(np.array(prices))
    return [trouble] + list(m)


def in_parallel(function, work, jobs):
    with get_context("fork").Pool(jobs) as pool:
        return np.array(pool.map(function, work, chunksize=4))


# what does the harm to people with a calling? switch each mechanism off
SWITCHES = {"as found": {}, "recovery not held back": {"illness_lock": 0.0},
            "no strain from misfit": {"stress_misfit": 0.0},
            "neither": {"illness_lock": 0.0, "stress_misfit": 0.0}}


def run_all(a):
    fitting = load()[:20 if a.quick else a.combinations]
    k = len(fitting)
    found = in_parallel(_one, [(name, numbers, i, {}) for i, numbers in enumerate(fitting)
                               for name in SOCIETIES], a.jobs).reshape(k, len(SOCIETIES), -1)
    print("  societies done", flush=True)
    parts = in_parallel(_one, [("Swedish-like", numbers, i, more)
                               for i, numbers in enumerate(fitting) for more in SWITCHES.values()],
                        a.jobs).reshape(k, len(SWITCHES), -1)
    np.savez(SAVED, found=found, parts=parts,
             numbers=np.array([[f[name] for name in SEARCHED] for f in fitting]))


SAVED = "v081_scores.npz"


def middle(x):
    lo, mid, hi = np.quantile(x, [0.05, 0.5, 0.95])
    return mid, lo, hi


def report(z, checks, out=print):
    f, names = z["found"], list(SOCIETIES)
    n = len(f)

    def of(name, measure):
        return f[:, names.index(name), MEASURES.index(measure)]
    out("Coupling model v0.8.1: is there room for people who are neither job-seekers nor ill?\n"
        f"{n} combinations of numbers that fit ten Swedish figures and three trial results; "
        f"{PEOPLE} people. Simulated.\nMedians, with the middle 90% of the combinations in "
        "brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    out("\nTHE EVIDENCE WE FIT")
    for k, (value, low, high, source) in {**TARGETS, **TRIALS}.items():
        out(f"  {k:<30}{value:>7.3f}   accepted {low:g} to {high:g}\n      {source}")

    out("\nPEOPLE WITH A CALLING OUTSIDE PAID WORK (about one in seven): WHERE ARE THEY?")
    columns = ["in work, calling", "seeking, calling", "ill, calling", "own way, calling",
               "secure, calling", "unwell, calling", "chosen life, calling"]
    heads = ["in work", "seeking", "ill, no job", "own way", "secure", "all unwell", "chosen life"]
    out(f"  {'':<28}" + "".join(f"{h:>12}" for h in heads))
    for name in names:
        out(f"  {name:<28}" + "".join(f"{np.median(of(name, c)):>12.1%}" for c in columns))
    out("  own way = well, basic needs met, and following a path of their own outside paid work\n"
        "  chosen life = secure, and either on that path or in a job that fits, for the hours "
        "they would choose")

    out("\nEVERYONE")
    columns = ["trouble", "secure", "in work", "hours", "output", "support", "tax", "inflation",
               "living as chosen", "unwell, others", "held by illness"]
    heads = ["job loss", "secure", "in work", "work time", "output", "support", "tax", "inflation",
             "chosen", "unwell*", "held"]
    out(f"  {'':<28}" + "".join(f"{h:>10}" for h in heads))
    for name in names:
        row = [np.median(of(name, c)) for c in columns]
        out(f"  {name:<28}" + "".join(f"{v:>10.1f}" if c == "trouble" else f"{v:>10.2f}"
                                      if c == "output" else f"{v:>10.1%}"
                                      for c, v in zip(columns, row)))
    out("  job loss = extra months of trouble; work time = share of full time, everyone counted; "
        "*without a calling;\n  held = ill, without a job, and would lose the support by "
        "getting well")

    out("\nCHANGE COMPARED WITH THE SWEDISH-LIKE SOCIETY, IN THE SAME COMBINATION")
    out(f"  {'':<28}{'chosen life, calling':>28}{'unwell, calling':>26}{'work time':>26}")
    for name in names[1:]:
        line = f"  {name:<28}"
        for c, width in (("chosen life, calling", 28), ("unwell, calling", 26), ("hours", 26)):
            m, lo, hi = middle(of(name, c) - of("Swedish-like", c))
            line += f"{f'{100 * m:+.0f} ({100 * lo:+.0f} to {100 * hi:+.0f})':>{width}}"
        out(line)
    out("  (percentage points)")

    out("\nSHARE IN WORK, CHANGE FOR EVERYONE (percentage points)")
    for name in names[1:]:
        m, lo, hi = middle(of(name, "in work") - of("Swedish-like", "in work"))
        out(f"  {name:<28}{100 * m:+.0f} ({100 * lo:+.0f} to {100 * hi:+.0f})")

    out("\nWHAT MAKES PEOPLE WITH A CALLING UNWELL IN THE SWEDISH-LIKE SOCIETY?")
    p, j = z["parts"], MEASURES.index("unwell, calling")
    others = np.median(p[:, 0, MEASURES.index("unwell, others")])
    for i, name in enumerate(SWITCHES):
        m, lo, hi = middle(p[:, i, j])
        out(f"  {name:<28}{m:>7.1%}  ({lo:.1%} to {hi:.1%})")
    out(f"  {'(people without a calling)':<28}{others:>7.1%}")
    gap = of("Swedish-like", "unwell, calling") - of("Swedish-like", "unwell, others")
    out(f"  They are worse off than others in {(gap > 0.005).mean():.0%} of the combinations. "
        "The gap follows:")
    link = [rank_correlation(z["numbers"][:, i], gap) for i in range(len(SEARCHED))]
    for i in np.argsort(-np.abs(link))[:4]:
        out(f"    {SEARCHED[i]:<20}{link[i]:+.2f}")


def draw(z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    f, names = z["found"], list(SOCIETIES)

    def of(name, measure):
        return f[:, names.index(name), MEASURES.index(measure)]
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 7.8),
                               gridspec_kw={"height_ratios": [1, 1.05]})
    y = np.arange(len(names))
    left = np.zeros(len(names))
    for measure, label, colour, ink in (
            ("own way, calling", "on a path of their own", "#257de0", "white"),
            ("in work, calling", "in work", "#cfd4da", "black"),
            ("seeking, calling", "seeking work", "#f2a477", "black"),
            ("ill, calling", "ill, without a job", "#b93c07", "white")):
        v = np.array([of(name, measure).mean() for name in names]) * 100
        a.barh(y, v, left=left, color=colour, label=label, height=0.72, edgecolor="white")
        for i, x in enumerate(v):
            if x >= 3.5:
                a.text(left[i] + x / 2, i, f"{x:.0f}", ha="center", va="center", color=ink,
                       fontsize=7.5)
        left += v
    a.set(yticks=y, yticklabels=[n[0].upper() + n[1:] for n in names], xlim=(0, 100),
          xlabel="% of the people with a calling outside paid work (average)")
    a.invert_yaxis()
    a.legend(frameon=False, ncols=4, loc="lower right", bbox_to_anchor=(1.01, 0.99),
             columnspacing=1.2, handlelength=1.2)
    a.set_title("a  Where are the people whose path lies elsewhere?", pad=22)
    base = of("Swedish-like", "hours")
    for name in names:
        x = (of(name, "hours") / base - 1) * 100
        v = of(name, "chosen life, calling") * 100
        qx, qy = np.quantile(x, [0.25, 0.5, 0.75]), np.quantile(v, [0.25, 0.5, 0.75])
        colour = "#333333" if name == "Swedish-like" else "#257de0"
        b.plot([qx[0], qx[2]], [qy[1]] * 2, color=colour, lw=1, alpha=0.45)
        b.plot([qx[1]] * 2, [qy[0], qy[2]], color=colour, lw=1, alpha=0.45)
        b.plot(qx[1], qy[1], "o", color=colour, ms=5.5)
        dx, dy, ha = LABELS.get(name, (5, 5, "left"))
        shown = "Half of the plans refused" if name.startswith("...") else name
        b.annotate(shown[0].upper() + shown[1:], (qx[1], qy[1]), xytext=(dx, dy), ha=ha,
                   textcoords="offset points", color=colour)
    b.axvline(0, color="#999999", lw=0.8, ls=":")
    b.set(xlabel="working time in the whole society, change from Swedish-like (%)",
          ylabel="living securely, as they would choose\n(% of people with a calling)")
    b.set_title("b  Room for them, and what it costs in work")
    for axis in (a, b):
        axis.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


LABELS = {       # where to write the names in the lower figure: right, up, alignment
    "support without conditions": (6, 5, "left"), "own plans + safe recovery": (-6, 5, "right"),
    "... but half are refused": (6, 5, "left"),
    "own plans count": (-6, -12, "right"), "no search requirement": (-6, 5, "right"),
    "small basic income added": (-6, 5, "right"), "Swedish-like": (6, -12, "left"),
    "job guarantee": (-6, -12, "right"), "getting well is safe": (6, 5, "left")}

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
    with open("v081_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v081_third_way.png")
