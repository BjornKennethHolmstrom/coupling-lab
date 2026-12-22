"""Which versions of our invented numbers give a society that looks like Sweden? (v0.8)

    python3 calibrate.py            search, and save the ones that fit in swedish_numbers.csv
                                    (about 10 min on 2 cores)

We cannot measure most of the numbers in settings.py. But we can throw away the combinations
that give a "Swedish-like" society with ten times too many homeless people, or where almost
nobody finds a new job. What is left is not one right answer but many that cannot be ruled out.
"""
import argparse
import csv
import os
from multiprocessing import get_context

import numpy as np

from coupling.measure import average_inflation
from coupling.people import SEEKING
from coupling.settings import NUMBERS, Settings
from coupling.world import World

# what we compare: (figure for Sweden, lowest and highest we accept, where it comes from)
TARGETS = {
    "unemployed": (0.088, 0.06, 0.12,
                   "share of the labour force, 15-74 years, 2025 (SCB, AKU)"),
    "long-term": (0.40, 0.28, 0.62,
                  "of them out of work 27 weeks or more: 36%, or 44% at 20-65, 2025 (SCB, AKU); "
                  "higher accepted, as nobody here leaves for studies or a pension"),
    "find a job": (0.281, 0.21, 0.35,
                   "unemployed people in work one quarter later, 2021-2025 (SCB, AKU)"),
    "find, long-term": (0.153, 0.08, 0.23,
                        "the same for the long-term unemployed (SCB, AKU)"),
    "insured": (0.46, 0.33, 0.60,
                "unemployed with unemployment benefit or activity support: 46% at 20-65, 37% at "
                "15-74, 2025 (SCB, AKU)"),
    "homeless": (0.003, 0.0005, 0.009,
                 "just over 27,000 adults in 2023, a minimum (Socialstyrelsen)"),
    "in want": (0.04, 0.01, 0.08,
                "severe material and social deprivation, 2025 (SCB, ULF)"),
    "no buffer": (0.20, 0.10, 0.32,
                  "could not pay an unexpected 13,000 kr within a month, 2023 (SCB, ULF)"),
    "health gap": (0.51, 0.25, 0.85,
                   "mental health, unemployed and employed, in standard deviations (Paul & "
                   "Moser 2009, many countries)"),
}


def look_at(numbers, seed=0, n=2000, settle=60, months=36, society="Swedish-like", **choices):
    """Let the society settle for five years, then watch it for three."""
    w = World(Settings(society, **{"productivity": 2.0, "tax": 0.05, **numbers, **choices}),
              n, seed)
    for _ in range(settle):
        w.one_month()
    seen, prices = [], [w.price]
    unemployed, lasting, employed = [], [], []
    for _ in range(months + 3):
        w.one_month()
        out = ~w.employed & (w.path == SEEKING)
        unemployed.append(out)
        lasting.append(out & (w.jobless_months > 6))
        employed.append(w.employed.copy())
        prices.append(w.price)
        spread = np.sqrt((w.health[w.employed].var() + w.health[out].var()) / 2) if out.any() else 1
        gap = (w.health[w.employed].mean() - w.health[out].mean()) if out.sum() > 5 else 0.0
        seen.append([
            out.sum() / max(1, (w.employed | out).sum()), lasting[-1].sum() / max(1, out.sum()),
            (out & (w.insurance_used > 0) & (w.insurance_length > 0) & w.insured).sum()
            / max(1, out.sum()),
            w.homeless.mean(), (w.shortfall > w.line[:, 0]).mean(), (w.savings < w.price).mean(),
            gap / max(spread, 1e-6), (~w.employed).mean(), (w.support > 0)[out].mean(),
            w.support_cost / max(w.output_value, 1e-9), w.tax])

    def in_work_later(group):
        moved = sum((a & b).sum() for a, b in zip(group[:-3], employed[3:]))
        return moved / max(1, sum(a.sum() for a in group[:-3]))
    m = np.mean(seen, axis=0)
    return {"unemployed": m[0], "long-term": m[1], "find a job": in_work_later(unemployed),
            "find, long-term": in_work_later(lasting), "insured": m[2], "homeless": m[3],
            "in want": m[4], "no buffer": m[5], "health gap": m[6], "without a job": m[7],
            "get support": m[8], "support cost": m[9], "tax": m[10],
            "inflation": average_inflation(np.array(prices))}


# Numbers we search more widely than half to double, or that belong to the Swedish-like rules
WIDER = {
    "leave_base": (0.004, 0.02), "job_search": (0.15, 0.7), "job_luck_spread": (0.0, 1.0),
    "evict_risk": (0.02, 0.5), "insured_share": (0.35, 0.9), "save_min": (0.03, 0.4),
    "save_span": (0.05, 0.6), "start_savings": (0.3, 2.0), "rehouse": (0.02, 0.2),
    "search_push": (0.0, 0.5)}
SHARES = {"save_min", "save_span", "owner_saving", "firm_payout", "wage_lag", "health_capacity",
          "shortfall_capacity", "housing_capacity", "commons_max", "supply_cut", "job_search",
          "expect_speed", "expect_anchor"}          # these cannot exceed 1
SEARCHED = [k for k in NUMBERS if k != "productivity"] + ["rehouse", "search_push"]
REPAIRED = {"health_wears_slower": True}


def draw_places(count, seed=8):
    """Points spread evenly over the whole search range (a Latin hypercube), from 0 to 1."""
    r = np.random.default_rng(seed)
    return np.stack([(r.permutation(count) + r.random(count)) / count for _ in SEARCHED], 1)


def to_numbers(place):
    sets = []
    for row in place:
        numbers = {}
        for name, x in zip(SEARCHED, row):
            if name in WIDER:
                low, high = WIDER[name]
                numbers[name] = low + x * (high - low) if low == 0 else low * (high / low) ** x
            else:
                numbers[name] = NUMBERS[name][0] * 2 ** (2 * x - 1)
            if name in SHARES:
                numbers[name] = min(1.0, numbers[name])
        sets.append(numbers)
    return sets


def fits(result):
    return {k: low <= result[k] <= high for k, (_, low, high, _) in TARGETS.items()}


def _one(job):
    numbers, seed = job
    return look_at({**numbers, **REPAIRED}, seed)


def simulate(place, jobs, first_seed=0):
    work = [(s, first_seed + i) for i, s in enumerate(to_numbers(place))]
    with get_context("fork").Pool(jobs) as pool:
        return pool.map(_one, work, chunksize=8)


def guess(place, results):
    """Learn from the simulated points a quick guess of what other points would give:
    a smooth curve in every number, and products of the twelve that matter most."""
    y = np.array([[r[k] for k in TARGETS] for r in results])
    small = np.array([low for _, low, _, _ in TARGETS.values()])
    y = np.log(np.maximum(y, small / 5))
    x = 2 * place - 1
    links = np.abs(np.corrcoef(x.T, y.T)[:x.shape[1], x.shape[1]:]).max(axis=1)
    top = np.argsort(-links)[:12]

    def terms(p):
        q = 2 * p - 1
        pairs = [q[:, i] * q[:, j] for n, i in enumerate(top) for j in top[n + 1:]]
        return np.column_stack([np.ones(len(q)), q, q ** 2] + pairs)
    weights = np.linalg.lstsq(terms(place), y, rcond=None)[0]
    limits = np.log([[max(low, s / 5), high] for (_, low, high, _), s
                     in zip(TARGETS.values(), small)])

    def promising(p):
        g = terms(p) @ weights
        return ((g > limits[:, 0]) & (g < limits[:, 1])).all(axis=1)
    return promising


def save(sets, results, path):
    with open(path, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(SEARCHED + ["= " + k for k in results[0]])
        for numbers, result in zip(sets, results):
            out.writerow([f"{numbers[k]:.5g}" for k in SEARCHED]
                         + [f"{v:.4g}" for v in result.values()])


def load(best_first=False):
    """The saved combinations, as a list of dictionaries of numbers."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "swedish_numbers.csv")) as f:
        rows = list(csv.DictReader(f))
    if best_first:
        def distance(row):                  # of the nine figures from the Swedish ones
            return sum(abs(np.log(max(float(row["= " + k]), 1e-4) / v[0]))
                       for k, v in TARGETS.items())
        rows.sort(key=distance)
    return [{k: float(row[k]) for k in SEARCHED} for row in rows]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--samples", type=int, default=6000)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    a = p.parse_args()
    # first anywhere, then where the first round suggests that the figures fit
    place = draw_places(a.samples)
    results = simulate(place, a.jobs)
    print(f"round 1: {sum(all(fits(r).values()) for r in results)} of {len(results)} "
          "combinations fit all the figures", flush=True)
    promising = guess(place, results)
    candidates = draw_places(400_000, seed=9)
    candidates = candidates[promising(candidates)][:a.samples // 3]
    more = simulate(candidates, a.jobs, first_seed=a.samples)
    ok = np.array([all(fits(r).values()) for r in more])
    print(f"round 2: {ok.sum()} of {len(more)}\n")
    for k in TARGETS:
        print(f"  {k:<18}{np.mean([fits(r)[k] for r in results]):>6.0%} fit this one in round 1")
    good = np.concatenate([place[[all(fits(r).values()) for r in results]], candidates[ok]])
    save(to_numbers(good), [r for r in results + more if all(fits(r).values())],
         "swedish_numbers.csv")
    np.savez_compressed("calibration_all.npz", place=np.concatenate([place, candidates]),
                        results=np.array([list(r.values()) for r in results + more]))
