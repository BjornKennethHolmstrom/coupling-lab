"""
Structural Coupling and Vulnerability — pilot model v0.2.2  (ICA-01, measurement)

A measurement revision before v0.3 (limited vacancies). No new social mechanisms.
See DESIGN_LOG.md for every assumption.

Four objectives, each with its own kind of disturbance (twin runs throughout):
  PROTECTION     event shocks: realistic events (job loss, eviction, illness,
                 bereavement). Does the event become deprivation, and how much harm follows?
  DECOUPLING     domain pulses: one domain pushed just below its threshold with no
                 buffer touched (the income pulse no longer drains savings, unlike
                 v0.2.1's threshold shock). How far does deprivation spread?
  REVERSIBILITY  buffer shocks: a fallback is lost with no immediate deprivation:
                 savings, kin ties (leaving the kin group), or entitlement (12 months
                 without access to state transfers). What follows from losing an option?
  REGENERATION   positive pulses given to every household already deprived:
                 a cash gift (3 months of need), secure housing, restored health,
                 restored capacity. How much deprivation is avoided in other domains?
                 In this version regeneration is only coupling run in reverse.

Also new in v0.2.2
- Rule interactions tested under all five shock settings (redundancy may depend on
  the disturbance).
- Housing-allowance ablations relabelled: with full budget accounting, paying the
  landlord equals paying cash in this model (one fungible good). They show channels,
  not a comparison of cash with in-kind support.
- Results include a four-objectives scorecard. There is deliberately no single score.

Kept from v0.2.1: feature switches, ADICO rules, absolute levels, 10 seeds with paired
95% CIs, voluntary support vs compulsory activation, initial-state sensitivity.

Usage
    python3 structural_coupling_v022.py               # everything (~1-2 min on 2 cores)
    python3 structural_coupling_v022.py --quick       # n=2000, 4 seeds
    python3 structural_coupling_v022.py --jobs 16     # use more cores
    python3 structural_coupling_v022.py --rules       # print rule sets
Synthetic parameters: results describe the model, not any real society.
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
        self.pulse_unmet = z()                      # pure income-domain pulse (no buffer use)
        self.barred = np.zeros(n, int)              # months without access to state transfers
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
        bar = self.barred > 0                       # entitlement buffer lost
        self.claim[bar] = 0
        self.direct[bar] = 0
        self.ha[bar] = 0
        self.barred = np.maximum(0, self.barred - 1)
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
        self.unmet = np.maximum(self.unmet, self.pulse_unmet)   # analytical pulse only
        self.pulse_unmet[:] = 0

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
# Disturbances: four kinds, one per objective
#   event  -> PROTECTION    realistic events (job loss, eviction, illness, bereavement)
#   pulse  -> DECOUPLING    one domain pushed just below threshold, no buffer touched
#   buffer -> REVERSIBILITY a fallback is lost (savings, kin ties, entitlement),
#                           with no immediate deprivation
#   gift   -> REGENERATION  a positive pulse to households that are already deprived
# ---------------------------------------------------------------------------
BUFFERS = ["savings", "kin ties", "entitlement"]
MODES = ["event", "pulse", "buffer", "gift"]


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


def perturb_pulse(w: World, S: Mask, entry: str) -> None:
    """One domain just below threshold at the next observed month; buffers untouched."""
    if entry == "income":
        # one month of material shortfall without drawing on savings (analytical device)
        w.pulse_unmet[S] = (w.thr[:, 0] + 0.05)[S]
    elif entry == "housing":
        k = np.floor((1 - w.thr[:, 1]) / 0.2).astype(int) + 2
        w.arrears[S] = np.maximum(w.arrears[S], k[S])
    elif entry == "health":
        r = 0.08
        v = (w.thr[:, 2] - 0.03 - r * w.h0) / (1 - r)
        w.health[S] = np.clip(np.minimum(w.health, v), 0, 1)[S]
    elif entry == "capacity":
        tgt = w.c0 * (0.4 + 0.6 * w.health) * (0.5 + 0.5 * w.house)
        v = (w.thr[:, 3] - 0.03 - 0.25 * tgt) / 0.75
        w.cap[S] = np.clip(np.minimum(w.cap, v), 0, 1)[S]


def perturb_buffer(w: World, S: Mask, buf: str) -> None:
    if buf == "savings":
        w.savings[S] = 0.0
    elif buf == "kin ties":                     # leave the kin group (move, conflict, death)
        idx = np.nonzero(S)[0]
        w.kin = w.kin.copy()
        w.kin[idx] = w.n_kin + np.arange(len(idx))
        w.n_kin += len(idx)
    elif buf == "entitlement":                  # 12 months without access to state transfers
        w.barred[S] = 12


def perturb_gift(w: World, S: Mask, entry: str) -> None:
    if entry == "income":                       # cash gift of three months' need
        w.savings[S] += 3.0
    elif entry == "housing":                    # secure housing restored
        w.evicted[S] = False
        w.arrears[S] = 0
        w.house[S] = 1.0
    elif entry == "health":                     # treatment restores baseline health
        w.health[S] = np.maximum(w.health, w.h0)[S]
    elif entry == "capacity":                   # rest and support restore baseline capacity
        w.cap[S] = np.maximum(w.cap, w.c0)[S]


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
    if mode == "gift":
        S = w.deprived().any(1)                 # those already deprived somewhere
    else:
        S = choose_shocked(w, kind, np.random.default_rng(10_000 + seed))
    base = copy.deepcopy(w)
    if mode == "event":
        perturb_event(w, S, entry, kind)
    elif mode == "pulse":
        perturb_pulse(w, S, entry)
    elif mode == "buffer":
        perturb_buffer(w, S, entry)
    else:
        perturb_gift(w, S, entry)
    tb, ts = Tracker(n), Tracker(n)
    ei = DOMAINS.index(entry) if entry in DOMAINS else None
    k = max(int(S.sum()), 1)
    entry_dep_m1 = np.nan
    for t in range(horizon):
        base.step()
        w.step()
        tb.record(base)
        ts.record(w)
        if t == 0 and ei is not None and S.any():
            entry_dep_m1 = ts.last[S, ei].mean()
    dd = ts.dep - tb.dep
    sel = dd[S] if S.any() else np.zeros((1, D))
    return dict(
        row=sel.mean(0), others=dd[~S].sum() / k,
        excess=sel.sum(1).mean(),
        lasting=(ts.last[S].any(1).mean() - tb.last[S].any(1).mean()) if S.any() else 0.0,
        state=(ts.state - tb.state) / k, kin=(ts.kin - tb.kin) / k,
        care=(ts.care - tb.care) / k, unmet=(ts.unmet - tb.unmet).sum() / k,
        abs_base=tb.dep[S].sum(1).mean() if S.any() else 0.0,
        abs_shocked=ts.dep[S].sum(1).mean() if S.any() else 0.0,
        abs_pop=tb.dep.sum(1).mean(),
        entry_dep_m1=entry_dep_m1, n_shocked=int(S.sum()))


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
    vals = np.array([r[key] for r in rs], dtype=float)
    if np.all(np.isnan(vals)):
        return np.nan
    return np.nanmean(vals, axis=0)


def ci(d):
    d = np.asarray(d, float)
    if len(d) < 2:
        return d.mean(), np.nan
    return d.mean(), tq(len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))


def paired(a, b, key):
    return ci([x[key] - y[key] for x, y in zip(a, b)])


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
    ("  └ arrears prevented, budget unchanged †", {"housing_allowance": "housing_channel"}),
    ("  └ cash, arrears judged without it †", {"housing_allowance": "income_channel"}),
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


def entries(mode):
    return BUFFERS if mode == "buffer" else DOMAINS


def experiments(n, seeds, procs):
    lookup = dict(SINGLE)
    spec = []
    # A. four objectives: event, pulse, buffer, gift matrices
    for mode in MODES:
        for cname, feat in BASE_CONFIGS.items():
            for e in entries(mode):
                spec.append((("M", mode, cname, e), feat, POP_DEFAULT, e, "idiosyncratic", mode))
    # B. rule isolation
    for e, k in ISO_SETTINGS:
        spec.append((("I", e, k, "Conditional (baseline)"), CONDITIONAL, POP_DEFAULT, e, k, "event"))
        for name, over in SINGLE:
            spec.append((("I", e, k, name), {**CONDITIONAL, **over}, POP_DEFAULT, e, k, "event"))
    # C. interactions in every shock setting
    for e, k in ISO_SETTINGS:
        for a, b in combinations(PAIR_SET, 2):
            spec.append((("P", e, k, a, b), {**CONDITIONAL, **lookup[a], **lookup[b]},
                         POP_DEFAULT, e, k, "event"))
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
MODE_TEXT = {
    "event": "EVENT shocks (protection): realistic events to 5% of households",
    "pulse": "DOMAIN PULSES (decoupling): one domain just below threshold, no buffer touched",
    "buffer": "BUFFER SHOCKS (reversibility): a fallback lost, no immediate deprivation",
    "gift": "POSITIVE PULSES (regeneration): given to every household already deprived; "
            "negative = deprivation avoided",
}


def total_with_others(rs):
    return mean(rs, "row").sum() + mean(rs, "others")


def report(R, seeds):
    p = print
    p(f"Structural coupling v0.2.2 — {seeds} seeds; [ ] = 95% CI of paired differences.\n"
      "Numbers are deprivation-months over 60 months unless stated. Simulated.\n")

    # A. matrices
    for mode in MODES:
        p(MODE_TEXT[mode])
        p("  columns: extra deprivation-months per affected household; others = among households "
          "NOT affected, per affected household;\n  entry@1 = affected households deprived in the "
          "entry domain in month 1; n = affected households per run.")
        for cname in BASE_CONFIGS:
            p(f"\n  {cname}")
            p("  " + f"{'entry':<12}" + "".join(f"{d:>9}" for d in DOMAINS)
              + f"{'others':>9}{'total':>8}{'outside':>9}{'entry@1':>9}{'n':>7}")
            for e in entries(mode):
                rs = R[("M", mode, cname, e)]
                row, oth = mean(rs, "row"), mean(rs, "others")
                tot = row.sum()
                if e in DOMAINS and abs(tot) > 1e-9:
                    out = f"{(tot - row[DOMAINS.index(e)]) / tot:>9.0%}"
                else:
                    out = f"{'—':>9}"
                e1 = mean(rs, "entry_dep_m1")
                e1s = f"{e1:>9.0%}" if np.isfinite(e1) else f"{'—':>9}"
                p("  " + f"{e:<12}" + "".join(f"{v:>9.2f}" for v in row)
                  + f"{oth:>9.2f}{tot:>8.2f}{out}{e1s}{mean(rs, 'n_shocked'):>7.0f}")
        p("")

    # scorecard
    p("FOUR OBJECTIVES — scorecard (no single score; each column answers a different question)")
    p(f"  {'':<13}{'human cond.':>12}{'protection':>24}{'decoupling':>24}"
      f"{'reversibility':>16}{'regeneration':>15}")
    p(f"  {'':<13}{'pop. level':>12}{'harm/event':>12}{'→deprived':>12}"
      f"{'spread/pulse':>13}{'outside':>11}{'harm/buffer':>16}{'avoided/gift':>15}")
    for cname in BASE_CONFIGS:
        ev = [R[("M", "event", cname, e)] for e in DOMAINS]
        pu = [R[("M", "pulse", cname, e)] for e in DOMAINS]
        bu = [R[("M", "buffer", cname, b)] for b in BUFFERS]
        gi = [R[("M", "gift", cname, e)] for e in DOMAINS]
        pop_level = mean(ev[0], "abs_pop")
        harm_ev = np.mean([total_with_others(r) for r in ev])
        to_dep = np.nanmean([mean(r, "entry_dep_m1") for r in ev])
        spread = np.mean([total_with_others(r) - mean(r, "row")[i] for i, r in enumerate(pu)])
        outside = np.mean([(mean(r, "row").sum() - mean(r, "row")[i]) / mean(r, "row").sum()
                           for i, r in enumerate(pu)])
        harm_bu = np.mean([total_with_others(r) for r in bu])
        avoided = -np.mean([total_with_others(r) for r in gi])
        p(f"  {cname:<13}{pop_level:>12.1f}{harm_ev:>12.1f}{to_dep:>12.0%}"
          f"{spread:>13.2f}{outside:>11.0%}{harm_bu:>16.2f}{avoided:>15.2f}")
    p("  pop. level: deprivation-months per household with no shock. harm/event: mean over the "
      "four events, incl. others.\n  →deprived: share of events that become deprivation in "
      "their domain in month 1. spread/pulse: deprivation-months\n  outside the pulsed domain "
      "(incl. others). harm/buffer: mean over savings, kin ties, entitlement. avoided/gift:\n"
      "  deprivation-months avoided per positive pulse, mean over four domains. Regeneration "
      "here is only coupling run\n  in reverse: the model has no dedicated regenerative "
      "mechanisms yet (planned v0.5).\n")

    # B. isolation
    W = 44
    for e, k in ISO_SETTINGS:
        base = R[("I", e, k, "Conditional (baseline)")]
        b_ex = mean(base, "excess")
        p(f"RULE ISOLATION — event shock enters {e}, {k}. Baseline shock-caused: {b_ex:.1f}; "
          f"population level (no shock): {mean(base, 'abs_pop'):.1f}")
        p(f"  {'variant':<{W}}{'shock-caused':>13}{'change [95% CI]':>21}{'lasting':>9}"
          f"{'pop. level':>11}{'Δ state':>9}")
        for name in ["Conditional (baseline)"] + [s for s, _ in SINGLE]:
            rs = R[("I", e, k, name)]
            d, h = paired(rs, base, "excess")
            ds, _ = paired(rs, base, "state")
            ch = f"{d / b_ex:+.0%} [{(d - h) / b_ex:+.0%},{(d + h) / b_ex:+.0%}]" \
                if name != "Conditional (baseline)" else "—"
            p(f"  {name:<{W}}{mean(rs, 'excess'):>13.1f}{ch:>21}{mean(rs, 'lasting'):>9.0%}"
              f"{mean(rs, 'abs_pop'):>11.1f}{ds:>+9.1f}")
        p("  * replaces the benefit rule. † mechanism ablation, not a policy: with full budget "
          "accounting, paying the landlord equals\n  paying cash in this model (one fungible "
          "good), so it cannot compare cash with in-kind support.\n")

    # C. interactions across settings
    p("INTERACTIONS BY SHOCK SETTING — synergy = gain(A+B) - gain(A) - gain(B), deprivation-months;"
      "\n  + = reinforce, - = overlap; · = 95% CI includes zero")
    heads = [f"{e[:6]}/{k[:5]}" for e, k in ISO_SETTINGS]
    p(f"  {'A':<31}{'B':<31}" + "".join(f"{h:>13}" for h in heads))
    for a, b in combinations(PAIR_SET, 2):
        cells = []
        for e, k in ISO_SETTINGS:
            base = R[("I", e, k, "Conditional (baseline)")]
            ra, rb, rab = R[("I", e, k, a)], R[("I", e, k, b)], R[("P", e, k, a, b)]
            syn = [z["excess"] * -1 + x["excess"] + w_["excess"] - y["excess"]
                   for x, w_, z, y in zip(ra, rb, rab, base)]
            m, h = ci(syn)
            cells.append(f"{m:+.1f}{'·' if abs(m) <= h else ' '}")
        p(f"  {a:<31}{b:<31}" + "".join(f"{c:>13}" for c in cells))
    p("")

    # D
    base = R[("I", "income", "correlated", "Conditional (baseline)")]
    p("LEGITIMATE PURPOSE TEST (income, correlated). Boost = job-finding multiplier for "
      "activated recipients.\n  No competition for vacancies yet: boosts are upper bounds. "
      "Full uptake assumed. Cost of support services not counted.")
    p(f"  {'variant':<44}{'shock-caused':>13}{'lasting':>9}{'Δ state':>9}")
    for name, _ in ACTIVATION:
        rs = base if name == ACTIVATION[0][0] else R[("A", name)]
        ds, _ = paired(rs, base, "state")
        p(f"  {name:<44}{mean(rs, 'excess'):>13.1f}{mean(rs, 'lasting'):>9.0%}{ds:>+9.1f}")
    p("")

    # E
    p("INITIAL-STATE SENSITIVITY (income, correlated). Deprivation-months of the shocked "
      "households without → with the shock | caused.")
    p(f"  {'population':<32}" + "".join(f"{c:>26}" for c in BASE_CONFIGS))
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
    titles = {"event": "event shocks (protection)", "pulse": "domain pulses (decoupling)",
              "buffer": "buffer shocks (reversibility)", "gift": "positive pulses (regeneration)"}
    fig, axes = plt.subplots(4, 3, figsize=(16, 15.5), dpi=120)
    for r, mode in enumerate(MODES):
        ents = entries(mode)
        Ms = {c: np.array([np.append(mean(R[("M", mode, c, e)], "row"),
                                     mean(R[("M", mode, c, e)], "others")) for e in ents])
              for c in BASE_CONFIGS}
        vmax = max(np.abs(M).max() for M in Ms.values()) or 1.0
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
            lab = [f"{e} lost" for e in ents] if mode == "buffer" else [f"{e}" for e in ents]
            ax.set_yticks(range(len(ents)), lab, fontsize=9, color=ink2)
            _style(ax)
            ax.set_title(f"{cname} — {titles[mode]}", loc="left", fontsize=10.5, color=ink)
    fig.suptitle("Extra deprivation-months per affected household (twin-run differences; "
                 "others = households not affected).\nRed = more deprivation, blue = less "
                 "(positive pulses show avoided deprivation). Each row of panels has its own "
                 "scale. Simulated.", x=0.01, ha="left", fontsize=10.5, color=ink)
    fig.tight_layout(rect=(0, 0, 1, 0.965))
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
    fig, ax = plt.subplots(figsize=(11.5, 7.2), dpi=130)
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
    sys.stdout = Tee("v022_results.txt")
    report(R, a.seeds)
    plot_matrices(R, "v022_four_objectives.png")
    plot_isolation(R, "v022_rule_isolation.png")
    print("\nSaved v022_results.txt, v022_four_objectives.png, v022_rule_isolation.png")
