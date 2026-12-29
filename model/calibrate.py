"""Which versions of our invented numbers give a society that looks like Sweden, and where people
respond to money without conditions as they have done in real trials? (v0.8, trials v0.8.1)

    python3 calibrate.py            search, and save the ones that fit in swedish_numbers.csv
                                    (about 12 min on 2 cores)

We cannot measure most of the numbers in settings.py. But we can throw away the combinations
that give a "Swedish-like" society with ten times too many homeless people, or where almost
nobody finds a new job. What is left is not one right answer but many that cannot be ruled out.
"""
import argparse
import copy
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
    "on sick pay": (0.06, 0.02, 0.09,
                    "sick pay (2.7%) and sickness compensation (3.5%), share of working age, 2025 "
                    "(SCB); some of them have a job, which nobody on sick pay has here"),
}

# trials repeated inside the model: (what was found, lowest and highest we accept, source)
TRIALS = {
    "basic income for unemployed": (0.004, -0.03, 0.04,
        "Finland 2017: 2,000 unemployed people got 560 euros a month without conditions instead of "
        "the lowest benefit. Share of the first year in work, change (Verho et al. 2022)"),
    "extra money, hours": (-0.04, -0.09, 0.01,
        "working time, relative change: -4% with 1,000 dollars a month in two US states (Vivalt et "
        "al. 2024), about -4% per million kronor won in Swedish lotteries (Cesarini et al. 2017), "
        "no clear change with 1,200 euros a month in Germany (DIW 2025)"),
    "extra money, in work": (-0.03, -0.075, 0.01,
        "share in work, change: -4 points in the US trial, -2 per million kronor in the "
        "lotteries, none in Germany"),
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
        out = ~w.employed & (w.path == SEEKING) & ~w.on_sick_pay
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
            gap / max(spread, 1e-6), (w.on_sick_pay + w.absent * (w.s.absence_pay > 0)).mean(),
            (~w.employed).mean(),
            (w.support > 0)[out].mean(),
            w.support_cost / max(w.output_value, 1e-9), w.tax])

    def in_work_later(group):
        moved = sum((a & b).sum() for a, b in zip(group[:-3], employed[3:]))
        return moved / max(1, sum(a.sum() for a in group[:-3]))
    m = np.mean(seen, axis=0)
    return {"unemployed": m[0], "long-term": m[1], "find a job": in_work_later(unemployed),
            "find, long-term": in_work_later(lasting), "insured": m[2], "homeless": m[3],
            "in want": m[4], "no buffer": m[5], "health gap": m[6], "on sick pay": m[7],
            "without a job": m[8], "get support": m[9], "support cost": m[10], "tax": m[11],
            "inflation": average_inflation(np.array(prices))}


def repeat_trials(numbers, seed=0, n=5000, settle=60, **choices):
    """Give some people money without conditions and compare with a twin world where they get
    none. The Finnish trial: half of the unemployed without insurance, one year, half of basic
    need instead of the same support with conditions. The others: one adult in ten, three years,
    0.9 of basic need a month on top of everything else."""
    w = World(Settings("Swedish-like", **{"productivity": 2.0, "tax": 0.05, **numbers, **choices}),
              n, seed)
    for _ in range(settle):
        w.one_month()
    lot = np.random.default_rng(60_000 + seed).random(n)
    poor = ~w.employed & (w.path == SEEKING) & ~w.on_sick_pay & ~(w.insured & (w.support > 0))
    plain = copy.deepcopy(w)
    finland, cash = copy.deepcopy(w), copy.deepcopy(w)
    chosen_f, chosen_c = poor & (lot < 0.5), lot < 0.1
    finland.trial_pay = 0.5 * chosen_f
    cash.trial_pay, cash.trial_on_top = 0.9 * chosen_c, True
    work = {"plain": [], "finland": [], "cash": []}
    for month in range(36):
        for name, world in (("plain", plain), ("finland", finland), ("cash", cash)):
            if name == "finland" and month >= 12:
                continue
            world.one_month()
            work[name].append((world.employed.copy(), world.hours * world.employed))

    def mean(name, who, what, first, last):
        return np.mean([m[what][who].mean() for m in work[name][first:last]])
    jobs = [mean(k, chosen_c, 0, 0, 36) for k in ("cash", "plain")]
    hours = [mean(k, chosen_c, 1, 0, 36) for k in ("cash", "plain")]
    first_year = [mean(k, chosen_f, 0, 0, 12) for k in ("finland", "plain")] \
        if chosen_f.any() else [0, 0]
    return {"basic income for unemployed": first_year[0] - first_year[1],
            "extra money, hours": hours[0] / hours[1] - 1,
            "extra money, in work": jobs[0] - jobs[1]}


# Numbers we search more widely than half to double, or that belong to the Swedish-like rules
WIDER = {
    "leave_base": (0.004, 0.02), "job_search": (0.15, 0.7), "job_luck_spread": (0.0, 1.0),
    "evict_risk": (0.02, 0.5), "insured_share": (0.35, 0.9), "save_min": (0.03, 0.4),
    "save_span": (0.05, 0.6), "start_savings": (0.3, 2.0), "rehouse": (0.02, 0.2),
    "search_push": (0.0, 0.5),
    "time_cost": (0.15, 1.2), "calling_pull": (0.0, 1.5), "stress_misfit": (0.0, 0.5),
    "illness_lock": (0.0, 0.8)}
SHARES = {"save_min", "save_span", "owner_saving", "firm_payout", "wage_lag", "health_capacity",
          "shortfall_capacity", "housing_capacity", "commons_max", "supply_cut", "job_search",
          "expect_speed", "expect_anchor"}          # these cannot exceed 1
HOMES = ["staircase", "home_first_speed", "poor_home_low", "poor_home_other", "move_rate",
         "stress_poor_home", "tired_poor_home"]                      # searched in housing.py
JUDGING = ["calling_share", "stress_judged", "judge_noise", "judge_cost",
           "gives_on_path"]                                          # in who_decides.py
CARE = ["child_home", "kin_rate", "ill_need", "squeeze", "slack", "stress_double",
        "stress_worry", "career_cost", "preschool_cost",
        "elder_care_cost"]                                           # in unpaid_care.py
HEARTS = ["hand_over", "asks_for_help", "volunteers", "volunteer_hours", "hearts_take",
          "hearts_trust", "hearts_quality", "hearts_rate", "hearts_running"]   # care_currency.py
SICKNESS = ["absent_share", "ill_at_work", "leave_absent"]                     # sick_pay.py
NATURE = ["nature_now", "nature_room", "nature_quick", "nature_slow", "nature_tips",
          "nature_reach", "nature_work", "nature_need", "swap_work", "thrift", "weather",
          "misjudge", "official_watch", "neighbour_watch", "need_breaks"]         # living_nature.py
WHOLE = ["nature_leaks", "nature_heals"]
LEAVES = ["appetite_spread", "pay_pull", "signers_take", "results_pull", "overclaim",
          "measure_error", "leakage", "charge_response", "restore_gain"]     # paying_for_nature.py
SEEING = ["nature_shrinks", "rosy", "above_advice", "quota_filled", "gov_error", "recession_depth",
          "public_lock"]
TRUST = ["trust_level", "trust_return", "trust_let_down", "trust_lost_job", "trust_checked",
         "trust_refused", "trust_hard_times", "trust_spreads", "trust_scar", "stays_away",
         "trust_rules", "trust_betrayed", "found_out"]
CHANGE = ["change_errors", "change_learning", "change_scale", "relief", "relief_reach",
          "relief_calms"]
TOGETHER = ["shared_costs", "worry_shared", "trouble_parts"]                 # living_together.py
ALIKE = ["partners_alike", "same_luck", "weak_part"]                         # like_finds_like.py
GROWING = ["child_cost", "follows_parents", "childhood_pay", "childhood_health",
           "first_hurts_most", "hard_when_short", "hard_no_home", "hard_parents_ill",
           "hard_poor_home", "early_years", "preschool_helps"]                      # growing_up.py
OWNING = ["place_rent", "home_yield", "rent_follows", "usual_income", "mortgage_rate", "loan_rate",
          "credit_limit", "garnish", "down_payment", "rate_power",
          "would_own", "buy_rate", "stress_debt"]                          # owning.py
MOVING = ["owners_move", "land_locks"]                        # a_kinder_land_tax.py
COMPANIES = ["machines_add", "invest_share", "wear", "invest_swing", "invest_rate", "share_yield",
             "share_spread", "share_turnover", "price_down",
             "jobs_follow", "jobs_return", "workers_keep"]   # slumps.py
SEARCHED = [k for k in NUMBERS
            if k not in ["productivity"] + HOMES + JUDGING + CARE + HEARTS + SICKNESS
            + NATURE + LEAVES + WHOLE + SEEING + TRUST + CHANGE + TOGETHER + ALIKE + GROWING
            + OWNING + MOVING + COMPANIES] \
    + ["rehouse", "search_push"]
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


def fits(result, targets=TARGETS):
    return {k: low <= result[k] <= high for k, (_, low, high, _) in targets.items()}


def _one(job):
    numbers, seed = job
    return look_at({**numbers, **REPAIRED}, seed)


def _trials(job):
    numbers, seed = job
    return repeat_trials({**numbers, **REPAIRED}, seed)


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
    looks = [r for r in results + more if all(fits(r).values())]
    # and of those, the ones where people respond to money as in the trials
    with get_context("fork").Pool(a.jobs) as pool:
        trials = pool.map(_trials, [(s, i) for i, s in enumerate(to_numbers(good))], chunksize=4)
    passed = np.array([all(fits(t, TRIALS).values()) for t in trials])
    print(f"\ntrials: {passed.sum()} of {len(good)} also respond as in the real trials")
    for k in TRIALS:
        lo, mid, hi = np.quantile([t[k] for t in trials], [0.05, 0.5, 0.95])
        print(f"  {k:<30}{np.mean([fits(t, TRIALS)[k] for t in trials]):>5.0%} fit; "
              f"model {mid:+.3f} ({lo:+.3f} to {hi:+.3f}), found {TRIALS[k][0]:+.3f}")
    both = [{**r, **t} for r, t in zip(looks, trials)]
    save([s for s, o in zip(to_numbers(good), passed) if o],
         [r for r, o in zip(both, passed) if o], "swedish_numbers.csv")
    np.savez_compressed("trials.npz", place=good, passed=passed,
                        trials=np.array([list(t.values()) for t in trials]))
    np.savez_compressed("calibration_all.npz", place=np.concatenate([place, candidates]),
                        results=np.array([list(r.values()) for r in results + more]))
