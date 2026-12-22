"""
Structural Coupling and Vulnerability — pilot model v0.2.1  (ICA-01, measurement)

A measurement release: no new social mechanisms beyond v0.2, but better ways
of seeing what the model does. See DESIGN_LOG.md for every assumption.

New in v0.2.1
1. HUMAN CONDITIONS next to RESILIENCE. Every twin run also reports absolute
   deprivation in the undisturbed twin, so a system cannot look resilient
   merely because people have little left to lose.
2. TWO SHOCK STANDARDS.
   - event:     realistic events (job loss, eviction, illness, bereavement).
                Measures exposure (does the event become deprivation?) plus spread.
   - threshold: the entry domain is pushed just below its deprivation threshold
                at the first observed month. Every matrix row then means the same
                thing: what follows from one life domain falling into deprivation.
                Measures coupling alone.
3. HOUSING ALLOWANCE CHANNEL ABLATION. A real allowance is fungible money, so
   its effect is decomposed (as a model experiment, not a policy):
   - housing channel only: the allowance pays the landlord and prevents arrears,
     but does not ease the household's other shortfall;
   - income channel only: the household gets the cash, but rent arrears are
     judged as if no allowance existed.
4. RAPID REHOUSING as a rule (rehousing chance 3% -> 50% per month).
5. VOLUNTARY EMPLOYMENT SUPPORT: the job-finding boost given to all benefit
   recipients without any compliance requirement, to test whether the
   legitimate aim of conditionality needs conditionality.
6. STATISTICS: 10 seeds by default, paired differences (same people, same
   random numbers) with t-based 95% confidence intervals. Signed spillovers.
7. INITIAL-STATE SENSITIVITY: lower/higher savings and a more fragile population.
8. Parallel execution (--jobs), defaults to all cores.

Usage
    python3 structural_coupling_v021.py               # everything, ~1-2 min on 2 cores
    python3 structural_coupling_v021.py --quick       # n=2000, 4 seeds
    python3 structural_coupling_v021.py --rules       # print rule sets
Results go to v021_results.txt and two figures. Synthetic parameters: results
describe the model, not any real society.
"""

from __future__ import annotations

import argparse
import copy
import os
import sys
from dataclasses import dataclass
from itertools import combinations
from multiprocessing import get_context
from typing import Callable, Optional

import numpy as np

NEED, RENT = 1.0, 0.35
KIN_SIZE, KIN_PER_REGION = 4, 25
DOMAINS = ["income", "housing", "health", "capacity"]
D = len(DOMAINS)
Mask = np.ndarray


# ---------------------------------------------------------------------------
# Rules (ADICO)
# ---------------------------------------------------------------------------
@dataclass
class Rule:
    name: str
    attribute: str
    deontic: str
    aim: str
    condition_text: str
    or_else_text: str
    target: Callable[["World"], Mask]
    condition: Callable[["World"], Mask]
    effect: Callable[["World", Mask], None]
    or_else: Optional[Callable[["World", Mask], None]] = None

    def apply(self, w: "World") -> None:
        t = self.target(w)
        if not t.any():
            return
        c = self.condition(w)
        if (t & c).any():
            self.effect(w, t & c)
        if self.or_else is not None and (t & ~c).any():
            self.or_else(w, t & ~c)

    def __str__(self) -> str:
        return (f"[{self.name}] {self.attribute} {self.deontic} {self.aim}, "
                f"if {self.condition_text}; or else {self.or_else_text}.")


ALL = lambda w: np.ones(w.n, bool)  # noqa: E731


def jobseeker_rule(f: dict) -> Rule:
    lvl, wait, lim = f["benefit_level"], f["wait"], f["asset_limit"]
    req, sanc, sm = f["compliance_required"], f["sanctions"], f["sanction_months"]
    support = f["voluntary_support"]

    def eff(w: "World", m: Mask) -> None:
        w.claim[m] += lvl
        if req or support:
            w.activated[m] = True

    if req and sanc:
        or_else = lambda w, m: w.sanction.__setitem__(m, sm)  # noqa: E731
        oe = f"benefit is withdrawn for {sm} months"
    elif req:
        or_else, oe = None, "no payment that month"
    else:
        or_else, oe = None, "—"
    who = "Unemployed people"
    if np.isfinite(lim):
        who += f" with savings below {lim:g} months"
    if wait > 0:
        who += f", after a {wait}-month wait"
    aim = f"receive {lvl:.0%} of need"
    if support:
        aim += " and voluntary job-search support"
    return Rule("Jobseeker allowance", who + ", not under sanction", "may", aim,
                "they comply with job-search requirements" if req else "always", oe,
                target=lambda w: (~w.employed) & (w.spell > wait)
                & (w.savings < lim) & (w.sanction == 0),
                condition=(lambda w: w.complied) if req else ALL,
                effect=eff, or_else=or_else)


def income_floor_rule(level: float) -> Rule:
    def eff(w, m):
        w.claim[m] += np.maximum(0, level - w.earn[m])
    return Rule("Income floor", "Every resident", "may",
                f"have income topped up to {level:.0%} of need", "always", "—",
                ALL, ALL, eff)


def housing_allowance_rule(mode: str) -> Rule:
    def eff(w, m):
        gap = np.maximum(0, NEED - w.earn - w.claim)
        amt = np.where(m, np.minimum(RENT, gap), 0.0)
        w.ha += amt
        if mode == "housing_channel":
            w.direct += amt          # paid to the landlord, not to the household
        else:
            w.claim += amt
    label = {"full": "Housing allowance",
             "housing_channel": "Housing allowance [housing channel only]",
             "income_channel": "Housing allowance [income channel only]"}[mode]
    return Rule(label, "Every resident", "may",
                "have rent covered up to the remaining shortfall",
                "income is below need", "—", ALL,
                lambda w: w.earn + w.claim < NEED, eff)


def minimal_assistance_rule(level: float, lim: float = 0.5) -> Rule:
    def eff(w, m):
        w.claim[m] += level
    return Rule("Minimal assistance",
                f"Unemployed people with savings below {lim:g} months", "may",
                f"receive {level:.0%} of need", "always", "—",
                lambda w: (~w.employed) & (w.savings < lim), ALL, eff)


def kin_rule(give_share=0.6, savings_share=0.2, care_cost=0.5) -> Rule:
    def eff(w: "World", m: Mask) -> None:
        gap = np.maximum(0, NEED - w.earn - w.claim)
        surplus = np.maximum(0, w.earn + w.claim - NEED)
        can_give = np.where(gap > 0, 0, give_share * surplus + savings_share * w.savings)
        pool = np.bincount(w.kin, can_give, minlength=w.n_kin)
        need_k = np.bincount(w.kin, gap, minlength=w.n_kin)
        cov = np.minimum(pool, need_k)
        rf = np.divide(cov, need_k, out=np.zeros_like(cov), where=need_k > 0)
        gf = np.divide(cov, pool, out=np.zeros_like(cov), where=pool > 0)
        received, given = gap * rf[w.kin], can_give * gf[w.kin]
        from_income = np.minimum(given, give_share * surplus)
        w.savings -= given - from_income
        w.kin_in += received
        w.kin_out += from_income
        w.kin_step += given
        w.care_step += care_cost * given
    return Rule("Kin obligation", "Members of a kin group", "must",
                "share surplus with members in shortfall", "they have surplus",
                "the shortfall stays unmet", ALL, ALL, eff)


def rent_rule(evict_after: float) -> Rule:
    def pay(w, m):
        w.arrears[m] = np.maximum(0, w.arrears[m] - 1)

    def default(w, m):
        w.arrears[m] += 1
        if np.isfinite(evict_after):
            ev = m & (w.arrears >= evict_after)
            w.evicted |= ev
            w.arrears[ev] = 0
    oe = (f"arrears accrue; eviction after {evict_after:g} months"
          if np.isfinite(evict_after) else "arrears accrue; no eviction into homelessness")
    return Rule("Rent obligation", "Housed tenants", "must", "pay rent",
                "the household's shortfall leaves rent payable", oe,
                lambda w: ~w.evicted, lambda w: w.rent_gap() <= 0.2, pay, default)


def health_rule(universal: bool) -> Rule:
    def eff(w, m):
        w.care_access[m] = True
    return Rule("Health care", "Every resident", "may", "receive health care",
                "always" if universal else "they are employed (insurance through work)",
                "—" if universal else "slower recovery of health", ALL,
                ALL if universal else (lambda w: w.employed), eff)


# ---------------------------------------------------------------------------
# Configurations
# ---------------------------------------------------------------------------
CONDITIONAL = dict(
    benefit_level=0.65, wait=1, asset_limit=1.0, compliance_required=True,
    sanctions=True, sanction_months=3, activation_boost=1.0, voluntary_support=False,
    income_floor=0.0, housing_allowance="none", evict_after=2.0,
    universal_health=False, minimal_assistance=0.0, kin_obligation=False,
    fiscal_capacity=0.30, rehouse_base=0.03)

BASE_CONFIGS = {
    "Conditional": CONDITIONAL,
    "Universal": {**CONDITIONAL, "benefit_level": 0.0, "income_floor": 0.60,
                  "housing_allowance": "full", "evict_after": np.inf,
                  "universal_health": True, "rehouse_base": 0.5},
    "Family": {**CONDITIONAL, "benefit_level": 0.0, "minimal_assistance": 0.30,
               "kin_obligation": True, "evict_after": 4.0, "universal_health": True},
}

POP_DEFAULT = dict(savings_scale=1.0, fragility=0.0)


class Config:
    def __init__(self, name: str, features: dict):
        self.name, self.f = name, features
        f = features
        self.transfer: list[Rule] = []
        if f["benefit_level"] > 0:
            self.transfer.append(jobseeker_rule(f))
        if f["minimal_assistance"] > 0:
            self.transfer.append(minimal_assistance_rule(f["minimal_assistance"]))
        if f["income_floor"] > 0:
            self.transfer.append(income_floor_rule(f["income_floor"]))
        if f["housing_allowance"] != "none":
            self.transfer.append(housing_allowance_rule(f["housing_allowance"]))
        self.informal = [kin_rule()] if f["kin_obligation"] else []
        self.housing = [rent_rule(f["evict_after"])]
        self.health = [health_rule(f["universal_health"])]

    def rules(self) -> list[Rule]:
        return self.transfer + self.informal + self.housing + self.health


# ---------------------------------------------------------------------------
# World
# ---------------------------------------------------------------------------
class World:
    def __init__(self, n: int, cfg: Config, rng: np.random.Generator, pop: dict):
        self.n, self.cfg, self.rng = n, cfg, rng
        idx = np.arange(n)
        self.kin = idx // KIN_SIZE
        self.region = self.kin // KIN_PER_REGION
        self.n_kin = int(self.kin.max()) + 1
        fr = pop["fragility"]
        # same draws for every configuration: the same people in every world
        self.wage = 1.0 + rng.lognormal(np.log(0.30), 0.5, n)
        self.h0 = np.clip(rng.beta(12, 2, n) - fr, 0.45, 1.0)
        self.c0 = np.clip(rng.beta(12, 2, n) - fr, 0.45, 1.0)
        self.save_rate = rng.uniform(0.2, 0.5, n)
        self.savings = rng.exponential(1.0, n) * pop["savings_scale"]
        self.thr = np.stack([0.10 + rng.normal(0, 0.02, n),
                             0.50 + rng.normal(0, 0.03, n),
                             0.60 + rng.normal(0, 0.03, n),
                             0.50 + rng.normal(0, 0.03, n)], axis=1)
        self.employed = np.ones(n, bool)
        self.health, self.cap = self.h0.copy(), self.c0.copy()
        self.house = np.ones(n)
        self.arrears = np.zeros(n, int)
        self.evicted = np.zeros(n, bool)
        self.sanction = np.zeros(n, int)
        self.spell = np.zeros(n, int)
        self.demand = np.ones(n)
        self.activated = np.zeros(n, bool)
        self.complied = np.ones(n, bool)
        self.care_access = np.ones(n, bool)
        z = lambda: np.zeros(n)  # noqa: E731
        self.earn, self.claim, self.unmet, self.expense = z(), z(), z(), z()
        self.ha, self.direct, self.unmet_no_ha = z(), z(), z()
        self.kin_in, self.kin_out, self.kin_step, self.care_step = z(), z(), z(), z()
        self.state_cost = 0.0

    def rent_gap(self) -> np.ndarray:
        mode = self.cfg.f["housing_allowance"]
        if mode == "income_channel":           # judge rent as if no allowance existed
            return self.unmet_no_ha
        if mode == "housing_channel":          # landlord already paid this much
            return np.maximum(0, self.unmet - self.direct)
        return self.unmet

    def deprived(self) -> np.ndarray:
        vals = np.stack([-self.unmet, self.house, self.health, self.cap], axis=1)
        return vals < self.thr * np.array([-1, 1, 1, 1])

    def step(self) -> None:
        n, f, cfg = self.n, self.cfg.f, self.cfg
        u_sep, u_find, u_comp, u_house = (self.rng.random(n) for _ in range(4))

        # 1. labour market
        p_sep = (0.003 + 0.25 * np.clip(0.6 - self.health, 0, None)
                 + 0.20 * np.clip(0.5 - self.cap, 0, None) + 0.03 * self.evicted)
        boost = np.where(self.activated, f["activation_boost"], 1.0)
        p_find = np.clip(0.25 * self.cap * self.health * self.demand * boost, 0, 1)
        sep = self.employed & (u_sep < p_sep)
        found = (~self.employed) & (u_find < p_find)
        self.employed = (self.employed & ~sep) | found
        self.spell = np.where(self.employed, 0, self.spell + 1)
        self.sanction = np.maximum(0, self.sanction - 1)
        self.demand = np.minimum(1.0, self.demand + 0.04)
        self.complied = u_comp < 1 / (1 + np.exp(-12 * (self.cap - 0.5)))
        self.activated[:] = False

        # 2. formal transfers, rationed by the state budget
        self.earn = self.wage * self.employed
        self.claim = np.zeros(n)
        self.ha[:] = 0
        self.direct[:] = 0
        for r in cfg.transfer:
            r.apply(self)
        total = self.claim.sum() + self.direct.sum()
        budget = f["fiscal_capacity"] * n * NEED
        if total > budget:
            s = budget / total
            self.claim *= s
            self.direct *= s
            self.ha *= s
        self.state_cost = self.claim.sum() + self.direct.sum()

        # 3. informal transfers (after rationing)
        for a in (self.kin_in, self.kin_out, self.kin_step, self.care_step):
            a[:] = 0
        for r in cfg.informal:
            r.apply(self)

        # 4. household budget (expense = one-off cost used by threshold shocks)
        gap = NEED - (self.earn + self.claim + self.kin_in - self.kin_out) + self.expense
        self.expense[:] = 0
        # counterfactual shortfall this month had no housing allowance been paid
        # (same savings), used only by the income-channel ablation
        self.unmet_no_ha = np.clip(gap + self.ha - self.savings, 0, None)
        draw = np.minimum(np.clip(gap, 0, None), self.savings)
        self.savings += self.save_rate * np.clip(-gap, 0, None) - draw
        self.unmet = np.clip(gap - draw, 0, None)

        # 5. housing
        for r in cfg.housing:
            r.apply(self)
        rehouse = self.evicted & (u_house < f["rehouse_base"] + 0.12 * self.employed)
        self.evicted &= ~rehouse
        self.house = np.where(self.evicted, 0.15, np.clip(1 - 0.2 * self.arrears, 0.2, 1))

        # 6. health
        self.care_access[:] = False
        for r in cfg.health:
            r.apply(self)
        stress = (0.6 * np.minimum(self.unmet, 1) + 0.5 * (1 - self.house)
                  + 0.2 * (self.sanction > 0) + 0.1 * (~self.employed)
                  + 0.5 * self.care_step)
        r_h = np.where(self.care_access, 0.08, 0.02)
        self.health = np.clip(self.health + r_h * (self.h0 - self.health) - 0.06 * stress, 0, 1)

        # 7. capacity
        target = (self.c0 * (0.4 + 0.6 * self.health) * (1 - 0.5 * np.minimum(self.unmet, 1))
                  * (0.5 + 0.5 * self.house) - 0.6 * self.care_step)
        self.cap = np.clip(self.cap + 0.25 * (target - self.cap), 0, 1)


# ---------------------------------------------------------------------------
# Disturbances
# ---------------------------------------------------------------------------
def choose_shocked(w: World, kind: str, rng) -> Mask:
    if kind == "idiosyncratic":
        return rng.random(w.n) < 0.05
    hit = np.zeros(w.n, bool)
    for r in rng.permutation(int(w.region.max()) + 1):
        if hit.mean() >= 0.40:
            break
        hit |= (w.region == r) & (rng.random(w.n) < 0.8)
    return hit


def perturb_event(w: World, S: Mask, entry: str, kind: str) -> None:
    if entry == "income":                       # job loss
        w.employed[S] = False
        if kind == "correlated":
            w.demand[np.isin(w.region, np.unique(w.region[S]))] = 0.4
    elif entry == "housing":                    # loss of tenancy
        w.evicted[S] = True
        w.arrears[S] = 0
        w.house[S] = 0.15
    elif entry == "health":                     # illness
        w.health[S] = np.clip(w.health[S] - 0.35, 0, 1)
    elif entry == "capacity":                   # bereavement, burnout
        w.cap[S] = np.clip(w.cap[S] - 0.35, 0, 1)


def perturb_threshold(w: World, S: Mask, entry: str) -> None:
    """Push the entry domain just below its threshold at the next observed month."""
    if entry == "income":
        # a one-off cost that exhausts savings and leaves unmet need just above threshold
        surplus = w.earn + w.claim + w.kin_in - w.kin_out - NEED
        w.expense[S] = (np.maximum(0, surplus) + w.savings + w.thr[:, 0] + 0.05)[S]
    elif entry == "housing":
        # enough rent arrears that security stays below threshold after one payment
        k = np.floor((1 - w.thr[:, 1]) / 0.2).astype(int) + 2
        w.arrears[S] = np.maximum(w.arrears[S], k[S])
    elif entry == "health":
        r = 0.08                                # fastest recovery rate in the model
        v = (w.thr[:, 2] - 0.03 - r * w.h0) / (1 - r)
        w.health[S] = np.clip(np.minimum(w.health, v), 0, 1)[S]
    elif entry == "capacity":
        tgt = w.c0 * (0.4 + 0.6 * w.health) * (0.5 + 0.5 * w.house)
        v = (w.thr[:, 3] - 0.03 - 0.25 * tgt) / 0.75
        w.cap[S] = np.clip(np.minimum(w.cap, v), 0, 1)[S]


# ---------------------------------------------------------------------------
# Twin runs
# ---------------------------------------------------------------------------
class Tracker:
    def __init__(self, n: int):
        self.dep = np.zeros((n, D))
        self.unmet = np.zeros(n)
        self.state = self.kin = self.care = 0.0
        self.last = np.zeros((n, D), bool)

    def record(self, w: World) -> None:
        self.last = w.deprived()
        self.dep += self.last
        self.unmet += w.unmet
        self.state += w.state_cost
        self.kin += w.kin_step.sum()
        self.care += w.care_step.sum()


def twin(features: dict, pop: dict, entry: str, kind: str, mode: str,
         n: int, seed: int, horizon: int = 60, burn_in: int = 24) -> dict:
    w = World(n, Config("x", features), np.random.default_rng(seed), pop)
    for _ in range(burn_in):
        w.step()
    S = choose_shocked(w, kind, np.random.default_rng(10_000 + seed))
    base = copy.deepcopy(w)
    if mode == "event":
        perturb_event(w, S, entry, kind)
    else:
        perturb_threshold(w, S, entry)
    tb, ts = Tracker(n), Tracker(n)
    ei = DOMAINS.index(entry)
    for t in range(horizon):
        base.step()
        w.step()
        tb.record(base)
        ts.record(w)
        if t == 0:
            entry_dep_m1 = ts.last[S, ei].mean()
    dd, k = ts.dep - tb.dep, S.sum()
    return dict(
        row=dd[S].mean(0), others=dd[~S].sum() / k,
        excess=dd[S].sum(1).mean(),
        lasting=ts.last[S].any(1).mean() - tb.last[S].any(1).mean(),
        state=(ts.state - tb.state) / k, kin=(ts.kin - tb.kin) / k,
        care=(ts.care - tb.care) / k, unmet=(ts.unmet - tb.unmet).sum() / k,
        abs_base=tb.dep[S].sum(1).mean(),           # human conditions, same people, no shock
        abs_shocked=ts.dep[S].sum(1).mean(),
        abs_pop=tb.dep.sum(1).mean(),               # human conditions, whole population
        entry_dep_m1=entry_dep_m1)


def _twin_star(args):
    return twin(*args)


def run_grid(spec, n, seeds, procs):
    """spec: list of (key, features, pop, entry, kind, mode). Returns key -> list per seed."""
    jobs, keys = [], []
    for key, f, pop, e, k, m in spec:
        for s in range(seeds):
            jobs.append((f, pop, e, k, m, n, s))
            keys.append(key)
    if procs > 1:
        with get_context("fork").Pool(procs) as p:
            res = p.map(_twin_star, jobs, chunksize=4)
    else:
        res = [twin(*j) for j in jobs]
    out: dict = {}
    for key, r in zip(keys, res):
        out.setdefault(key, []).append(r)
    return out


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
_T = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31,
      9: 2.26, 10: 2.23, 12: 2.18, 15: 2.13, 20: 2.09, 30: 2.04}


def tq(df: int) -> float:
    if df > 30:
        return 1.96
    return _T[min(k for k in _T if k >= df)]


def mean(rs, key):
    return np.mean([r[key] for r in rs], axis=0)


def paired(a, b, key):
    """Mean and 95% CI half-width of a[key] - b[key], paired by seed."""
    d = np.array([x[key] - y[key] for x, y in zip(a, b)])
    if len(d) < 2:
        return d.mean(), np.nan
    return d.mean(), tq(len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))


# ---------------------------------------------------------------------------
# Experiments
# ---------------------------------------------------------------------------
SINGLE = [
    ("No waiting period", {"wait": 0}),
    ("No savings test", {"asset_limit": np.inf}),
    ("No sanctions", {"sanctions": False}),
    ("No compliance requirement", {"compliance_required": False}),
    ("Benefit 95% of need", {"benefit_level": 0.95}),
    ("No eviction into homelessness", {"evict_after": np.inf}),
    ("Rapid rehousing", {"rehouse_base": 0.5}),
    ("Universal health care", {"universal_health": True}),
    ("Housing allowance", {"housing_allowance": "full"}),
    ("  └ housing channel only †", {"housing_allowance": "housing_channel"}),
    ("  └ income channel only †", {"housing_allowance": "income_channel"}),
    ("Replace benefit with 60% floor *", {"benefit_level": 0.0, "income_floor": 0.60}),
]
PAIR_SET = ["No savings test", "No sanctions", "No eviction into homelessness",
            "Rapid rehousing", "Universal health care", "Housing allowance"]
ISO_SETTINGS = [(e, "idiosyncratic") for e in DOMAINS] + [("income", "correlated")]
ACTIVATION = [
    ("Conditional (boost x1)", {}),
    ("Conditional, boost x1.5", {"activation_boost": 1.5}),
    ("Conditional, boost x2", {"activation_boost": 2.0}),
    ("No compliance requirement, no support", {"compliance_required": False}),
    ("Voluntary support x1.5, no compliance req.", {"compliance_required": False,
                                                    "voluntary_support": True,
                                                    "activation_boost": 1.5}),
    ("Voluntary support x2, no compliance req.", {"compliance_required": False,
                                                  "voluntary_support": True,
                                                  "activation_boost": 2.0}),
]
POPS = [("default", POP_DEFAULT),
        ("savings x0.25", {**POP_DEFAULT, "savings_scale": 0.25}),
        ("savings x4", {**POP_DEFAULT, "savings_scale": 4.0}),
        ("fragile (-0.1 health/capacity)", {**POP_DEFAULT, "fragility": 0.1})]


def experiments(n, seeds, procs):
    lookup = dict(SINGLE)
    spec = []
    # A. causal matrices, both shock standards
    for mode in ("event", "threshold"):
        for cname, feat in BASE_CONFIGS.items():
            for e in DOMAINS:
                spec.append((("M", mode, cname, e), feat, POP_DEFAULT, e, "idiosyncratic", mode))
    # B. rule isolation
    for e, k in ISO_SETTINGS:
        spec.append((("I", e, k, "Conditional (baseline)"), CONDITIONAL, POP_DEFAULT, e, k, "event"))
        for name, over in SINGLE:
            spec.append((("I", e, k, name), {**CONDITIONAL, **over}, POP_DEFAULT, e, k, "event"))
    # C. interactions
    for a, b in combinations(PAIR_SET, 2):
        spec.append((("P", a, b), {**CONDITIONAL, **lookup[a], **lookup[b]}, POP_DEFAULT,
                     "income", "correlated", "event"))
    # D. legitimate purpose of conditionality
    for name, over in ACTIVATION[1:]:
        spec.append((("A", name), {**CONDITIONAL, **over}, POP_DEFAULT,
                     "income", "correlated", "event"))
    # E. initial-state sensitivity
    for pname, pop in POPS:
        for cname, feat in BASE_CONFIGS.items():
            spec.append((("S", pname, cname), feat, pop, "income", "correlated", "event"))
    return run_grid(spec, n, seeds, procs)


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
def report(R, seeds):
    p = print
    p(f"Structural coupling v0.2.1 — {seeds} seeds; ± = 95% CI of paired differences.\n"
      "All numbers are deprivation-months over 60 months unless stated. Simulated.\n")

    # A
    for mode in ("event", "threshold"):
        p(f"CAUSAL MATRIX — {mode} shocks to 5% of households (idiosyncratic)")
        p("  rows: domain where the shock enters; columns: extra deprivation-months per shocked "
          "household;\n  others = extra deprivation-months among NOT-shocked households per "
          "shocked household (signed);\n  entry@1 = share of shocked households deprived in the "
          "entry domain in the first month;\n  baseline = absolute deprivation-months of the same "
          "households without the shock.")
        for cname in BASE_CONFIGS:
            p(f"\n  {cname}")
            p("  " + f"{'entry':<10}" + "".join(f"{d:>9}" for d in DOMAINS)
              + f"{'others':>9}{'total':>8}{'outside':>9}{'entry@1':>9}{'baseline':>10}")
            for e in DOMAINS:
                rs = R[("M", mode, cname, e)]
                row, oth = mean(rs, "row"), mean(rs, "others")
                tot = row.sum()
                i = DOMAINS.index(e)
                out = (tot - row[i]) / tot if abs(tot) > 1e-9 else np.nan
                p("  " + f"{e:<10}" + "".join(f"{v:>9.2f}" for v in row)
                  + f"{oth:>9.2f}{tot:>8.2f}{out:>9.0%}{mean(rs, 'entry_dep_m1'):>9.0%}"
                  f"{mean(rs, 'abs_base'):>10.1f}")
        p("")

    # B
    for e, k in ISO_SETTINGS:
        base = R[("I", e, k, "Conditional (baseline)")]
        b_ex = mean(base, "excess")
        p(f"RULE ISOLATION — event shock enters {e}, {k}. Baseline shock-caused: {b_ex:.1f}; "
          f"population baseline (no shock): {mean(base, 'abs_pop'):.1f}")
        p(f"  {'variant':<36}{'shock-caused':>13}{'change [95% CI]':>21}{'lasting':>9}"
          f"{'pop. level':>11}{'Δ state':>9}")
        for name in ["Conditional (baseline)"] + [s for s, _ in SINGLE]:
            rs = R[("I", e, k, name)]
            d, h = paired(rs, base, "excess")
            ds, _ = paired(rs, base, "state")
            ch = f"{d / b_ex:+.0%} [{(d - h) / b_ex:+.0%},{(d + h) / b_ex:+.0%}]" \
                if name != "Conditional (baseline)" else "—"
            p(f"  {name:<36}{mean(rs, 'excess'):>13.1f}{ch:>21}{mean(rs, 'lasting'):>9.0%}"
              f"{mean(rs, 'abs_pop'):>11.1f}{ds:>+9.1f}")
        p("  * replaces the benefit rule; † mechanism ablation, not a real policy. pop. level = "
          "absolute deprivation-months per household\n  in the undisturbed world (human "
          "conditions). Δ state = extra shock-caused transfers vs baseline, months of need per "
          "shocked household.\n")

    # C
    base = R[("I", "income", "correlated", "Conditional (baseline)")]
    p("INTERACTIONS (income, correlated). gain = avoided shock-caused deprivation-months vs "
      "baseline; synergy = gain(A+B) - gain(A) - gain(B)")
    p(f"  {'A':<31}{'B':<31}{'gain A':>8}{'gain B':>8}{'A+B':>8}{'synergy [95% CI]':>20}")
    for a, b in combinations(PAIR_SET, 2):
        ra, rb = R[("I", "income", "correlated", a)], R[("I", "income", "correlated", b)]
        rab = R[("P", a, b)]
        syn = [(y["excess"] - z["excess"]) - (y["excess"] - x["excess"])
               - (y["excess"] - w["excess"])
               for x, w, z, y in zip(ra, rb, rab, base)]
        syn = np.array(syn)
        h = tq(len(syn) - 1) * syn.std(ddof=1) / np.sqrt(len(syn))
        ga = mean(base, "excess") - mean(ra, "excess")
        gb = mean(base, "excess") - mean(rb, "excess")
        gab = mean(base, "excess") - mean(rab, "excess")
        p(f"  {a:<31}{b:<31}{ga:>8.1f}{gb:>8.1f}{gab:>8.1f}"
          f"{f'{syn.mean():+.1f} [{syn.mean() - h:+.1f},{syn.mean() + h:+.1f}]':>20}")
    p("")

    # D
    p("LEGITIMATE PURPOSE TEST (income, correlated). Boost = job-finding multiplier for "
      "activated recipients.\n  No competition for vacancies yet: boosts are upper bounds. "
      "Cost of support services not counted.")
    p(f"  {'variant':<44}{'shock-caused':>13}{'lasting':>9}{'Δ state':>9}")
    for name, _ in ACTIVATION:
        rs = base if name == ACTIVATION[0][0] else R[("A", name)]
        ds, _ = paired(rs, base, "state")
        p(f"  {name:<44}{mean(rs, 'excess'):>13.1f}{mean(rs, 'lasting'):>9.0%}{ds:>+9.1f}")
    p("")

    # E
    p("INITIAL-STATE SENSITIVITY (income, correlated). abs = deprivation-months of the "
      "shocked households without / with the shock.")
    p(f"  {'population':<32}" + "".join(f"{c:>26}" for c in BASE_CONFIGS))
    p(f"  {'':<32}" + "".join(f"{'abs no→with | caused':>26}" for _ in BASE_CONFIGS))
    for pname, _ in POPS:
        cells = []
        for cname in BASE_CONFIGS:
            rs = R[("S", pname, cname)]
            cells.append(f"{mean(rs, 'abs_base'):6.1f}→{mean(rs, 'abs_shocked'):6.1f} | "
                         f"{mean(rs, 'excess'):5.1f}")
        p(f"  {pname:<32}" + "".join(f"{c:>26}" for c in cells))


def _div_cmap(harm_positive=True):
    from matplotlib.colors import LinearSegmentedColormap
    red = ["#9e1f20", "#ec4647"]
    blue = ["#0f4a96", "#338ced"]
    lo, hi = (blue, red) if harm_positive else (red, blue)
    return LinearSegmentedColormap.from_list(
        "div", [(0, lo[0]), (0.25, lo[1]), (0.5, "#efefef"), (0.75, hi[1]), (1, hi[0])])


def _style(ax):
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)


def plot_matrices(R, path):
    import matplotlib.pyplot as plt
    ink, ink2 = "#191919", "#666666"
    cmap = _div_cmap(harm_positive=True)
    cols = DOMAINS + ["others"]
    fig, axes = plt.subplots(2, 3, figsize=(16, 8.4), dpi=130)
    for r, mode in enumerate(("event", "threshold")):
        Ms = {}
        for cname in BASE_CONFIGS:
            rows = [np.append(mean(R[("M", mode, cname, e)], "row"),
                              mean(R[("M", mode, cname, e)], "others")) for e in DOMAINS]
            Ms[cname] = np.array(rows)
        vmax = max(np.abs(M).max() for M in Ms.values())
        for c, (cname, M) in enumerate(Ms.items()):
            ax = axes[r, c]
            ax.imshow(M, cmap=cmap, vmin=-vmax, vmax=vmax, aspect="auto")
            for i in range(M.shape[0]):
                for j in range(M.shape[1]):
                    v = M[i, j]
                    ax.text(j, i, f"{0.0 if abs(v) < 0.05 else v:.1f}", ha="center",
                            va="center", fontsize=9,
                            color="white" if abs(v) > 0.6 * vmax else ink)
            ax.axvline(D - 0.5, color="white", lw=4)
            ax.set_xticks(range(len(cols)), cols, fontsize=9, color=ink2)
            ax.set_yticks(range(D), [f"{d} shock" for d in DOMAINS], fontsize=9, color=ink2)
            _style(ax)
            ax.set_title(f"{cname} — {mode} shocks", loc="left", fontsize=11, color=ink)
    fig.suptitle("Extra deprivation-months per shocked household (twin-run differences). "
                 "Top: realistic events. Bottom: entry domain pushed just below its threshold.\n"
                 "Red = more deprivation, blue = less; each row of panels has its own scale. "
                 "Simulated.", x=0.01, ha="left", fontsize=10.5, color=ink)
    fig.tight_layout()
    fig.savefig(path)


def plot_isolation(R, path):
    import matplotlib.pyplot as plt
    ink, ink2 = "#191919", "#666666"
    names = [s for s, _ in SINGLE]
    M = np.zeros((len(names), len(ISO_SETTINGS)))
    sig = np.zeros_like(M, bool)
    for j, (e, k) in enumerate(ISO_SETTINGS):
        base = R[("I", e, k, "Conditional (baseline)")]
        b = mean(base, "excess")
        for i, nm in enumerate(names):
            d, h = paired(R[("I", e, k, nm)], base, "excess")
            M[i, j] = -d / b * 100
            sig[i, j] = abs(d) > h
    fig, ax = plt.subplots(figsize=(11, 7.2), dpi=130)
    ax.imshow(M, cmap=_div_cmap(harm_positive=False), vmin=-100, vmax=100, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            txt = f"{v:.0f}%" if abs(v) >= 0.5 else "0%"
            col = "white" if abs(v) > 60 else (ink if sig[i, j] else "#999999")
            ax.text(j, i, txt if sig[i, j] else f"({txt})", ha="center", va="center",
                    fontsize=9.5, color=col)
    xl = [f"{e}\n{k}" for e, k in ISO_SETTINGS]
    ax.set_xticks(range(len(xl)), xl, fontsize=9, color=ink2)
    ax.set_yticks(range(len(names)), names, fontsize=9.5, color=ink)
    ax.xaxis.tick_top()
    _style(ax)
    ax.set_title("Reduction in shock-caused deprivation vs the Conditional configuration, by "
                 "where the shock enters\n(blue = less deprivation; in brackets = 95% CI "
                 "includes zero; * replaces several rules; † mechanism ablation). Simulated.",
                 loc="left", fontsize=10, color=ink, pad=38)
    fig.tight_layout()
    fig.savefig(path)


class Tee:
    def __init__(self, path):
        self.f = open(path, "w")

    def write(self, s):
        sys.__stdout__.write(s)
        self.f.write(s)

    def flush(self):
        sys.__stdout__.flush()
        self.f.flush()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--rules", action="store_true")
    a = ap.parse_args()
    if a.quick:
        a.n, a.seeds = 2000, 4
    if a.rules:
        for name, feat in BASE_CONFIGS.items():
            print(f"\n{name}")
            for r in Config(name, feat).rules():
                print("  " + str(r))
        raise SystemExit

    R = experiments(a.n, a.seeds, a.jobs)
    sys.stdout = Tee("v021_results.txt")
    report(R, a.seeds)
    plot_matrices(R, "v021_causal_matrices.png")
    plot_isolation(R, "v021_rule_isolation.png")
    print("\nSaved v021_results.txt, v021_causal_matrices.png, v021_rule_isolation.png")
