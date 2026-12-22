"""Housing: does a home come first, and what does a poor one do in the long run? (v0.8.2)

    python3 housing.py                all of it (about 45 min on 2 cores)
    python3 housing.py --quick        a rough look
    python3 housing.py --redraw       tables and figure from saved results

Two questions. Homelessness: is it better to give people a home at once than to ask them to get
better first? And without any crisis: low income, a noisy, damp or crowded home, worse sleep,
worse health, less strength to earn. Does that slow loop matter, and does support that reacts to
crises see it?
"""
import argparse
import copy
import csv
import os
from multiprocessing import get_context

import numpy as np

import check
from calibrate import HOMES, REPAIRED, SEARCHED, TARGETS, fits, load, look_at
from coupling.homes import low_income
from coupling.people import SEEKING
from coupling.settings import Settings
from coupling.world import World
from run import rank_correlation
from third_way import FREE, PLANS

# what the housing numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "home after 2 years, staircase": (0.37, 0.25, 0.50,
        "homeless people with poor health, usual services: share stably housed after 24 months "
        "(Baxter et al. 2019, four trials in the USA and Canada)"),
    "home after 2 years, home first": (0.75, 0.65, 0.88, "the same with Housing First"),
    "more time in a home": (0.36, 0.25, 0.59,
        "share of the two years, difference: 261 days, 181 to 432 (the same)"),
    "better health": (0.07, -0.19, 0.33,
        "mental health after two years, difference in standard deviations; 0.00 for physical "
        "health (the same)"),
    "poor homes, low income": (0.52, 0.42, 0.62,
        "crowded, noisy or damp. Below 60% of the median income: crowded 47%, noisy 14%. "
        "Eurostat 2023-2024; how much they overlap is not known, so 47 to 57%"),
    "poor homes, others": (0.18, 0.11, 0.25,
        "above that income: crowded 11%, noisy 10%; damp 5% of everyone. So 11 to 24%"),
    "harm to health": (0.12, 0.03, 0.21,
        "difference after years in a poor home, in standard deviations: 0.03 when the same people "
        "are followed over time, 0.17 when people are compared (Pevalin et al. 2017, Great "
        "Britain, mental health)"),
}
FIRST = {k: EVIDENCE[k] for k in list(EVIDENCE)[:4]}         # from the trials
# searched between these (all new and uncertain)
# (stress_housing is not new: the trials showed that we had set it too high)
RANGES = {"climb": (0.01, 0.03),           # chance per month of a home for those who are unwell
          "home_first_speed": (0.035, 0.08),
          "stress_housing": (0.05, 0.40), "poor_home_low": (0.75, 1.0),
          "poor_home_other": (0.08, 0.20),
          "move_rate": (0.015, 0.035), "stress_poor_home": (0.0, 0.05),
          "tired_poor_home": (0.0, 0.05)}
EXTRA = list(EVIDENCE) + ["more in work", "harm to capacity", "low income"] + list(TARGETS)
HARMLESS = {"stress_poor_home": 0.0, "tired_poor_home": 0.0}
PEOPLE = 2000


def build(numbers, **more):
    return Settings("Swedish-like", **{"productivity": 2.0, "tax": 0.05, **REPAIRED, **numbers,
                                       **more})


def run_for(w, months):
    for _ in range(months):
        w.one_month()
    return w


# ---- the evidence, repeated inside the model -------------------------------------------------
def housing_first_trial(numbers, seed, n=3000, monthly=False):
    """One person in twenty is homeless, ill, out of work and without money. In one world they
    meet the staircase, in its twin they get Housing First. Two years."""
    w = run_for(World(build(numbers), n, seed), 48)
    chosen = np.random.default_rng(90_000 + seed).random(n) < 0.05
    w.homeless[chosen], w.employed[chosen] = True, False
    w.health[chosen] = np.minimum(w.health[chosen], 0.45)
    w.capacity[chosen] = np.minimum(w.capacity[chosen], 0.35)
    w.savings[chosen], w.rent_debt[chosen], w.path[chosen] = 0.0, 0, SEEKING
    w.jobless_months[chosen], w.months_worked[chosen] = 12, 0
    w.insurance_length[chosen], w.last_pay[chosen] = 0, 0.0
    first = copy.deepcopy(w)
    first.home_first = chosen.copy()
    seen = []
    for _ in range(24):
        w.one_month()
        first.one_month()
        seen.append([(~v.homeless[chosen]).mean() for v in (w, first)]
                    + [v.employed[chosen].mean() for v in (w, first)])
    seen = np.array(seen)
    if monthly:
        return seen[:, :2]
    sd = w.health[chosen].std()
    return {"home after 2 years, staircase": seen[-1, 0],
            "home after 2 years, home first": seen[-1, 1],
            "more time in a home": seen[:, 1].mean() - seen[:, 0].mean(),
            "better health": (first.health[chosen] - w.health[chosen]).mean() / max(sd, 1e-6),
            "more in work": seen[:, 3].mean() - seen[:, 2].mean()}


def poor_homes(numbers, seed, settle=120, months=36):
    """Who lives in a poor home, and what has it done to those who have for four years?"""
    w = run_for(World(build(numbers), PEOPLE, seed), settle)
    twin = run_for(World(build(numbers, **HARMLESS), PEOPLE, seed), settle)
    seen = []
    for _ in range(months):
        w.one_month()
        twin.one_month()
        low, poor = low_income(w), w.in_poor_home()
        long = w.poor_home_months >= 48
        seen.append([poor[low].mean(), poor[~low].mean(),
                     (twin.health - w.health)[long].mean() / w.health.std(),
                     (twin.capacity - w.capacity)[long].mean() / w.capacity.std(), low.mean()])
    return dict(zip(["poor homes, low income", "poor homes, others", "harm to health",
                     "harm to capacity", "low income"], np.mean(seen, axis=0)))


def try_numbers(job):
    """The trial first, as most combinations fail there; then the poor homes; then Sweden again."""
    numbers, seed = job
    found = housing_first_trial(numbers, seed)
    if all(fits(found, FIRST).values()):
        found.update(poor_homes(numbers, seed))
        if all(fits(found, EVIDENCE).values()):
            still = look_at({**numbers, **REPAIRED}, seed)
            found.update(still)
            found["fits"] = all(fits(still).values())
    return found


def in_parallel(function, work, jobs, chunk=4):
    with get_context("fork").Pool(jobs) as pool:
        return pool.map(function, work, chunksize=chunk)


def search(jobs, draws):
    """Several tries at the new numbers for each combination that already looks like Sweden."""
    r = np.random.default_rng(82)
    work = []
    for _ in range(draws + 1):
        for i, numbers in enumerate(load()):
            new = {k: r.uniform(low, high) for k, (low, high) in RANGES.items()}
            new["staircase"] = max(0.0, 1 - new.pop("climb") / numbers["rehouse"])
            if len(work) < len(load()):              # one round with the old stress, to compare
                new["stress_housing"] = numbers["stress_housing"]
            work.append(({**numbers, **new}, i))
    found = in_parallel(try_numbers, work, jobs, 8)
    keys = list(FIRST) + ["more in work"]
    trials = np.array([[f[k] for k in keys] for f in found])
    homes_fit = np.all([(trials[:, i] >= low) & (trials[:, i] <= high)
                        for i, (_, low, high, _) in enumerate(list(FIRST.values())[:3])], axis=0)
    good = [(w[0], f) for w, f in list(zip(work, found))[len(load()):] if f.get("fits")]
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(SEARCHED + HOMES + ["= " + k for k in EXTRA])
        for numbers, result in good:
            out.writerow([f"{numbers[k]:.5g}" for k in SEARCHED + HOMES]
                         + [f"{result[k]:.4g}" for k in EXTRA])
    looked = [f for f in found[len(load()):] if "harm to health" in f]
    counts = [len(work) - len(load()), len(looked), sum("unemployed" in f for f in looked),
              len(good)]
    with open(HEALTH, "w", newline="") as f:         # what a home did for health, where it fits
        out = csv.writer(f)
        out.writerow(["tries, as in the trials, poor homes too, still like Sweden"] + counts)
        for i in np.nonzero(homes_fit)[0]:
            out.writerow(["old" if i < len(load()) else "new", f"{trials[i, 3]:.4f}"])
    print("  tries, as in the trials, poor homes too, still like Sweden:", counts, flush=True)


# ---- twenty years ------------------------------------------------------------------------------
SOCIETIES = {
    "poor homes do no harm": HARMLESS,                       # the twin world we compare with
    "Swedish-like": {},
    "Housing First": {"home_first": True},
    "homes regardless of income": {"homes_for_all": True},
    "poor homes made good": {"mend_homes": 0.02},
    "Housing First + good homes": {"home_first": True, "mend_homes": 0.02},
    "getting well is safe": {"grace_months": 12},
    "job guarantee + own plans": {**PLANS, "grace_months": 12, "job_guarantee": True,
                                  "jg_for_unwell": False},
    "support without conditions": FREE,
}
STRONGER = (3, 10)                       # what if poor homes did this many times more harm?
MEASURES = ["unwell", "unwell, low pay", "unwell, high pay", "secure", "in work", "output",
            "support", "homeless", "poor homes, low income", "poor homes, others", "low income",
            "health", "capacity"]
YEARS = 20


def _society(job):
    """Twenty years. The averages are for the last five; health is also noted year by year."""
    numbers, seed, more = job
    w = World(build(numbers, **more), PEOPLE, seed)
    rank = np.argsort(np.argsort(w.wage)) / w.n
    low_pay, high_pay = rank < 1 / 3, rank >= 2 / 3
    seen, unwell, crisis = [], [], []
    for _ in range(12 * YEARS):
        w.one_month()
        ill, low, poor = w.unwell, low_income(w), w.in_poor_home()
        seen.append([ill.mean(), ill[low_pay].mean(), ill[high_pay].mean(), w.secure().mean(),
                     (w.employed | w.in_jg).mean(), w.output / w.n,
                     (w.support_cost + w.jg_cost) / max(w.output_value, 1e-9), w.homeless.mean(),
                     poor[low].mean() if low.any() else np.nan, poor[~low].mean(), low.mean(),
                     w.health.mean(), w.capacity.mean()])
        unwell.append(ill.copy())
        # what an authority could see: needs unmet, unpaid rent, or no home
        crisis.append((w.shortfall > w.line[:, 0]) | (w.rent_debt > 0) | w.homeless)
    seen = np.array(seen)
    yearly = seen.reshape(YEARS, 12, -1).mean(axis=1)
    return {"last": seen[-60:].mean(axis=0), "yearly": yearly[:, [0, 11, 12]],
            "output": seen[:, 5].sum(), "mended": w.mended / w.n,
            "unwell": np.array(unwell), "crisis": np.array(crisis)}


def compare(job):
    """All the societies with the same people and the same luck."""
    numbers, seed = job
    worlds = {name: _society((numbers, seed, more)) for name, more in SOCIETIES.items()}
    for k in STRONGER:
        worlds[f"{k} times"] = _society((numbers, seed, {n: k * numbers[n] for n in HARMLESS}))
    # people who are unwell because of a poor home: had they had a crisis in the last year?
    here, twin = worlds["Swedish-like"], worlds["poor homes do no harm"]
    extra = here["unwell"][-60:] & ~twin["unwell"][-60:]
    recent = np.array([here["crisis"][m - 11:m + 1].any(axis=0)
                       for m in range(12 * YEARS - 60, 12 * YEARS)])
    unseen = (extra & ~recent).sum() / max(1, extra.sum())
    all_unseen = (here["unwell"][-60:] & ~recent).sum() / max(1, here["unwell"][-60:].sum())
    return (np.array([v["last"] for v in worlds.values()]),
            np.array([v["yearly"] for v in worlds.values()]),
            np.array([[v["output"], v["mended"]] for v in worlds.values()]),
            np.array([unseen, all_unseen]))


def trial_by_month(job):
    """The Housing First trial again, month by month, for the figure."""
    return housing_first_trial(*job, monthly=True)


FITTING = "housing_numbers.csv"
HEALTH = "housing_trials.csv"
SAVED = "v082_scores.npz"


def fitting(most):
    """Combinations that fit everything, evenly picked from the file."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    rows = [rows[i] for i in np.unique(np.linspace(0, len(rows) - 1, most).astype(int))]
    return ([{k: float(r[k]) for k in SEARCHED + HOMES} for r in rows],
            np.array([[float(r["= " + k]) for k in EXTRA] for r in rows]))


def health_in_trials():
    """How many tries fitted what, and the change in health with the old and the new stress."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), HEALTH)) as f:
        first, *rows = csv.reader(f)
    return ([int(c) for c in first[1:]],
            *(np.array([float(x) for kind, x in rows if kind == k]) for k in ("old", "new")))


def run_all(a):
    if not a.keep_numbers and not a.quick:
        search(a.jobs, 9)
    sets, fit = fitting(12 if a.quick else a.combinations)
    work = [(numbers, i) for i, numbers in enumerate(sets)]
    last, yearly, totals, unseen = map(np.array, zip(*in_parallel(compare, work, a.jobs, 1)))
    trial = np.array(in_parallel(trial_by_month, work, a.jobs, 1))
    np.savez_compressed(SAVED, last=last, yearly=yearly, totals=totals, unseen=unseen, fit=fit,
                        trial=trial, numbers=[[s[k] for k in SEARCHED + HOMES] for s in sets])


def middle(x, scale=1.0, form="{:+.1f}"):
    lo, mid, hi = np.quantile(np.asarray(x) * scale, [0.05, 0.5, 0.95])
    return f"{form.format(mid)} ({form.format(lo)} to {form.format(hi)})"


def report(z, checks, out=print):
    names = list(SOCIETIES) + [f"{k} times" for k in STRONGER]
    last, k = z["last"], len(z["last"])

    def of(name, measure):
        return last[:, names.index(name), MEASURES.index(measure)]
    out(f"""Coupling model v0.8.2: does a home come first, and what does a poor one do over time?
{k} combinations of numbers that fit ten Swedish figures and the evidence on housing;
{PEOPLE} people, {YEARS} years. Simulated. Medians, with the middle 90% in brackets.
""")
    out("CHECKS")
    for line in checks:
        out(line)
    c, old, new = health_in_trials()
    out("\nTHE EVIDENCE, REPEATED IN THE MODEL")
    for i, (name, (found, low, high, source)) in enumerate(EVIDENCE.items()):
        out(f"  {name:<32}found {found:.2f}, accepted {low:g} to {high:g}; "
            f"model {middle(z['fit'][:, i], 1, '{:.2f}')}\n      {source}")
    for label, health in (("with the old stress of homelessness", old),
                          ("when it may be lower", new)):
        out(f"  Better health with a home, {label}: {middle(health, 1, '{:.2f}')} "
            f"standard deviations,\n      in {len(health)} tries that match the three results "
            "on homes. The trials found 0.07.")
    out(f"  {c[0]} tries; {c[1]} respond as in the trials, {c[2]} of them also have poor homes "
        f"as in Sweden, {c[3]} also\n  still match the ten Swedish figures.")
    out(f"  Not fitted: more of them in work with Housing First, "
        f"{middle(z['fit'][:, EXTRA.index('more in work')], 100)} percentage points.")

    out("\nTWENTY YEARS LATER (average of the last five)")
    columns = ["unwell", "unwell, low pay", "unwell, high pay", "secure", "in work", "output",
               "support", "homeless", "poor homes, low income", "poor homes, others"]
    heads = ["unwell", "low pay", "high pay", "secure", "in work", "output", "support",
             "homeless", "poor, low", "poor, oth"]
    out(f"  {'':<28}" + "".join(f"{h:>10}" for h in heads))
    for name in names:
        out(f"  {name:<28}" + "".join(
            f"{np.nanmedian(of(name, c)):>10{'.2f' if c == 'output' else '.1%'}}"
            for c in columns))
    out("  unwell = ill or exhausted (low, high pay: the third with the lowest and highest wages);"
        "\n  poor = noisy, damp or crowded home, among people with low incomes and others")

    base = "poor homes do no harm"
    out("\nTHE SLOW LOOP: WHAT POOR HOMES ADD (percentage points, same people and same luck)")
    for name in ["Swedish-like"] + [f"{k} times" for k in STRONGER]:
        out(f"  {name:<16}" + "; ".join(
            f"{m} {middle(of(name, m) - of(base, m), 100)}"
            for m in ("unwell", "unwell, low pay", "unwell, high pay")))
        out(f"  {'':<16}" + "; ".join(
            f"{m} {middle(of(name, m) - of(base, m), 100)}"
            for m in ("in work", "low income", "poor homes, others")))
        out(f"  {'':<16}output {middle(of(name, 'output') / of(base, 'output') - 1, 100)}%")
    extra = of("Swedish-like", "unwell") - of(base, "unwell")
    out(f"  Share of all who are unwell: {middle(extra / of('Swedish-like', 'unwell'), 100)}%")
    out(f"  Unwell because of a poor home, without any crisis in the last year: "
        f"{middle(z['unseen'][:, 0], 100, '{:.0f}')}%\n  All who are unwell, without any crisis: "
        f"{middle(z['unseen'][:, 1], 100, '{:.0f}')}%")
    gap = of("Swedish-like", "unwell, low pay") - of("Swedish-like", "unwell, high pay")
    gap0 = of(base, "unwell, low pay") - of(base, "unwell, high pay")
    out(f"  Difference in ill health between low and high pay: {middle(gap, 100)} points, "
        f"of which poor homes {middle(gap - gap0, 100)}")

    out("\nWHAT HELPS? Change from the Swedish-like society (percentage points)")
    for name in list(SOCIETIES)[2:]:
        out(f"  {name:<28}" + "; ".join(
            f"{m} {middle(of(name, m) - of('Swedish-like', m), 100, form)}"
            for m, form in (("unwell", "{:+.1f}"), ("homeless", "{:+.2f}"),
                            ("in work", "{:+.1f}"))))
    i, j = names.index("poor homes made good"), names.index("Swedish-like")
    gain = (z["totals"][:, i, 0] - z["totals"][:, j, 0]) / z["totals"][:, i, 1]
    out(f"  Output gained in 20 years per home made good: {middle(gain)} months of need")

    out("\nWHAT THE HARM DEPENDS ON (rank correlation with the ill health that poor homes add)")
    link = [rank_correlation(z["numbers"][:, i], extra) for i in range(z["numbers"].shape[1])]
    for i in np.argsort(-np.abs(link))[:6]:
        out(f"    {(SEARCHED + HOMES)[i]:<20}{link[i]:+.2f}")


def draw(z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, grey = "#257de0", "#b93c07", "#555555"
    names = list(SOCIETIES) + [f"{k} times" for k in STRONGER]
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(7.2, 6.2),
                                         gridspec_kw={"width_ratios": [1, 1.05]})

    # a: the trial, month by month
    months = np.arange(25)
    for arm, colour, label in ((1, blue, "Housing First"), (0, red, "get better first")):
        x = np.concatenate([np.zeros((len(z["trial"]), 1)), z["trial"][:, :, arm]], axis=1) * 100
        lo, mid, hi = np.quantile(x, [0.05, 0.5, 0.95], axis=0)
        a.fill_between(months, lo, hi, color=colour, alpha=0.15, lw=0)
        a.plot(months, mid, color=colour, lw=1.8)
        found = EVIDENCE[f"home after 2 years, {('staircase', 'home first')[arm]}"][0] * 100
        a.plot(24.9, found, "D", color=colour, mec="white", ms=6, clip_on=False, zorder=5)
        a.text(0.7 if arm else 13, 62 if arm else lo[13] - 9, label, color=colour, fontsize=8)
    a.set(xlim=(0, 25), ylim=(0, 100), xticks=[0, 6, 12, 18, 24], xlabel="months",
          ylabel="have a home (%)")
    a.text(26, 56, "found in\nreal trials", ha="left", va="center", fontsize=7.5, color=grey)
    a.set_title("a  A home at once, or later?")

    # b: does health improve?
    column = list(EVIDENCE).index("better health")
    rows = [("Found in real trials", 0.07, -0.19, 0.33, grey)]
    for label, x, colour in (("Our model, before", health_in_trials()[1], red),
                             ("Our model, corrected", z["fit"][:, column], blue)):
        lo, mid, hi = np.quantile(x, [0.05, 0.5, 0.95])
        rows.append((label, mid, lo, hi, colour))
    for y, (label, mid, lo, hi, colour) in enumerate(rows):
        b.plot([lo, hi], [y, y], color=colour, lw=2, alpha=0.5, solid_capstyle="round")
        b.plot(mid, y, "D" if y == 0 else "o", color=colour, ms=6)
        b.text(lo if y else 0.02, y - 0.2, f"{label}: {mid:.2f}", color=colour, va="bottom")
    b.axvline(0, color="#999999", lw=0.8, ls=":")
    b.set(yticks=[], ylim=(2.6, -0.6), xlabel="better health after two years with a home at once\n"
          "(standard deviations)")
    b.set_title("b  ... and does health follow?")

    # c: how the slow loop grows
    years = np.arange(1, YEARS + 1)
    base = z["yearly"][:, names.index("poor homes do no harm"), :, 0]
    for name, colour, label in (("Swedish-like", blue, "as the evidence suggests"),
                                ("3 times", "#e08a4f", "3 times as harmful"),
                                ("10 times", red, "10 times as harmful")):
        x = (z["yearly"][:, names.index(name), :, 0] - base) * 100
        lo, mid, hi = np.quantile(x, [0.25, 0.5, 0.75], axis=0)
        if name != "10 times":                   # its range would hide the rest
            c.fill_between(years, lo, hi, color=colour, alpha=0.18, lw=0)
        c.plot(years, mid, color=colour, lw=1.8, label=label)
    c.set(xlim=(1, YEARS), ylim=(0, 16), xticks=[1, 5, 10, 15, 20], xlabel="years",
          ylabel="more people unwell (percentage points)")
    c.legend(frameon=False, loc="upper left", reverse=True, bbox_to_anchor=(0.0, 1.0))
    c.set_title("c  What noisy, damp and crowded homes add")

    # d: what helps
    shown = list(SOCIETIES)[2:]
    j = names.index("Swedish-like")
    for y, name in enumerate(shown):
        x = (z["last"][:, names.index(name), 0] - z["last"][:, j, 0]) * 100
        lo, mid, hi = np.quantile(x, [0.25, 0.5, 0.75])
        d.plot([lo, hi], [y, y], color=blue, lw=2, alpha=0.4, solid_capstyle="round")
        d.plot(mid, y, "o", color=blue, ms=5.5)
    d.axvline(0, color="#999999", lw=0.8, ls=":")
    d.set(yticks=range(len(shown)), yticklabels=[n[0].upper() + n[1:] for n in shown],
          xlabel="unwell after 15-20 years, change from\nSwedish-like (percentage points)")
    d.invert_yaxis()
    d.set_title("d  What helps?")
    for axis in (a, b, c, d):
        axis.spines[["top", "right"]].set_visible(False)
    b.spines["left"].set_visible(False)
    fig.tight_layout(h_pad=2.2, w_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=200)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use housing_numbers.csv as it is, without a new search (saves 30 min)")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v082_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v082_housing.png")
