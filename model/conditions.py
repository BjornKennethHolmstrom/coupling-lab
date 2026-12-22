"""Which conditions do the harm? (v0.7.1)

    python3 conditions.py               all of it (about 20 min on 2 cores)
    python3 conditions.py --quick       a rough look
    python3 conditions.py --redraw      tables and figure from saved results

A means-tested benefit and an income guarantee differ in seven ways. Each is a switch here, so we
can go from one to the other a step at a time, in any order. All in the affluent economy.
"""
import argparse
import os
from itertools import product
from math import factorial
from multiprocessing import get_context

import numpy as np

import check
from coupling.conclusions import spread, way_back
from coupling.measure import average_inflation, follow, warmed_up, with_and_without
from coupling.settings import SOCIETIES, Settings
from run import PEOPLE, VARIED, rank_correlation, variations

NEVER = float("inf")
# what is changed when each of them is removed (or, for the last two, improved)
STEPS = {
    "search":  ("job-search requirement and sanctions", {"must_search": False}),
    "savings": ("savings limit", {"savings_limit": NEVER}),
    "wait":    ("waiting month", {"benefit_wait": 0}),
    "forms":   ("difficult forms", {"benefit_paperwork": 0.15}),
    "low pay": ("nothing for people on low pay", {"benefit_in_work": True}),
    "amount":  ("low amount (65%, not 95% of need)", {"benefit": 0.95}),
    "home":    ("eviction, and health care only with a job",
                {k: SOCIETIES["Top-up"][k] for k in ("evict_after", "care_for_all", "rehouse")}),
}
NAMES = list(STEPS)
CONDITIONS = NAMES[:5]              # the five conditions attached to the benefit itself
MEASURES = ["trouble", "back"]      # months of trouble after a job loss; return after a year out


def society(removed, numbers=None, **more):
    """The means-tested society with some of the seven things removed."""
    choices = {}
    for name in removed:
        choices.update(STEPS[name][1])
    return Settings("Means-tested", **{"productivity": 2.0, "tax": 0.07, **(numbers or {}),
                                       **choices, **more})


def _shocks(job):
    removed, numbers, n, seed, more = job
    w = warmed_up(society(removed, numbers, **more), n, seed)
    return (spread(with_and_without(w, "job loss", 60, seed=seed)),
            way_back(with_and_without(w, "step out", 36, seed=seed)))


def _ten_years(job):
    removed, numbers, n, seed, more = job
    w = warmed_up(society(removed, numbers, **more), n, seed)
    notes = follow(w, 120)
    needy = ~w.employed & (w.savings < w.price)          # no job and nearly no savings
    return [notes[k].mean() for k in ("secure", "employed", "output", "support", "tax")] \
        + [average_inflation(notes["price"]), w.homeless.mean(),
           (needy & (w.support > 0)).sum() / max(needy.sum(), 1)]


def in_parallel(function, work, jobs):
    if jobs <= 1:
        return np.array([function(job) for job in work])
    with get_context("fork").Pool(jobs) as pool:
        return np.array(pool.map(function, work, chunksize=4))


# ----- the experiments ----------------------------------------------------------------------
def all_orders(jobs, repeats, n):
    """Every combination of the seven steps: 128 societies."""
    combos = [tuple(k for k, on in zip(NAMES, row) if on) for row in product([0, 1], repeat=7)]
    found = in_parallel(_shocks, [(c, None, n, r, {}) for c in combos for r in range(repeats)],
                        jobs)
    return found.reshape(*[2] * 7, repeats, 2)


def key_societies():
    """Remove one thing from means-testing, or put one thing back into the guarantee."""
    keys = {"means-tested": (), "guarantee": tuple(NAMES), "no conditions": tuple(CONDITIONS)}
    for name in NAMES:
        keys["without " + name] = (name,)
        keys["back " + name] = tuple(k for k in NAMES if k != name)
    return keys


# Kinder ways to require job search, in the means-tested society and in the guarantee
GENTLER = {
    "as it is": {},
    "no lost months after a miss": {"sanction_months": 0},
    "half as many misses": {"search_demands": 0.5},
    "people who are unwell are exempt": {"exempt_unwell": True},
    "exempt, and no lost months": {"exempt_unwell": True, "sanction_months": 0},
    "no requirement": {"must_search": False},
}
EXEMPT = {"exempt_unwell": True}


PUSHES = [0.0, 0.5, 1.0, 2.0]       # required search raises the chance of a job by 0 to 200%


def run_all(a):
    keys = key_societies()
    people, repeats = (1000, 2) if a.quick else (3000, 10)
    samples = 20 if a.quick else a.samples
    sets, place = variations(samples)
    orders = all_orders(a.jobs, repeats, people)
    print("  all combinations done", flush=True)
    years = in_parallel(_ten_years, [(c, None, people, r, {}) for c in keys.values()
                                     for r in range(repeats)], a.jobs)
    push = in_parallel(_shocks, [((), None, people, r, {"search_push": p}) for p in PUSHES
                                 for r in range(repeats)], a.jobs)
    push_years = in_parallel(_ten_years, [((), None, people, r, {"search_push": p})
                                          for p in PUSHES for r in range(repeats)], a.jobs)
    lean = in_parallel(_shocks, [(c, {"productivity": 1.0}, people, r, {})
                                 for c in keys.values() for r in range(repeats)], a.jobs)
    but_search = tuple(k for k in NAMES if k != "search")
    work = [(start, None, people, r, change) for start in ((), but_search)
            for change in GENTLER.values() for r in range(repeats)]
    gentler = in_parallel(_shocks, work, a.jobs).reshape(2, len(GENTLER), repeats, 2)
    gentler_years = in_parallel(_ten_years, work, a.jobs).reshape(2, len(GENTLER), repeats, -1)
    print("  costs, requirements that work, lean economy, gentler rules done", flush=True)
    # in the variations: the key societies, and the means-tested one with the exemption,
    # alone and together with home and care
    cases = [(c, {}) for c in keys.values()] + [((), EXEMPT), (("home",), EXEMPT)]
    varied = in_parallel(_shocks, [(c, numbers, PEOPLE, 100 + i, more)
                                   for i, numbers in enumerate(sets) for c, more in cases],
                         a.jobs)
    k = len(keys)
    np.savez(SAVED, orders=orders, years=years.reshape(k, repeats, -1),
             push=push.reshape(len(PUSHES), repeats, 2),
             push_years=push_years.reshape(len(PUSHES), repeats, -1),
             lean=lean.reshape(k, repeats, 2), place=place,
             varied=varied.reshape(samples, len(cases), 2),
             gentler=gentler, gentler_years=gentler_years)


# ----- making sense of them -----------------------------------------------------------------
def fair_share(table):
    """How much each step contributes, averaged over every order in which the seven could be
    taken (Shapley value). The seven shares add up to the whole difference."""
    k = len(NAMES)
    share = np.zeros(k)
    for i in range(k):
        for others in product([0, 1], repeat=k - 1):
            size = sum(others)
            weight = factorial(size) * factorial(k - 1 - size) / factorial(k)
            before = others[:i] + (0,) + others[i:]
            after = others[:i] + (1,) + others[i:]
            share[i] += weight * (table[after] - table[before])
    return share


def mean_and_interval(values, axis=0):
    n = values.shape[axis]
    return values.mean(axis), 2.26 * values.std(axis, ddof=1) / np.sqrt(n)     # 95%, 10 runs


def step(name, on):
    """Position in the table of all combinations: only `name` differs from the rest."""
    return tuple(int((k == name) == on) for k in NAMES)


def report(z, checks, out=print):
    keys = list(key_societies())
    repeats = z["orders"].shape[-2]
    out("Coupling model v0.7.1: which conditions do the harm?\n"
        f"Affluent economy, {repeats} runs of 3000 people, ± 95% interval. Simulated.\n")
    out("CHECKS")
    for line in checks:
        out(line)

    m, ci = mean_and_interval(z["orders"], axis=-2)
    none, everything = (0,) * 7, (1,) * 7
    out("\nONE AT A TIME   (extra months of insecure housing, poor health or exhaustion after a "
        "job loss;\n"
        "                 change in the share who are back on their feet after a year out)")
    out(f"\n  {'':<54}{'job loss':>14}{'a year out':>16}")
    out(f"  {'means-tested society':<54}{m[none][0]:>8.1f} ±{ci[none][0]:>4.1f}"
        f"{m[none][1]:>+10.2f} ±{ci[none][1]:>4.2f}")
    for name in NAMES:
        x, e = m[step(name, True)], ci[step(name, True)]
        out(f"    remove only: {STEPS[name][0]:<39}{x[0]:>8.1f} ±{e[0]:>4.1f}"
            f"{x[1]:>+10.2f} ±{e[1]:>4.2f}")
    out(f"  {'income guarantee':<54}{m[everything][0]:>8.1f} ±{ci[everything][0]:>4.1f}"
        f"{m[everything][1]:>+10.2f} ±{ci[everything][1]:>4.2f}")
    for name in NAMES:
        x, e = m[step(name, False)], ci[step(name, False)]
        out(f"    put back only: {STEPS[name][0]:<37}{x[0]:>8.1f} ±{e[0]:>4.1f}"
            f"{x[1]:>+10.2f} ±{e[1]:>4.2f}")

    out("\nFAIR SHARES   (part of the whole difference that each accounts for, averaged over every "
        "order\n               in which the seven can be removed)")
    shares = [fair_share(m[..., i]) for i in (0, 1)]
    for i in np.argsort(shares[0]):
        out(f"  {STEPS[NAMES[i]][0]:<46}{shares[0][i] / shares[0].sum() + 0.0:>8.0%}"
            f"{abs(shares[1][i] / shares[1].sum()):>14.0%}")

    out("\nGENTLER WAYS TO REQUIRE JOB SEARCH")
    out(f"  {'':<38}{'means-tested society':^36}   {'guarantee + requirement':^36}")
    out(f"  {'':<38}" + "   ".join([f"{'job loss':>9}{'year out':>9}{'helped':>8}{'homeless':>10}"]
                                  * 2))
    g, gy = z["gentler"].mean(axis=2), z["gentler_years"].mean(axis=2)
    for i, name in enumerate(GENTLER):
        out(f"  {name:<38}" + "   ".join(
            f"{g[j, i, 0]:>9.1f}{g[j, i, 1]:>+9.2f}{gy[j, i, 7]:>8.0%}{gy[j, i, 6]:>10.1%}"
            for j in (0, 1)))
    out("  helped = share of people without job and savings who get support; homeless = share of "
        "everyone, after 12 years")

    out("\nWHAT IF REQUIREMENTS DO MAKE PEOPLE FIND JOBS FASTER?   (means-tested society)")
    for i, p in enumerate(PUSHES):
        x, e = mean_and_interval(z["push"][i])
        out(f"  chance of a job +{p:<5.0%}  job loss {x[0]:>5.1f} ±{e[0]:.1f}   a year out "
            f"{x[1]:>+5.2f}   in work {z['push_years'][i].mean(0)[1]:.1%}")
    x = m[step("search", True)]
    out(f"  no requirement         job loss {x[0]:>5.1f}        a year out {x[1]:>+5.2f}")

    out("\nTEN YEARS IN EACH SOCIETY")
    out(f"  {'':<26}{'secure':>8}{'in work':>9}{'output':>8}{'support':>9}{'tax':>7}"
        f"{'inflation':>10}{'homeless':>9}{'helped':>8}")
    for name, y in zip(keys, z["years"].mean(axis=1)):
        out(f"  {name:<26}{y[0]:>8.1%}{y[1]:>9.1%}{y[2]:>8.2f}{y[3]:>9.1%}{y[4]:>7.1%}"
            f"{y[5]:>10.1%}{y[6]:>9.1%}{y[7]:>8.0%}")

    out("\nLEAN ECONOMY   (job loss, a year out)")
    for name, y in zip(keys, z["lean"].mean(axis=1)):
        out(f"  {name:<26}{y[0]:>8.1f}{y[1]:>+10.2f}")

    v, n = z["varied"], len(z["varied"])
    at = {name: i for i, name in enumerate(keys)}
    out(f"\nDOES IT HOLD WHEN OUR NUMBERS VARY?   ({n} variations of {len(VARIED)} numbers, "
        "half to double)")
    back = np.stack([v[:, at["back " + k], 0] - v[:, at["guarantee"], 0] for k in NAMES], 1)
    gain = np.stack([v[:, at["means-tested"], 0] - v[:, at["without " + k], 0] for k in NAMES], 1)
    out(f"  {'':<46}{'does most harm when':>22}{'helps most when':>18}")
    out(f"  {'':<46}{'put into the guarantee':>22}{'taken away':>18}")
    for i, k in enumerate(NAMES):
        out(f"  {STEPS[k][0]:<46}{(back.argmax(1) == i).mean():>22.0%}"
            f"{(gain.argmax(1) == i).mean():>18.0%}")
    base, full = v[:, at["means-tested"]], v[:, at["guarantee"]]
    free, amount = v[:, at["no conditions"]], v[:, at["without amount"]]
    tests = {
        "removing the five conditions helps more than raising the amount":
            free[:, 0] < amount[:, 0],
        "C1 holds (means-tested as it is)": base[:, 0] - full[:, 0] > 5,
        "C1 holds with the unwell exempt": v[:, -2, 0] - full[:, 0] > 5,
        "C1 holds with the unwell exempt, home and care protected":
            v[:, -1, 0] - full[:, 0] > 5,
        "C2 holds (means-tested as it is)": full[:, 1] - base[:, 1] > 0.10,
        "C2 holds with the unwell exempt": full[:, 1] - v[:, -2, 1] > 0.10,
        "C2 holds with the unwell exempt, home and care protected":
            full[:, 1] - v[:, -1, 1] > 0.10}
    for name, holds in tests.items():
        out(f"  {name:<66}{holds.mean():>6.0%}")
    out("\n  Typical extra months after a job loss (median, middle 90% of the variations)")
    for name, x in (("means-tested as it is", base), ("with the unwell exempt", v[:, -2]),
                    ("with the unwell exempt, home and care protected", v[:, -1]),
                    ("income guarantee", full)):
        lo, mid, hi = np.quantile(x[:, 0], [0.05, 0.5, 0.95])
        out(f"  {name:<50}{mid:>6.1f}   ({lo:.1f} to {hi:.1f})")
    out("\n  The harm done by the search requirement alone (put into the guarantee) follows:")
    link = np.array([rank_correlation(z["place"][:, j], back[:, 0]) for j in range(len(VARIED))])
    for j in np.argsort(-np.abs(link))[:5]:
        if abs(link[j]) >= 4 / np.sqrt(n):
            out(f"    {VARIED[j]:<20}{link[j]:+.2f}")


def draw(z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, orange, grey = "#257de0", "#d9480f", "#c9c9c9"
    m, ci = mean_and_interval(z["orders"][..., 0], axis=-1)
    order = np.argsort([-m[step(k, False)] for k in NAMES])
    names = [NAMES[i] for i in order]
    y = np.arange(len(names))
    fig, axes = plt.subplot_mosaic("ab;cc", figsize=(7.2, 6.2),
                                   gridspec_kw={"height_ratios": [1.25, 1]})
    a, b, c = axes["a"], axes["b"], axes["c"]

    start, end = m[(0,) * 7], m[(1,) * 7]
    a.axvline(start, color=orange, lw=1, zorder=0)
    a.axvline(end, color=blue, lw=1, zorder=0)
    removed = [m[step(k, True)] for k in names]
    put_back = [m[step(k, False)] for k in names]
    a.hlines(y - 0.13, removed, start, color=orange, lw=2.5, alpha=0.35)
    a.hlines(y + 0.13, end, put_back, color=blue, lw=2.5, alpha=0.35)
    a.errorbar(removed, y - 0.13, xerr=[ci[step(k, True)] for k in names], fmt="s", ms=4.5,
               color=orange, elinewidth=1)
    a.errorbar(put_back, y + 0.13, xerr=[ci[step(k, False)] for k in names], fmt="o", ms=5,
               color=blue, elinewidth=1)
    a.text(start, -0.75, "means-tested:\nremove only this", color=orange, ha="center", va="bottom")
    a.text(end, -0.75, "guarantee:\nput back only this", color=blue, ha="left", va="bottom")
    a.set(yticks=y, yticklabels=[SHORT[k] for k in names], xlim=(-2, 53),
          xlabel="extra months of trouble after a job loss")
    a.set_ylim(len(names) - 0.4, -0.6)
    a.set_title("a  One at a time", pad=32)

    keys = list(key_societies())
    v = z["varied"][..., 0]
    harm = [v[:, keys.index("back " + k)] - v[:, keys.index("guarantee")] for k in names]
    newer = tuple(int(x) for x in matplotlib.__version__.split(".")[:2]) >= (3, 10)
    sideways = {"orientation": "horizontal"} if newer else {"vert": False}
    b.boxplot(harm, positions=y, **sideways, widths=0.5, whis=(5, 95), showfliers=False,
              patch_artist=True, boxprops={"facecolor": "#d3e5f9", "edgecolor": blue},
              medianprops={"color": blue, "lw": 2}, whiskerprops={"color": blue},
              capprops={"color": blue})
    b.axvline(0, color=grey, lw=1, zorder=0)
    b.set(yticks=y, yticklabels=[], xlabel="harm when put back into the guarantee (months)")
    b.set_ylim(len(names) - 0.4, -0.6)
    b.set_title(f"b  The same in {len(v)} variations", pad=32)

    g, gi = mean_and_interval(z["gentler"][..., 0], axis=-1)
    x = np.arange(len(GENTLER))
    for j, (colour, mark, label) in enumerate(((orange, "s", "means-tested society"),
                                               (blue, "o", "guarantee with this requirement"))):
        c.bar(x + (j - 0.5) * 0.36, g[j], 0.34, color=colour, alpha=0.8, label=label,
              hatch=("", "//")[j], edgecolor="white")
        c.errorbar(x + (j - 0.5) * 0.36, g[j], yerr=gi[j], fmt="none", ecolor="#333333",
                   elinewidth=1)
    c.set(xticks=x, xticklabels=["as it is", "no lost months\nafter a miss",
                                 "half as many\nmisses", "the unwell\nare exempt",
                                 "exempt, and no\nlost months", "no\nrequirement"],
          ylabel="extra months of trouble\nafter a job loss")
    c.set_title("c  Gentler requirements")
    c.legend(frameon=False, loc="lower right", bbox_to_anchor=(1.0, 0.98), ncols=2)
    for axis in (a, b, c):
        axis.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


SHORT = {"search": "job-search requirement\nand sanctions", "savings": "savings limit",
         "wait": "waiting month", "forms": "difficult forms",
         "low pay": "nothing for people\non low pay", "amount": "low amount\n(65%, not 95%)",
         "home": "eviction, and care\nonly with a job"}
SAVED = "v071_scores.npz"
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--samples", type=int, default=300)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v071_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v071_conditions.png")
