"""
Structural Coupling and Vulnerability — pilot model v0.4  (human agency)

Question added in v0.4
    How do institutions shape people's freedom to choose their paths through life,
    and how dangerous is it to explore, change direction or step outside paid work?

What is new (all of it switched off with agency="off", which keeps v0.3.1 behaviour)
1. PREFERENCES. Each person has preferred paid hours (1.0 / 0.6 / 0.3; shares 60/25/15%)
   and a baseline fit with the jobs that are typically available.
2. HOURS FOLLOW PREFERENCES WHEN RULES ALLOW. Realised hours = max(preferred, hours
   needed to reach 95% of need given what the rules guarantee to someone in work).
   Under an income floor + housing allowance, working less costs little: the structural
   form of the incentive question.
3. JOB FIT AND THE FREEDOM TO REFUSE. Each job offer has a fit; poorly fitting work
   costs capacity (strain). Some people refuse unsuitable offers, and quit badly fitting
   jobs, but only if they would stay secure without the job.
4. ADMINISTRATIVE FRICTION = person x procedure x help. Personal sensitivity (most low,
   some high) x each rule's complexity (jobseeker allowance 0.6, minimal assistance 0.4,
   housing allowance 0.25, income floor 0.05) x (1 - admin help). It lowers take-up of
   each rule and compliance with job-search requirements.
5. RESPONSES TO SECURITY. Each person has one main response when materially secure
   and out of work: search less, search better, be selective, retrain, start an activity,
   rest and recover, or take a chosen unpaid path (care, community, creative work,
   contemplation). Mixes: pessimistic / plural / optimistic. Insecure people seek work
   whatever their type: necessity overrides preference.
6. VOLUNTARY AND INVOLUNTARY NON-EMPLOYMENT ARE DIFFERENT. Unemployment stress applies
   to involuntary seekers and insecure people, not to secure people on a chosen path.
   Rest and chosen paths restore some capacity. Not searching counts as non-compliance
   where the rules require job search.
7. REVERSIBILITY TEST ("exploration"). 5% of people step out of paid work for 12 months
   by choice, then return to their usual behaviour. How much harm follows, and is the way
   back still open 2 years later?
8. PLURAL OUTCOMES, NO SINGLE SCORE: material security, health, employment (heads and
   hours), agency (doing what one would choose, given options), involuntary exclusion,
   work strain, cost.

Fixes from ChatGPT's v0.3.1 review: tie-breaking values are pre-drawn every month, so
the twin worlds always consume the same random numbers; eviction's effect on job loss
now belongs to retention scarring.

Usage
    python3 structural_coupling_v04.py               # all experiments (~2-3 min, 2 cores)
    python3 structural_coupling_v04.py --quick
    python3 structural_coupling_v04.py --jobs 16
The regression test imports structural_coupling_v022.py from the same folder if present.
Synthetic parameters: results describe the model, not any real society.
"""

from __future__ import annotations

import argparse
import copy
import os
import sys
from dataclasses import dataclass
from multiprocessing import get_context
from typing import Callable, Optional

import numpy as np

NEED, RENT = 1.0, 0.35
KIN_SIZE, KIN_PER_REGION = 4, 25
DOMAINS = ["income", "housing", "health", "capacity"]
D = len(DOMAINS)
Mask = np.ndarray

RTYPES = ["search less", "search better", "selective", "retrain", "initiate", "rest",
          "chosen path"]
SEARCH_LESS, SEARCH_BETTER, SELECTIVE, RETRAIN, INITIATE, REST, CHOSEN = range(7)
MIXES = {
    "pessimistic": [0.55, 0.05, 0.15, 0.05, 0.02, 0.10, 0.08],
    "plural":      [0.15, 0.20, 0.15, 0.10, 0.10, 0.15, 0.15],
    "optimistic":  [0.05, 0.30, 0.15, 0.15, 0.15, 0.10, 0.10],
}
# activity of people out of paid work
SEEKING, RESTING, CHOSEN_PATH, TRAINING, EXPLORING = range(5)


# ---------------------------------------------------------------------------
# Rules (ADICO) with procedural complexity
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
    complexity: float = 0.0                     # procedural burden (v0.4)

    def apply(self, w: "World") -> None:
        t = self.target(w)
        if self.complexity > 0 and w.agency_on:
            take = w.takes_up(self.complexity)
            w.eligible_count += t.sum()
            w.nontake_count += (t & ~take).sum()
            t = t & take
        if not t.any():
            return
        c = self.condition(w)
        if (t & c).any():
            self.effect(w, t & c)
        if self.or_else is not None and (t & ~c).any():
            self.or_else(w, t & ~c)

    def __str__(self) -> str:
        cx = f" [complexity {self.complexity:g}]" if self.complexity else ""
        return (f"[{self.name}]{cx} {self.attribute} {self.deontic} {self.aim}, "
                f"if {self.condition_text}; or else {self.or_else_text}.")


ALL = lambda w: np.ones(w.n, bool)  # noqa: E731


def jobseeker_rule(f: dict) -> Rule:
    lvl, wait, lim = f["benefit_level"], f["wait"], f["asset_limit"]
    req, sanc, sm = f["compliance_required"], f["sanctions"], f["sanction_months"]

    def eff(w: "World", m: Mask) -> None:
        w.claim[m] += lvl
        if req:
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
    return Rule("Jobseeker allowance", who + ", not under sanction", "may",
                f"receive {lvl:.0%} of need",
                "they comply with job-search requirements" if req else "always", oe,
                target=lambda w: (~w.employed) & (w.spell > wait)
                & (w.savings < lim) & (w.sanction == 0),
                condition=(lambda w: w.complied) if req else ALL,
                effect=eff, or_else=or_else, complexity=0.6 if req else 0.3)


def income_floor_rule(level: float) -> Rule:
    def eff(w, m):
        w.claim[m] += np.maximum(0, level - w.earn[m])
    return Rule("Income floor", "Every resident", "may",
                f"have income topped up to {level:.0%} of need", "always", "—",
                ALL, ALL, eff, complexity=0.05)


def housing_allowance_rule() -> Rule:
    def eff(w, m):
        gap = np.maximum(0, NEED - w.earn - w.claim)
        w.claim[m] += np.minimum(RENT, gap)[m]
    return Rule("Housing allowance", "Every resident", "may",
                "have rent covered up to the remaining shortfall",
                "income is below need", "—", ALL,
                lambda w: w.earn + w.claim < NEED, eff, complexity=0.25)


def minimal_assistance_rule(level: float, lim: float = 0.5) -> Rule:
    def eff(w, m):
        w.claim[m] += level
    return Rule("Minimal assistance",
                f"Unemployed people with savings below {lim:g} months", "may",
                f"receive {level:.0%} of need", "always", "—",
                lambda w: (~w.employed) & (w.savings < lim), ALL, eff, complexity=0.4)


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
                lambda w: ~w.evicted, lambda w: w.unmet <= 0.2, pay, default)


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
    sanctions=True, sanction_months=3, activation_boost=1.0,
    income_floor=0.0, housing_allowance=False, evict_after=2.0,
    universal_health=False, minimal_assistance=0.0, kin_obligation=False,
    fiscal_capacity=0.30, rehouse_base=0.03,
    support_service="none", support_boost=1.0, support_uptake=1.0, support_cost=0.05,
    labour_mode="unlimited", vac_rate=0.03, recovery_rate=0.05, initiative_rate=0.0,
    disincentive=0.0, scarring=1.0, retention_scarring=1.0, cap_hires=True,
    # v0.4
    agency="off", admin_help=0.0, help_cost=0.02)

BASE_CONFIGS = {
    "Conditional": CONDITIONAL,
    "Universal": {**CONDITIONAL, "benefit_level": 0.0, "income_floor": 0.60,
                  "housing_allowance": True, "evict_after": np.inf,
                  "universal_health": True, "rehouse_base": 0.5},
    "Family": {**CONDITIONAL, "benefit_level": 0.0, "minimal_assistance": 0.30,
               "kin_obligation": True, "evict_after": 4.0, "universal_health": True},
}

LABOUR = {
    "unlimited": {"labour_mode": "unlimited"},
    "limited": {"labour_mode": "limited"},
    "recovering": {"labour_mode": "recovering"},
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
        if f["housing_allowance"]:
            self.transfer.append(housing_allowance_rule())
        self.informal = [kin_rule()] if f["kin_obligation"] else []
        self.housing = [rent_rule(f["evict_after"])]
        self.health = [health_rule(f["universal_health"])]
        # what the rules guarantee someone in work (for hours choice)
        self.in_work_guarantee = (f["income_floor"]
                                  + (RENT if f["housing_allowance"] else 0.0))
        # would someone stay secure after leaving a job? (for refusing/quitting)
        self.out_of_work_guarantee = self.in_work_guarantee

    def rules(self) -> list[Rule]:
        return self.transfer + self.informal + self.housing + self.health


# ---------------------------------------------------------------------------
# World
# ---------------------------------------------------------------------------
class World:
    def __init__(self, n: int, cfg: Config, rng, pop: dict, rng2, rng3):
        self.n, self.cfg, self.rng, self.rng2 = n, cfg, rng, rng2
        f = cfg.f
        self.agency_on = f["agency"] != "off"
        idx = np.arange(n)
        self.kin = idx // KIN_SIZE
        self.region = self.kin // KIN_PER_REGION
        self.n_kin = int(self.kin.max()) + 1
        self.n_reg = int(self.region.max()) + 1
        fr = pop["fragility"]
        # main stream: identical draws to v0.2.2
        self.wage = 1.0 + rng.lognormal(np.log(0.30), 0.5, n)
        self.h0 = np.clip(rng.beta(12, 2, n) - fr, 0.45, 1.0)
        self.c0 = np.clip(rng.beta(12, 2, n) - fr, 0.45, 1.0)
        self.save_rate = rng.uniform(0.2, 0.5, n)
        self.savings = rng.exponential(1.0, n) * pop["savings_scale"]
        self.thr = np.stack([0.10 + rng.normal(0, 0.02, n),
                             0.50 + rng.normal(0, 0.03, n),
                             0.60 + rng.normal(0, 0.03, n),
                             0.50 + rng.normal(0, 0.03, n)], axis=1)
        self.support_prop = rng2.random(n)
        # third stream: who people are (v0.4); drawn always, used only with agency
        mix = MIXES.get(f["agency"], MIXES["plural"])
        self.pref_hours = rng3.choice([1.0, 0.6, 0.3], p=[0.60, 0.25, 0.15], size=n)
        self.fit_base = rng3.beta(4, 3, n)
        self.friction = rng3.beta(2, 5, n)
        self.rtype = rng3.choice(len(RTYPES), p=mix, size=n)
        self.job_fit = np.clip(self.fit_base + rng3.normal(0, 0.15, n), 0, 1)
        # state
        self.employed = np.ones(n, bool)
        self.hours = np.ones(n)
        self.path = np.full(n, SEEKING)
        self.path_timer = np.zeros(n, int)
        self.trained = np.zeros(n, bool)
        self.health, self.cap = self.h0.copy(), self.c0.copy()
        self.house = np.ones(n)
        self.arrears = np.zeros(n, int)
        self.evicted = np.zeros(n, bool)
        self.sanction = np.zeros(n, int)
        self.spell = np.zeros(n, int)
        self.demand = np.ones(n)
        self.activated = np.zeros(n, bool)
        self.supported = np.zeros(n, bool)
        self.complied = np.ones(n, bool)
        self.care_access = np.ones(n, bool)
        self.barred = np.zeros(n, int)
        self.treat = np.zeros(n, bool)
        self.last_claim = np.zeros(n)
        self.u_take = np.ones(n)
        z = lambda: np.zeros(n)  # noqa: E731
        self.earn, self.claim, self.unmet = z(), z(), z()
        self.kin_in, self.kin_out, self.kin_step, self.care_step = z(), z(), z(), z()
        self.strain = z()
        self.state_cost = self.support_cost = 0.0
        self.overhire = self.slot_excess = 0.0
        self.eligible_count = self.nontake_count = 0
        size = np.bincount(self.region, minlength=self.n_reg).astype(float)
        if f["labour_mode"] == "unlimited":
            self.vac = None
        else:
            self.vac = f["vac_rate"] * size
            self.target = size + self.vac

    # ----- helpers --------------------------------------------------------
    def takes_up(self, complexity: float) -> Mask:
        burden = self.friction * complexity * (1 - self.cfg.f["admin_help"])
        return self.u_take >= burden

    def secure(self) -> Mask:
        return (self.unmet <= self.thr[:, 0]) & ~self.evicted & (self.arrears == 0)

    def deprived(self) -> np.ndarray:
        vals = np.stack([-self.unmet, self.house, self.health, self.cap], axis=1)
        return vals < self.thr * np.array([-1, 1, 1, 1])

    def agency_ok(self) -> Mask:
        """Doing what one would choose, given options (a structural proxy)."""
        work_ok = (np.abs(self.hours - self.pref_hours) <= 0.15) & (self.job_fit >= 0.4)
        out_ok = (self.path != SEEKING) & self.secure()
        return np.where(self.employed, work_ok, out_ok)

    # ----- one month ------------------------------------------------------
    def step(self) -> None:
        n, f, cfg = self.n, self.cfg.f, self.cfg
        u_sep, u_find, u_comp, u_house = (self.rng.random(n) for _ in range(4))
        # fixed number of secondary draws every month (paired twins stay paired)
        u_init, u_tie, u_take, u_resp, u_offer, u_quit = (self.rng2.random(n)
                                                          for _ in range(6))
        self.u_take = u_take
        ag = self.agency_on
        secure_prev = self.secure()

        # 0. what people out of paid work are doing (timers run in every mode, so
        #    exploration ends even with agency off; choices only with agency)
        out = ~self.employed
        self.path_timer = np.maximum(0, self.path_timer - 1)
        ended = out & (self.path != SEEKING) & (self.path_timer == 0)
        done_training = ended & (self.path == TRAINING)
        self.fit_base[done_training] = np.minimum(1, self.fit_base[done_training] + 0.15)
        self.wage[done_training] *= 1.10
        self.path[ended] = SEEKING
        if ag:
            # necessity overrides preference (exploration is a commitment and continues)
            forced = out & ~secure_prev & np.isin(self.path, [RESTING, CHOSEN_PATH, TRAINING])
            self.path[forced] = SEEKING
            free = out & (self.path == SEEKING) & secure_prev
            rest = free & (self.rtype == REST) & (self.cap < self.c0 - 0.1)
            chosen = free & (self.rtype == CHOSEN) & (u_resp < 0.3)
            train = free & (self.rtype == RETRAIN) & ~self.trained & (self.spell >= 1)
            self.path[rest], self.path_timer[rest] = RESTING, 3
            self.path[chosen], self.path_timer[chosen] = CHOSEN_PATH, 6
            self.path[train], self.path_timer[train] = TRAINING, 6
            self.trained |= train

        # 1. separations (involuntary) and voluntary quits from badly fitting jobs
        rs = f["retention_scarring"]
        p_sep = (0.003 + rs * 0.25 * np.clip(0.6 - self.health, 0, None)
                 + rs * 0.20 * np.clip(0.5 - self.cap, 0, None) + rs * 0.03 * self.evicted)
        sep = self.employed & (u_sep < p_sep)
        quit_ = np.zeros(n, bool)
        if ag:
            safe_out = (cfg.out_of_work_guarantee >= 0.9) | (self.savings >= 3)
            can_quit = np.isin(self.rtype, [SELECTIVE, CHOSEN, RETRAIN, REST])
            quit_ = (self.employed & ~sep & (self.job_fit < 0.3) & safe_out & can_quit
                     & (u_quit < 0.05))

        # 2. search
        seekers = (~self.employed) & (self.path == SEEKING)
        boost = (np.where(self.activated, f["activation_boost"], 1.0)
                 * np.where(self.supported, f["support_boost"], 1.0))
        if ag:
            boost = boost * np.where(secure_prev & (self.rtype == SEARCH_LESS), 0.6, 1.0)
            boost = boost * np.where(secure_prev & (self.rtype == SEARCH_BETTER), 1.3, 1.0)
        if f["disincentive"] > 0:
            repl = np.minimum(1.0, self.last_claim / self.wage)
            boost = boost * (1 - f["disincentive"] * repl * (~self.employed))
        sc = f["scarring"]
        ability = (1 - sc) * self.c0 * self.h0 + sc * self.cap * self.health
        p_ind = np.clip(0.25 * ability * self.demand * boost, 0, 1)
        if self.vac is None:
            p_find = p_ind
        else:
            S_r = np.bincount(self.region, p_ind * seekers, minlength=self.n_reg)
            V = self.vac
            H = np.where(V > 0, V * (1 - np.exp(-S_r / np.maximum(V, 1e-12))), 0.0)
            scale = np.divide(H, S_r, out=np.zeros_like(H), where=S_r > 0)
            p_find = np.clip(p_ind * scale[self.region], 0, 1)
        found = seekers & (u_find < p_find)
        offer_fit = np.clip(self.fit_base + (u_offer - 0.5) * 0.5, 0, 1)
        if ag:
            refuse = (found & secure_prev & (self.rtype == SELECTIVE) & (offer_fit < 0.45))
            found &= ~refuse
        if self.vac is not None and f["cap_hires"]:
            hires = np.bincount(self.region, found, minlength=self.n_reg)
            cap_r = np.floor(self.vac + 1e-9).astype(int)
            for r in np.nonzero(hires > cap_r)[0]:
                idx = np.nonzero(found & (self.region == r))[0]
                keep = idx[np.argsort(u_tie[idx])[: cap_r[r]]]     # pre-drawn tie-breaks
                drop = np.setdiff1d(idx, keep)
                found[drop] = False
        if self.vac is not None:
            hires = np.bincount(self.region, found, minlength=self.n_reg)
            self.overhire += np.maximum(0, hires - self.vac).sum()

        # 3. people who create their own activity
        rate = np.full(n, f["initiative_rate"])
        if ag:
            rate = np.where(self.rtype == INITIATE, np.maximum(rate, 0.04), rate)
        init = np.zeros(n, bool)
        if rate.max() > 0:
            eligible = (seekers & ~found & (self.unmet <= self.thr[:, 0]) & ~self.evicted
                        & (self.arrears == 0) & (self.cap > 0.6))
            init = eligible & (u_init < rate)

        leave = sep | quit_
        self.employed = (self.employed & ~leave) | found | init
        self.job_fit = np.where(found, offer_fit, self.job_fit)
        self.job_fit = np.where(init, np.clip(self.fit_base + 0.25, 0, 1), self.job_fit)
        self.path[self.employed] = SEEKING
        self.path_timer[self.employed] = 0
        self.trained[found | init] = False
        if self.vac is not None:
            nr = self.n_reg
            hires = np.bincount(self.region, found, minlength=nr)
            freed = np.bincount(self.region, leave, minlength=nr)    # left jobs are refilled
            self.vac = np.maximum(0, self.vac - hires) + freed
            self.target += np.bincount(self.region, init, minlength=nr)
            emp_r = np.bincount(self.region, self.employed, minlength=nr)
            missing = np.maximum(0, self.target - emp_r - self.vac)
            self.vac += f["recovery_rate"] * missing
            self.slot_excess = max(self.slot_excess,
                                   float((emp_r + self.vac - self.target).max()))
        self.spell = np.where(self.employed, 0, self.spell + 1)
        self.sanction = np.maximum(0, self.sanction - 1)
        self.demand = np.minimum(1.0, self.demand + 0.04)

        # 4. hours: preferences, within what the rules make affordable
        if ag:
            need_h = np.clip((0.95 * NEED - cfg.in_work_guarantee) / self.wage, 0, 1)
            self.hours = np.where(self.employed, np.maximum(self.pref_hours, need_h), 0.0)
        else:
            self.hours = self.employed.astype(float)

        # 5. compliance with job search: bandwidth, friction, and actually searching
        comply_p = 1 / (1 + np.exp(-12 * (self.cap - 0.5)))
        if ag:
            comply_p = comply_p * (1 - self.friction * 0.6 * (1 - f["admin_help"]))
        comply_p = np.where(self.path == SEEKING, comply_p, 0.0)   # not searching = not complying
        self.complied = u_comp < comply_p
        self.activated[:] = False

        # 6. transfers
        self.earn = self.wage * self.hours
        self.claim = np.zeros(n)
        for r in cfg.transfer:
            r.apply(self)
        bar = self.barred > 0
        self.claim[bar] = 0
        self.activated[bar] = False
        self.barred = np.maximum(0, self.barred - 1)
        svc = f["support_service"]
        if svc == "none":
            self.supported[:] = False
        else:
            elig = ~self.employed
            if svc == "recipients":
                elig = elig & (self.claim > 0)
            elif svc == "shocked_only":
                elig = elig & self.treat
            self.supported = elig & (self.support_prop < f["support_uptake"])
        self.support_cost = f["support_cost"] * self.supported.sum()
        if ag and f["admin_help"] > 0:
            self.support_cost += f["help_cost"] * (self.claim > 0).sum()
        budget = f["fiscal_capacity"] * n * NEED
        if self.claim.sum() > budget:
            self.claim *= budget / self.claim.sum()
        self.state_cost = self.claim.sum()
        self.last_claim = self.claim.copy()

        # 7. informal transfers
        for a in (self.kin_in, self.kin_out, self.kin_step, self.care_step):
            a[:] = 0
        for r in cfg.informal:
            r.apply(self)

        # 8. household budget
        gap = NEED - (self.earn + self.claim + self.kin_in - self.kin_out)
        draw = np.minimum(np.clip(gap, 0, None), self.savings)
        self.savings += self.save_rate * np.clip(-gap, 0, None) - draw
        self.unmet = np.clip(gap - draw, 0, None)

        # 9. housing
        for r in cfg.housing:
            r.apply(self)
        rehouse = self.evicted & (u_house < f["rehouse_base"] + 0.12 * self.employed)
        self.evicted &= ~rehouse
        self.house = np.where(self.evicted, 0.15, np.clip(1 - 0.2 * self.arrears, 0.2, 1))

        # 10. health
        self.care_access[:] = False
        for r in cfg.health:
            r.apply(self)
        if ag:
            self.strain = np.where(self.employed,
                                   self.hours * np.clip(0.45 - self.job_fit, 0, None), 0.0)
            secure_now = self.secure()
            involuntary = (~self.employed) & ((self.path == SEEKING) | ~secure_now)
            unemp_stress = 0.1 * involuntary
        else:
            self.strain = np.zeros(n)
            unemp_stress = 0.1 * (~self.employed)
        stress = (0.6 * np.minimum(self.unmet, 1) + 0.5 * (1 - self.house)
                  + 0.2 * (self.sanction > 0) + unemp_stress
                  + 0.5 * self.care_step + 0.5 * self.strain)
        r_h = np.where(self.care_access, 0.08, 0.02)
        self.health = np.clip(self.health + r_h * (self.h0 - self.health) - 0.06 * stress, 0, 1)

        # 11. capacity (rest and chosen paths restore; misaligned work wears down)
        target = (self.c0 * (0.4 + 0.6 * self.health) * (1 - 0.5 * np.minimum(self.unmet, 1))
                  * (0.5 + 0.5 * self.house) - 0.6 * self.care_step - 0.6 * self.strain)
        if ag:
            restoring = (~self.employed) & np.isin(self.path, [RESTING, CHOSEN_PATH]) \
                & self.secure()
            target = target + 0.05 * restoring + 0.03 * self.employed * (1 - self.hours)
        self.cap = np.clip(self.cap + 0.25 * (target - self.cap), 0, 1)


# ---------------------------------------------------------------------------
# Disturbances
# ---------------------------------------------------------------------------
def choose_shocked(w: World, kind: str, rng) -> Mask:
    if kind == "idiosyncratic":
        return rng.random(w.n) < 0.05
    hit = np.zeros(w.n, bool)
    for r in rng.permutation(w.n_reg):
        if hit.mean() >= 0.40:
            break
        hit |= (w.region == r) & (rng.random(w.n) < 0.8)
    return hit


def job_loss(w: World, S: Mask, kind: str) -> None:
    had_job = S & w.employed
    w.employed[S] = False
    w.hours[S] = 0.0
    mode = w.cfg.f["labour_mode"]
    hit = np.unique(w.region[S])
    if mode == "unlimited":
        if kind == "correlated":
            w.demand[np.isin(w.region, hit)] = 0.4
        return
    destroyed = np.bincount(w.region, had_job, minlength=w.n_reg).astype(float)
    if kind == "correlated":
        cut = np.zeros(w.n_reg)
        cut[hit] = 0.6 * w.vac[hit]
        w.vac -= cut
        if mode == "limited":
            w.target -= destroyed + cut


def explore(w: World, S: Mask) -> None:
    """Step out of paid work by choice for 12 months; the job is refilled by others."""
    quit_ = S & w.employed
    w.employed[S] = False
    w.hours[S] = 0.0
    w.path[S] = EXPLORING
    w.path_timer[S] = 12
    if w.vac is not None:
        w.vac += np.bincount(w.region, quit_, minlength=w.n_reg)


def apply_shocks(w: World, S: Mask, kind: str, shocks) -> None:
    for sh in shocks:
        if sh == "job":
            job_loss(w, S, kind)
        elif sh == "explore":
            explore(w, S)
        elif sh == "entitlement":
            w.barred[S] = 12
        elif sh == "illness":
            w.health[S] = np.clip(w.health[S] - 0.35, 0, 1)
        elif sh == "eviction":
            w.evicted[S] = True
            w.arrears[S] = 0
            w.house[S] = 0.15


# ---------------------------------------------------------------------------
# Twin runs
# ---------------------------------------------------------------------------
OUTCOMES = ["secure", "health_ok", "employed", "hours", "agency", "involuntary", "strain"]


class Tracker:
    def __init__(self, n: int):
        self.dep = np.zeros((n, D))
        self.out = {k: np.zeros(n) for k in OUTCOMES}
        self.state = self.support = 0.0
        self.last = np.zeros((n, D), bool)
        self.unemp: list[float] = []
        self.snap36: dict = {}

    def record(self, w: World, t: int) -> None:
        dep = w.deprived()
        self.last = dep
        self.dep += dep
        o = self.out
        o["secure"] += ~(dep[:, 0] | dep[:, 1])
        o["health_ok"] += ~dep[:, 2]
        o["employed"] += w.employed
        o["hours"] += w.hours
        o["agency"] += w.agency_ok()
        o["involuntary"] += (~w.employed) & ((w.path == SEEKING) | ~w.secure())
        o["strain"] += w.employed & (w.job_fit < 0.4) if w.agency_on else 0
        self.state += w.state_cost
        self.support += w.support_cost
        self.unemp.append(1 - w.employed.mean())
        if t == 35:
            self.snap36 = dict(
                back=(~(dep[:, 0] | dep[:, 1]))
                & (w.employed | (w.path != SEEKING)),
                employed=w.employed.copy())


def twin(features: dict, pop: dict, kind: str, n: int, seed: int,
         shocks=("job",), horizon: int = 60, burn_in: int = 24) -> dict:
    w = World(n, Config("x", features), np.random.default_rng(seed), pop,
              np.random.default_rng(30_000 + seed), np.random.default_rng(40_000 + seed))
    for _ in range(burn_in):
        w.step()
    S = choose_shocked(w, kind, np.random.default_rng(10_000 + seed))
    half = np.random.default_rng(20_000 + seed).random(n) < 0.5
    T, U = S & half, S & ~half
    w.treat = T
    w.overhire = w.slot_excess = 0.0
    w.eligible_count = w.nontake_count = 0
    base = copy.deepcopy(w)
    apply_shocks(w, S, kind, shocks)
    tb, ts = Tracker(n), Tracker(n)
    for t in range(horizon):
        base.step()
        w.step()
        tb.record(base, t)
        ts.record(w, t)
    dd = ts.dep - tb.dep
    O = ~S
    q = np.quantile(w.friction, [1 / 3, 2 / 3])
    hiF, loF = S & (w.friction > q[1]), S & (w.friction <= q[0])
    res = dict(
        excess=dd[S].sum(1).mean(),
        lasting=ts.last[S].any(1).mean() - tb.last[S].any(1).mean(),
        others=dd[O].sum() / S.sum(),
        dep_all=ts.dep.sum(1).mean(), dep_all_base=tb.dep.sum(1).mean(),
        emp_all=ts.out["employed"].mean(), emp_S=ts.out["employed"][S].mean(),
        emp_O=ts.out["employed"][O].mean(),
        emp_T=ts.out["employed"][T].mean(), emp_U=ts.out["employed"][U].mean(),
        n_S=int(S.sum()), n_O=int(O.sum()), n_T=int(T.sum()), n_U=int(U.sum()),
        cost_transfers=ts.state / n, cost_support=ts.support / n,
        cost_base=(tb.state + tb.support) / n,
        unemp=np.array(ts.unemp), unemp_base=np.array(tb.unemp),
        overhire=w.overhire, slot_excess=w.slot_excess,
        back36=ts.snap36["back"][S].mean() - tb.snap36["back"][S].mean(),
        back36_abs=ts.snap36["back"][S].mean(),
        emp36=ts.snap36["employed"][S].mean() - tb.snap36["employed"][S].mean(),
        excess_hiF=dd[hiF].sum(1).mean(), excess_loF=dd[loF].sum(1).mean(),
        nontake=(w.nontake_count / w.eligible_count) if w.eligible_count else 0.0)
    for k in OUTCOMES:               # human conditions in the undisturbed world, per month
        res["base_" + k] = tb.out[k].mean() / horizon
    return res


def _twin_star(args):
    return twin(*args)


def run_grid(spec, n, seeds, procs):
    jobs, keys = [], []
    for item in spec:
        key, f, pop, kind = item[:4]
        shocks = item[4] if len(item) > 4 else ("job",)
        for s in range(seeds):
            jobs.append((f, pop, kind, n, s, shocks))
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
    return 1.96 if df > 30 else _T[min(k for k in _T if k >= df)]


def mean(rs, key):
    return np.mean([r[key] for r in rs], axis=0)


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
SCEN = ["off", "pessimistic", "plural", "optimistic"]
MARKET = LABOUR["recovering"]


def experiments(n, seeds, procs):
    spec = []
    for cname, feat in BASE_CONFIGS.items():
        for sc in SCEN:
            f = {**feat, **MARKET, "agency": sc}
            spec.append((("B", cname, sc), f, POP_DEFAULT, "correlated"))
            spec.append((("E", cname, sc), f, POP_DEFAULT, "idiosyncratic", ("explore",)))
        # robustness: exploration with weak scarring (job finding and retention)
        f = {**feat, **MARKET, "agency": "plural", "scarring": 0.25, "retention_scarring": 0.25}
        spec.append((("EW", cname), f, POP_DEFAULT, "idiosyncratic", ("explore",)))
    for help_ in (0.0, 0.6):
        for cname in ("Conditional", "Family"):
            f = {**BASE_CONFIGS[cname], **MARKET, "agency": "plural", "admin_help": help_}
            spec.append((("H", cname, help_), f, POP_DEFAULT, "idiosyncratic"))
    return run_grid(spec, n, seeds, procs)


def regression_test(n=2000, seeds=3):
    """Agency off + unlimited vacancies must reproduce v0.2.2 exactly."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import structural_coupling_v022 as v22
    except ImportError:
        return None
    worst = 0.0
    for cname in BASE_CONFIGS:
        for kind in ("idiosyncratic", "correlated"):
            for s in range(seeds):
                a = v22.twin(v22.BASE_CONFIGS[cname], v22.POP_DEFAULT, "income", kind,
                             "event", n, s)
                b = twin(BASE_CONFIGS[cname], POP_DEFAULT, kind, n, s)
                worst = max(worst, abs(a["excess"] - b["excess"]))
    return worst


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
DIM_LABEL = {"secure": "materially secure", "health_ok": "health not deprived",
             "employed": "in paid work", "hours": "paid hours (FTE)",
             "agency": "agency: doing what one would choose",
             "involuntary": "involuntary exclusion", "strain": "in badly fitting work"}


def report(R, seeds, reg):
    p = print
    p(f"Structural coupling v0.4 — {seeds} seeds; recovering labour market. Simulated.\n")
    if reg is None:
        p("REGRESSION TEST: structural_coupling_v022.py not found; skipped.\n")
    else:
        p(f"REGRESSION TEST (agency off, unlimited vacancies vs v0.2.2): max |difference| = "
          f"{reg:.2e} -> {'PASS' if reg < 1e-9 else 'FAIL'}\n")

    p("HUMAN CONDITIONS without any shock — average share of person-months (no single score).\n"
      "  Scenarios: off = v0.3.1 people; pessimistic / plural / optimistic = mixes of responses "
      "to security.")
    for cname in BASE_CONFIGS:
        p(f"\n  {cname}")
        p(f"  {'':<38}" + "".join(f"{sc:>13}" for sc in SCEN))
        for k in OUTCOMES:
            vals = [mean(R[("B", cname, sc)], "base_" + k) for sc in SCEN]
            p(f"  {DIM_LABEL[k]:<38}" + "".join(f"{v:>13.1%}" if k != "hours" else f"{v:>13.2f}"
                                                for v in vals))
        vals = [mean(R[("B", cname, sc)], "cost_base") for sc in SCEN]
        p(f"  {'state cost (months of need / hh)':<38}" + "".join(f"{v:>13.2f}" for v in vals))
    p("\n  agency = employed with hours near one's preference in a job that fits reasonably, "
      "or out of paid work by choice\n  while materially secure. involuntary exclusion = out "
      "of paid work while seeking, or insecure.\n")

    p("DOMINANCE (plural scenario, no shock): does one configuration do at least as well on "
      "every dimension?")
    dims = ["secure", "health_ok", "employed", "hours", "agency", "involuntary", "strain"]
    better_high = {"involuntary": False, "strain": False}
    names = list(BASE_CONFIGS)
    for a in names:
        for b in names:
            if a == b:
                continue
            wins, losses = [], []
            for k in dims:
                va = mean(R[("B", a, "plural")], "base_" + k)
                vb = mean(R[("B", b, "plural")], "base_" + k)
                hi = better_high.get(k, True)
                if (va > vb + 0.005) if hi else (va < vb - 0.005):
                    wins.append(k)
                elif (va < vb - 0.005) if hi else (va > vb + 0.005):
                    losses.append(k)
            verdict = "dominates" if wins and not losses else (
                "trade-off" if wins and losses else "dominated or equal")
            p(f"  {a:<12} vs {b:<12} {verdict:<20} better: {', '.join(wins) or '—'};  "
              f"worse: {', '.join(losses) or '—'}")
    p("")

    p("RESILIENCE — regional job loss: shock-caused deprivation-months per shocked household")
    p(f"  {'config':<13}" + "".join(f"{sc:>13}" for sc in SCEN))
    for cname in BASE_CONFIGS:
        p(f"  {cname:<13}" + "".join(f"{mean(R[('B', cname, sc)], 'excess'):>13.1f}"
                                     for sc in SCEN))
    p("")

    p("REVERSIBILITY — 5% step out of paid work by choice for 12 months, then return to "
      "their usual behaviour.\n  caused = deprivation-months caused per explorer; lasting = "
      "extra share still deprived at month 60;\n  way back = share of explorers secure and "
      "in paid work or a chosen path at month 36 (vs not exploring);\n  employed@36 = "
      "change in the share in paid work at month 36.")
    p(f"  {'config':<13}{'scenario':<13}{'caused':>9}{'lasting':>9}{'way back':>18}"
      f"{'employed@36':>13}")
    for cname in BASE_CONFIGS:
        for sc in SCEN:
            rs = R[("E", cname, sc)]
            wb = f"{mean(rs, 'back36_abs'):.0%} ({mean(rs, 'back36'):+.0%})"
            p(f"  {cname:<13}{sc:<13}{mean(rs, 'excess'):>9.1f}{mean(rs, 'lasting'):>9.0%}"
              f"{wb:>18}{mean(rs, 'emp36'):>+13.0%}")
    p("")

    p("  Robustness, plural scenario with weak scarring (0.25 for finding and keeping jobs):")
    for cname in BASE_CONFIGS:
        rs = R[("EW", cname)]
        wb = f"{mean(rs, 'back36_abs'):.0%} ({mean(rs, 'back36'):+.0%})"
        p(f"  {cname:<13}{'plural, weak':<13}{mean(rs, 'excess'):>9.1f}"
          f"{mean(rs, 'lasting'):>9.0%}{wb:>18}{mean(rs, 'emp36'):>+13.0%}")
    p("")

    p("ADMINISTRATIVE FRICTION (plural scenario, 5% job loss). Help reduces each person's "
      "procedural burden by 60%.\n  non-take-up = eligible person-months not claimed; caused "
      "= shock-caused deprivation-months, by friction-sensitivity third.")
    p(f"  {'config':<13}{'help':>6}{'non-take-up':>13}{'caused, low friction':>22}"
      f"{'caused, high friction':>23}")
    for cname in ("Conditional", "Family"):
        for h in (0.0, 0.6):
            rs = R[("H", cname, h)]
            p(f"  {cname:<13}{h:>6.0%}{mean(rs, 'nontake'):>13.1%}"
              f"{mean(rs, 'excess_loF'):>22.1f}{mean(rs, 'excess_hiF'):>23.1f}")


def plot_dimensions(R, path):
    import matplotlib.pyplot as plt
    ink, ink2 = "#191919", "#666666"
    scol = {"off": "#257de0", "pessimistic": "#f47230", "plural": "#00b894",
            "optimistic": "#f2a600"}
    dims = ["secure", "employed", "hours", "agency", "involuntary", "strain"]
    fig, axes = plt.subplots(1, len(dims), figsize=(18, 4.2), dpi=130)
    names = list(BASE_CONFIGS)
    x = np.arange(len(names))
    w_ = 0.2
    for ax, k in zip(axes, dims):
        for i, sc in enumerate(SCEN):
            vals = [mean(R[("B", c, sc)], "base_" + k) for c in names]
            if k != "hours":
                vals = [v * 100 for v in vals]
            ax.bar(x + (i - 1.5) * w_, vals, width=w_ - 0.02, color=scol[sc], label=sc)
        ax.set_xticks(x, names, fontsize=8.5, color=ink)
        ax.set_title(DIM_LABEL[k] + ("" if k == "hours" else " (%)"), loc="left",
                     fontsize=9.5, color=ink)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#cccccc")
        ax.tick_params(colors=ink2, labelsize=8)
        ax.tick_params(axis="x", length=0)
        ax.grid(axis="y", color="#eeeeee", lw=0.8)
        ax.set_axisbelow(True)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, [f"responses to security: {x}" if i == 0 else x for i, x in enumerate(l)],
               loc="upper right", ncol=4, frameon=False, fontsize=8.5, labelcolor=ink)
    fig.suptitle("Human conditions without shocks, by configuration and assumed responses "
                 "to security (simulated; lower is better for the last two;\n'off' = v0.3.1 "
                 "people, for whom job fit is not modelled)",
                 x=0.01, ha="left", fontsize=10.5, color=ink)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(path)


def plot_reversibility(R, path):
    import matplotlib.pyplot as plt
    ink, ink2 = "#191919", "#666666"
    scol = {"off": "#257de0", "pessimistic": "#f47230", "plural": "#00b894",
            "optimistic": "#f2a600"}
    names = list(BASE_CONFIGS)
    x = np.arange(len(names))
    w_ = 0.2
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.4), dpi=130)
    for i, sc in enumerate(SCEN):
        a1.bar(x + (i - 1.5) * w_, [mean(R[("E", c, sc)], "excess") for c in names],
               width=w_ - 0.02, color=scol[sc], label=sc)
        a2.bar(x + (i - 1.5) * w_, [mean(R[("E", c, sc)], "back36_abs") * 100 for c in names],
               width=w_ - 0.02, color=scol[sc], label=sc)
    a1.set_title("Cost of exploring: deprivation-months caused per explorer", loc="left",
                 fontsize=10, color=ink)
    a2.set_title("Way back open: explorers secure and in work or a chosen path at month 36 (%)",
                 loc="left", fontsize=10, color=ink)
    a2.set_ylim(0, 100)
    for ax in (a1, a2):
        ax.set_xticks(x, names, fontsize=9, color=ink)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#cccccc")
        ax.tick_params(colors=ink2, labelsize=8.5)
        ax.tick_params(axis="x", length=0)
        ax.grid(axis="y", color="#eeeeee", lw=0.8)
        ax.set_axisbelow(True)
    a1.legend(frameon=False, fontsize=8, labelcolor=ink, title="responses to security",
              title_fontsize=8)
    fig.suptitle("Reversibility: 5% step out of paid work by choice for a year (simulated)",
                 x=0.01, ha="left", fontsize=11, color=ink)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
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

    reg = regression_test()
    R = experiments(a.n, a.seeds, a.jobs)
    sys.stdout = Tee("v04_results.txt")
    report(R, a.seeds, reg)
    plot_dimensions(R, "v04_human_conditions.png")
    plot_reversibility(R, "v04_reversibility.png")
    print("\nSaved v04_results.txt, v04_human_conditions.png, v04_reversibility.png")
