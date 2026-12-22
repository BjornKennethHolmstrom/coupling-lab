"""Which of our conclusions survive if our invented numbers are wrong?

    python3 run.py                 the full test: 300 variations (about 10 min on 2 cores)
    python3 run.py --samples 40    a quick look
    python3 run.py --rules         print the rules of every society in plain language
    python3 run.py --redraw        redraw the figure and tables from saved results

Every number in settings.NUMBERS is varied at the same time, independently, between half and
double its value (shares stop at 100%). Each variation simulates all the societies that our
claims are about (coupling/conclusions.py) and checks every claim again. Only `productivity`
stays put, because it defines what we mean by a lean and an affluent economy.
"""
import argparse
import csv
import os
from multiprocessing import get_context

import numpy as np

import check
from coupling.conclusions import CLAIMS, judge, run_societies, spread, way_back
from coupling.measure import warmed_up, with_and_without
from coupling.rules import rules_for
from coupling.settings import NUMBERS, SOCIETIES, Settings

VARIED = [name for name in NUMBERS if name != "productivity"]
SHARES = {"save_min", "save_span", "owner_saving", "firm_payout", "wage_lag", "health_capacity",
          "shortfall_capacity", "housing_capacity", "commons_max", "supply_cut", "job_search",
          "expect_speed", "expect_anchor"}          # these cannot exceed 1
PEOPLE = 1500


def variations(count, seed=2026):
    """Spread the variations evenly: every number visits every part of its range equally often
    (a Latin hypercube). Returns one dictionary of numbers per variation, and their position in
    the range from 0 (half) to 1 (double)."""
    r = np.random.default_rng(seed)
    place = np.stack([(r.permutation(count) + r.random(count)) / count for _ in VARIED], axis=1)
    sets = []
    for row in place:
        values = {name: NUMBERS[name][0] * 2 ** (2 * x - 1) for name, x in zip(VARIED, row)}
        sets.append({k: min(1.0, v) if k in SHARES else v for k, v in values.items()})
    return sets, place


def _one(job):
    numbers, seed = job
    return judge(run_societies(numbers, PEOPLE, seed))


def simulate(samples, repeats, jobs):
    sets, place = variations(samples)
    work = [({}, k) for k in range(repeats)] + [(s, 100 + i) for i, s in enumerate(sets)]
    if jobs > 1:
        with get_context("fork").Pool(jobs) as pool:
            scores = pool.map(_one, work, chunksize=2)
    else:
        scores = [_one(job) for job in work]
    table = np.array([[s[c.id] for c in CLAIMS] for s in scores])
    return table[:repeats], table[repeats:], place


def rank_correlation(x, y):
    """-1 to 1: how reliably y rises (or falls) as x grows."""
    def ranks(v):
        return np.unique(v, return_inverse=True)[1].astype(float) if len(np.unique(v)) < len(v) \
            else np.argsort(np.argsort(v)).astype(float)
    rx, ry = ranks(x), ranks(y)
    return 0.0 if ry.std() == 0 or rx.std() == 0 else float(np.corrcoef(rx, ry)[0, 1])


def analyse(varied, place):
    limits = np.array([c.limit for c in CLAIMS])
    holds = varied > limits
    link = np.array([[rank_correlation(place[:, j], varied[:, i]) for j in range(len(VARIED))]
                     for i in range(len(CLAIMS))])
    return holds, link


# C1 and C2 compare two societies that differ in several ways at once. Change one thing at a time:
# (name, society, its choices), all in the affluent economy.
HARSH = {k: SOCIETIES["Means-tested"][k] for k in ("evict_after", "care_for_all", "rehouse")}
KIND = {k: SOCIETIES["Top-up"][k] for k in HARSH}
ONE_AT_A_TIME = [
    ("means-tested: 65% of need, conditions", "Means-tested", {}),
    ("  + no eviction, health care for all", "Means-tested", KIND),
    ("  + 95% of need, same conditions", "Means-tested", {"benefit": 0.95}),
    ("  + no conditions or savings limit, still 65%", "Top-up", {**HARSH, "guarantee": 0.65}),
    ("  + 95% of need and no conditions", "Top-up", HARSH),
    ("guarantee: all of it", "Top-up", {}),
]


def _part(job):
    case, seed = job
    _, society, choices = ONE_AT_A_TIME[case]
    w = warmed_up(Settings(society, productivity=2.0, tax=0.07 if society == "Top-up" else 0.0,
                           **choices), 3000, seed)
    return (spread(with_and_without(w, "job loss", 60, seed=seed)),
            way_back(with_and_without(w, "step out", 36, seed=seed)))


def what_does_the_work(jobs, repeats=10):
    """The effect of a lost job and of a year out in each of the societies above."""
    work = [(case, seed) for case in range(len(ONE_AT_A_TIME)) for seed in range(repeats)]
    if jobs > 1:
        with get_context("fork").Pool(jobs) as pool:
            found = pool.map(_part, work)
    else:
        found = [_part(job) for job in work]
    found = np.array(found).reshape(len(ONE_AT_A_TIME), repeats, 2)
    return found.mean(axis=1), 2.26 * found.std(axis=1, ddof=1) / np.sqrt(repeats)


def report(default, varied, place, checks, parts, out=print):
    holds, link = analyse(varied, place)
    n = len(varied)
    noise = 4 / np.sqrt(n)                   # links weaker than this may be chance
    out(f"Coupling model v0.7: which conclusions survive if the invented numbers are wrong?\n"
        f"{n} variations of {len(VARIED)} numbers, each between half and double its value; "
        f"{PEOPLE} people per society. Simulated.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    out("\nCLAIMS   (usual = with our own numbers, average of "
        f"{len(default)} runs; range = middle 90% of the variations)")
    for i, c in enumerate(CLAIMS):
        lo, hi = np.quantile(varied[:, i], [0.05, 0.95])
        half = 1.96 * np.sqrt(holds[:, i].mean() * (1 - holds[:, i].mean()) / n)
        out(f"\n  {c.id}  {c.text}")
        out(f"      holds in {holds[:, i].mean():.0%} (±{half:.0%}) of the variations")
        out(f"      {c.unit}: usual {default[:, i].mean():.2f}, range {lo:.2f} to {hi:.2f}, "
            f"must exceed {c.limit:g}")
        for j in np.argsort(-np.abs(link[i]))[:3]:
            if abs(link[i, j]) < noise:
                continue
            low, high = place[:, j] < 1 / 3, place[:, j] > 2 / 3
            out(f"      depends on {VARIED[j]} ({NUMBERS[VARIED[j]][1]}):\n"
                f"          holds in {holds[low, i].mean():.0%} when it is low, "
                f"{holds[high, i].mean():.0%} when it is high (link {link[i, j]:+.2f})")
    out("\nWHICH PART OF THE GUARANTEE DOES THE WORK? (C1 and C2, one change at a time)")
    out(f"  {'':<48}{'job loss: extra':>18}{'a year out: change':>22}")
    out(f"  {'':<48}{'months of trouble':>18}{'in share recovered':>22}")
    for (name, _, _), (trouble, back), (t_ci, b_ci) in zip(ONE_AT_A_TIME, *parts):
        out(f"  {name:<48}{trouble:>11.1f} ±{t_ci:>5.1f}{back:>+15.2f} ±{b_ci:>5.2f}")
    out("  (± 95% interval over 10 runs; our usual numbers)")
    strongest = np.abs(link).max(axis=0)
    order = np.argsort(-strongest)
    out(f"\nNUMBERS THAT MATTER MOST (links weaker than {noise:.2f} may be chance)")
    for j in order:
        if strongest[j] < noise:
            break
        linked = ", ".join(c.id for i, c in enumerate(CLAIMS) if abs(link[i, j]) >= noise)
        out(f"  {VARIED[j]:<20}{strongest[j]:.2f}   {NUMBERS[VARIED[j]][1]}  [{linked}]")
    quiet = [VARIED[j] for j in order if strongest[j] < noise]
    out(f"\nNO CLEAR EFFECT ON ANY CLAIM ({len(quiet)} of {len(VARIED)}): {', '.join(quiet)}")


def draw(varied, place, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    holds, link = analyse(varied, place)
    noise = 4 / np.sqrt(len(varied))
    top = np.argsort(-np.abs(link).max(axis=0))[:14]
    top = [j for j in top if np.abs(link[:, j]).max() >= noise]
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 6.4), gridspec_kw={"width_ratios": [1, 2.3]})
    y = np.arange(len(CLAIMS))
    share = holds.mean(axis=0) * 100
    a.hlines(y, 0, share, color="#c9c9c9", lw=2)
    a.plot(share, y, "o", color="#257de0", ms=6)
    for yy, v in zip(y, share):
        a.text(v - 4, yy - 0.33, f"{v:.0f}", ha="right", va="center")
    a.set(yticks=y, yticklabels=[f"{c.id}  {SHORT[c.id]}" for c in CLAIMS], xlim=(0, 104),
          xlabel="variations where it holds (%)")
    a.set_title("a  How robust?")
    a.invert_yaxis()
    a.spines[["top", "right"]].set_visible(False)
    colours = LinearSegmentedColormap.from_list("d", ["#d9480f", "#f4f4f4", "#257de0"])
    b.imshow(link[:, top], cmap=colours, vmin=-0.8, vmax=0.8, aspect="auto")
    for i in range(len(CLAIMS)):
        for k, j in enumerate(top):
            if abs(link[i, j]) >= noise:
                b.text(k, i, f"{link[i, j]:+.1f}", ha="center", va="center", fontsize=7,
                       color="white" if abs(link[i, j]) > 0.6 else "black")
    b.set(yticks=y, yticklabels=[c.id for c in CLAIMS], xticks=range(len(top)))
    names = [VARIED[j].replace("jg_", "job guarantee_").replace("_", " ") for j in top]
    b.set_xticklabels(names, rotation=60, ha="right",
                      rotation_mode="anchor")
    b.set_title("b  What does it depend on?")
    b.set_xlabel("blue: the claim gets stronger when the number is higher\n"
                 "orange: weaker (rank correlation; blank = may be chance)")
    b.tick_params(length=0)
    b.spines[:].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


SHORT = {"C1": "job loss spreads\nunder means-testing", "C2": "hard way back\nafter a year out",
         "C3": "affluent: guarantee\nworks", "C4": "affluent: basic\nincome works",
         "C5": "character matters\nlittle", "C6": "job guarantee\nadds security",
         "C7": "job guarantee\nbuilds commons", "C8": "commons do not\ncushion a shock",
         "C9": "lean: basic income\nmeets needs", "C10": "... but prices race",
         "C11": "... and taxing it\naway fails", "C12": "interest feeds\nitself"}


def save_samples(varied, place, path):
    sets, _ = variations(len(varied))
    with open(path, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow([c.id for c in CLAIMS] + VARIED)
        for scores, numbers in zip(varied, sets):
            out.writerow([f"{v:.5g}" for v in scores] + [f"{numbers[k]:.5g}" for k in VARIED])


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--samples", type=int, default=300)
    a.add_argument("--repeats", type=int, default=10)
    a.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    a.add_argument("--rules", action="store_true")
    a.add_argument("--redraw", action="store_true")
    a = a.parse_args()
    if a.rules:
        for name in SOCIETIES:
            print(f"\n{name}")
            for group in rules_for(Settings(name)).values():
                for rule in group:
                    print(f"  - {rule}")
        raise SystemExit
    checks, _ = check.run_all(quiet=True)
    if a.redraw:
        saved = np.load("v07_scores.npz")
        default, varied, place = saved["default"], saved["varied"], saved["place"]
    else:
        default, varied, place = simulate(a.samples, a.repeats, a.jobs)
        np.savez("v07_scores.npz", default=default, varied=varied, place=place)
        save_samples(varied, place, "v07_samples.csv")
    with open("v07_results.txt", "w") as f:
        def both(text):
            print(text)
            print(text, file=f)
        report(default, varied, place, checks, what_does_the_work(a.jobs), both)
    draw(varied, place, "v07_robustness.png")
    print("\nSaved v07_results.txt, v07_robustness.png")
