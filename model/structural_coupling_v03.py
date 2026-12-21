"""
Structural Coupling and Vulnerability — pilot model v0.3  (scarcity and competition)

Central question
    When opportunities are scarce, do interventions create employment, improve its
    allocation, or merely redistribute scarcity?

New in v0.3 (v0.2.2 stays the frozen measurement baseline; see DESIGN_LOG.md)
1. VACANCIES PER REGION and an urn-ball matching function:
       expected hires in region r = V_r * (1 - exp(-S_r / V_r)),
   where S_r is the summed individual search intensity of job-seekers. With many
   vacancies everyone finds work at their own rate (exactly v0.2.2); with few, hires
   approach V_r and are shared in proportion to search intensity, so one person's
   better search takes a share from others (displacement).
2. FIVE LABOUR SETTINGS
   unlimited             no vacancy constraint: regression test, reproduces v0.2.2
   limited               jobs destroyed by a regional shock never return
   recovering            destroyed jobs return as vacancies at 5% of the gap per month
                         (= pessimistic opportunity creation)
   creation, neutral     + secure, capable unemployed people start activities: 1%/month
   creation, optimistic  + the same at 3%/month
   "Secure" = no income or housing deprivation; "capable" = capacity > 0.6. Whether
   security enables initiative is exactly the contested assumption, so it is a
   scenario, not a finding.
3. EMPLOYMENT SUPPORT SEPARATED FROM FINANCIAL ENTITLEMENT
   - compulsory activation boosts only people who receive the benefit and comply;
     losing entitlement (barred) also removes activation (fixes a v0.2.2 gap found
     by ChatGPT);
   - voluntary support is a service of its own: offered to recipients only or to all
     unemployed people, with an uptake rate and a cost per participant-month
     (0.05 of monthly need), reported separately from transfers.
4. WHO GAINS AND WHO LOSES: employment-months of shocked and non-shocked households,
   total employment, total deprivation, transfers and support costs, and the
   displacement share (jobs lost by others per job gained by shocked households).
   Shock-caused deprivation is also split by capacity third (distribution).

Usage
    python3 structural_coupling_v03.py               # all experiments (~1-2 min, 2 cores)
    python3 structural_coupling_v03.py --quick       # n=2000, 4 seeds
    python3 structural_coupling_v03.py --jobs 16
    python3 structural_coupling_v03.py --rules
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

    def eff(w: "World", m: Mask) -> None:
        w.claim[m] += lvl
        if req:
            w.activated[m] = True               # compulsory activation of compliers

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
                effect=eff, or_else=or_else)


def income_floor_rule(level: float) -> Rule:
    def eff(w, m):
        w.claim[m] += np.maximum(0, level - w.earn[m])
    return Rule("Income floor", "Every resident", "may",
                f"have income topped up to {level:.0%} of need", "always", "—",
                ALL, ALL, eff)


def housing_allowance_rule() -> Rule:
    def eff(w, m):
        gap = np.maximum(0, NEED - w.earn - w.claim)
        w.claim[m] += np.minimum(RENT, gap)[m]
    return Rule("Housing allowance", "Every resident", "may",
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
                lambda w: ~w.evicted, lambda w: w.unmet <= 0.2, pay, default)


def health_rule(universal: bool) -> Rule:
    def eff(w, m):
        w.care_access[m] = True
    return Rule("Health care", "Every resident", "may", "receive health care",
                "always" if universal else "they are employed (insurance through work)",
                "—" if universal else "slower recovery of health", ALL,
                ALL if universal else (lambda w: w.employed), eff)


# ---------------------------------------------------------------------------
# Configurations and labour settings
# ---------------------------------------------------------------------------
CONDITIONAL = dict(
    benefit_level=0.65, wait=1, asset_limit=1.0, compliance_required=True,
    sanctions=True, sanction_months=3, activation_boost=1.0,
    income_floor=0.0, housing_allowance=False, evict_after=2.0,
    universal_health=False, minimal_assistance=0.0, kin_obligation=False,
    fiscal_capacity=0.30, rehouse_base=0.03,
    # voluntary employment support (separate from financial entitlement)
    support_service="none", support_boost=1.0, support_uptake=1.0, support_cost=0.05,
    # labour market
    labour_mode="unlimited", vac_rate=0.03, recovery_rate=0.05, initiative_rate=0.0,
    # work disincentive of benefits: job-finding x (1 - disincentive * replacement rate)
    disincentive=0.0,
    # scarring: how much current health/capacity (vs baseline) drive job-finding; 1 = full
    scarring=1.0)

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
    "creation, neutral": {"labour_mode": "recovering", "initiative_rate": 0.01},
    "creation, optimistic": {"labour_mode": "recovering", "initiative_rate": 0.03},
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

    def rules(self) -> list[Rule]:
        return self.transfer + self.informal + self.housing + self.health


# ---------------------------------------------------------------------------
# World
# ---------------------------------------------------------------------------
class World:
    def __init__(self, n: int, cfg: Config, rng: np.random.Generator, pop: dict,
                 rng2: np.random.Generator):
        self.n, self.cfg, self.rng, self.rng2 = n, cfg, rng, rng2
        f = cfg.f
        idx = np.arange(n)
        self.kin = idx // KIN_SIZE
        self.region = self.kin // KIN_PER_REGION
        self.n_kin = int(self.kin.max()) + 1
        self.n_reg = int(self.region.max()) + 1
        fr = pop["fragility"]
        # main random stream: identical draws to v0.2.2 (same people, regression-safe)
        self.wage = 1.0 + rng.lognormal(np.log(0.30), 0.5, n)
        self.h0 = np.clip(rng.beta(12, 2, n) - fr, 0.45, 1.0)
        self.c0 = np.clip(rng.beta(12, 2, n) - fr, 0.45, 1.0)
        self.save_rate = rng.uniform(0.2, 0.5, n)
        self.savings = rng.exponential(1.0, n) * pop["savings_scale"]
        self.thr = np.stack([0.10 + rng.normal(0, 0.02, n),
                             0.50 + rng.normal(0, 0.03, n),
                             0.60 + rng.normal(0, 0.03, n),
                             0.50 + rng.normal(0, 0.03, n)], axis=1)
        # second stream for v0.3 mechanisms
        self.support_prop = rng2.random(n)
        self.employed = np.ones(n, bool)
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
        self.treat = np.zeros(n, bool)          # targeted support (displacement probe)
        self.last_claim = np.zeros(n)
        z = lambda: np.zeros(n)  # noqa: E731
        self.earn, self.claim, self.unmet = z(), z(), z()
        self.kin_in, self.kin_out, self.kin_step, self.care_step = z(), z(), z(), z()
        self.state_cost = 0.0
        self.support_cost = 0.0
        size = np.bincount(self.region, minlength=self.n_reg).astype(float)
        if f["labour_mode"] == "unlimited":
            self.vac = None
        else:
            self.vac = f["vac_rate"] * size
            self.target = size + self.vac        # jobs + open vacancies the region sustains

    def deprived(self) -> np.ndarray:
        vals = np.stack([-self.unmet, self.house, self.health, self.cap], axis=1)
        return vals < self.thr * np.array([-1, 1, 1, 1])

    def step(self) -> None:
        n, f, cfg = self.n, self.cfg.f, self.cfg
        u_sep, u_find, u_comp, u_house = (self.rng.random(n) for _ in range(4))
        u_init = self.rng2.random(n)

        # 1. labour market
        p_sep = (0.003 + 0.25 * np.clip(0.6 - self.health, 0, None)
                 + 0.20 * np.clip(0.5 - self.cap, 0, None) + 0.03 * self.evicted)
        boost = (np.where(self.activated, f["activation_boost"], 1.0)
                 * np.where(self.supported, f["support_boost"], 1.0))
        if f["disincentive"] > 0:
            repl = np.minimum(1.0, self.last_claim / self.wage)
            boost = boost * (1 - f["disincentive"] * repl * (~self.employed))
        sc = f["scarring"]
        ability = (1 - sc) * self.c0 * self.h0 + sc * self.cap * self.health
        p_ind = np.clip(0.25 * ability * self.demand * boost, 0, 1)
        seekers = ~self.employed
        sep = self.employed & (u_sep < p_sep)
        if self.vac is None:
            p_find = p_ind
        else:
            S_r = np.bincount(self.region, p_ind * seekers, minlength=self.n_reg)
            V = self.vac
            H = np.where(V > 0, V * (1 - np.exp(-S_r / np.maximum(V, 1e-12))), 0.0)
            scale = np.divide(H, S_r, out=np.zeros_like(H), where=S_r > 0)
            p_find = np.clip(p_ind * scale[self.region], 0, 1)
        found = seekers & (u_find < p_find)
        init = np.zeros(n, bool)
        if f["initiative_rate"] > 0:            # secure, capable people create activities
            eligible = (seekers & ~found & (self.unmet <= self.thr[:, 0])
                        & ~self.evicted & (self.arrears == 0) & (self.cap > 0.6))
            init = eligible & (u_init < f["initiative_rate"])
        self.employed = (self.employed & ~sep) | found | init
        if self.vac is not None:
            nr = self.n_reg
            hires = np.bincount(self.region, found, minlength=nr)
            seps = np.bincount(self.region, sep, minlength=nr)
            self.vac = np.maximum(0, self.vac - hires) + seps      # separations are refilled
            self.target += np.bincount(self.region, init, minlength=nr)
            emp_r = np.bincount(self.region, self.employed, minlength=nr)
            missing = np.maximum(0, self.target - emp_r - self.vac)
            self.vac += f["recovery_rate"] * missing                # destroyed jobs return
        self.spell = np.where(self.employed, 0, self.spell + 1)
        self.sanction = np.maximum(0, self.sanction - 1)
        self.demand = np.minimum(1.0, self.demand + 0.04)
        self.complied = u_comp < 1 / (1 + np.exp(-12 * (self.cap - 0.5)))
        self.activated[:] = False

        # 2. formal transfers
        self.earn = self.wage * self.employed
        self.claim = np.zeros(n)
        for r in cfg.transfer:
            r.apply(self)
        bar = self.barred > 0                    # no entitlement: no transfers, no activation
        self.claim[bar] = 0
        self.activated[bar] = False
        self.barred = np.maximum(0, self.barred - 1)
        # voluntary employment support: a service, separate from entitlement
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
        budget = f["fiscal_capacity"] * n * NEED
        if self.claim.sum() > budget:
            self.claim *= budget / self.claim.sum()
        self.state_cost = self.claim.sum()
        self.last_claim = self.claim.copy()

        # 3. informal transfers (after rationing)
        for a in (self.kin_in, self.kin_out, self.kin_step, self.care_step):
            a[:] = 0
        for r in cfg.informal:
            r.apply(self)

        # 4. household budget
        gap = NEED - (self.earn + self.claim + self.kin_in - self.kin_out)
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
# Disturbance: job loss, idiosyncratic or regional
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
    w.employed[S] = False
    mode = w.cfg.f["labour_mode"]
    hit = np.unique(w.region[S])
    if mode == "unlimited":
        if kind == "correlated":
            w.demand[np.isin(w.region, hit)] = 0.4
        return
    # jobs held by shocked people are destroyed (not turned into vacancies)
    destroyed = np.bincount(w.region, S, minlength=w.n_reg).astype(float)
    if kind == "correlated":
        cut = np.zeros(w.n_reg)
        cut[hit] = 0.6 * w.vac[hit]              # open vacancies in hit regions also vanish
        w.vac -= cut
        if mode == "limited":                    # permanent loss of local opportunities
            w.target -= destroyed + cut


# ---------------------------------------------------------------------------
# Twin runs
# ---------------------------------------------------------------------------
class Tracker:
    def __init__(self, n: int):
        self.dep = np.zeros((n, D))
        self.emp = np.zeros(n)
        self.state = self.support = 0.0
        self.last = np.zeros((n, D), bool)
        self.unemp: list[float] = []

    def record(self, w: World) -> None:
        self.last = w.deprived()
        self.dep += self.last
        self.emp += w.employed
        self.state += w.state_cost
        self.support += w.support_cost
        self.unemp.append(1 - w.employed.mean())


def twin(features: dict, pop: dict, kind: str, n: int, seed: int,
         horizon: int = 60, burn_in: int = 24) -> dict:
    w = World(n, Config("x", features), np.random.default_rng(seed), pop,
              np.random.default_rng(30_000 + seed))
    for _ in range(burn_in):
        w.step()
    S = choose_shocked(w, kind, np.random.default_rng(10_000 + seed))
    half = np.random.default_rng(20_000 + seed).random(n) < 0.5
    T, U = S & half, S & ~half                   # treated / untreated shocked (probe design)
    w.treat = T
    base = copy.deepcopy(w)
    job_loss(w, S, kind)
    tb, ts = Tracker(n), Tracker(n)
    for _ in range(horizon):
        base.step()
        w.step()
        tb.record(base)
        ts.record(w)
    dd = ts.dep - tb.dep
    q1, q2 = np.quantile(w.c0, [1 / 3, 2 / 3])
    low, high = S & (w.c0 <= q1), S & (w.c0 > q2)
    O = ~S
    return dict(
        excess=dd[S].sum(1).mean(),
        lasting=ts.last[S].any(1).mean() - tb.last[S].any(1).mean(),
        others=dd[O].sum() / S.sum(),
        abs_low=ts.dep[low].sum(1).mean(), abs_high=ts.dep[high].sum(1).mean(),
        dep_all=ts.dep.sum(1).mean(), dep_all_base=tb.dep.sum(1).mean(),
        emp_all=ts.emp.mean(), emp_S=ts.emp[S].mean(), emp_O=ts.emp[O].mean(),
        n_S=int(S.sum()), n_O=int(O.sum()),
        emp_T=ts.emp[T].mean(), emp_U=ts.emp[U].mean(), n_T=int(T.sum()), n_U=int(U.sum()),
        cost_transfers=ts.state / n, cost_support=ts.support / n,
        unemp=np.array(ts.unemp), unemp_base=np.array(tb.unemp))


def _twin_star(args):
    return twin(*args)


def run_grid(spec, n, seeds, procs):
    jobs, keys = [], []
    for key, f, pop, kind in spec:
        for s in range(seeds):
            jobs.append((f, pop, kind, n, s))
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
INTERVENTIONS = [
    ("Compulsory activation x1.5", {"activation_boost": 1.5}),
    ("Voluntary support x1.5, all unemployed", {"compliance_required": False,
                                                "support_service": "all_unemployed",
                                                "support_boost": 1.5}),
    ("Voluntary support x1.5, 50% uptake", {"compliance_required": False,
                                            "support_service": "all_unemployed",
                                            "support_boost": 1.5, "support_uptake": 0.5}),
    ("Voluntary support x1.5, recipients only", {"compliance_required": False,
                                                 "support_service": "recipients",
                                                 "support_boost": 1.5}),
    ("No compliance requirement", {"compliance_required": False}),
    ("Benefit 95% of need", {"benefit_level": 0.95}),
    ("Housing allowance", {"housing_allowance": True}),
    ("Replace benefit with 60% floor *", {"benefit_level": 0.0, "income_floor": 0.60}),
]
# displacement probes: support for a random half of the shocked only; the untreated half
# are their direct competitors (the design of randomised job-search displacement studies)
PROBES = [
    ("Probe: support x1.5, half of shocked", {"support_service": "shocked_only",
                                              "support_boost": 1.5}),
    ("Probe: support x2, half of shocked", {"support_service": "shocked_only",
                                            "support_boost": 2.0}),
]
# (disincentive δ, scarring): the last row is where the incentive case should be strongest
DISINCENTIVE = [(0.3, 1.0), (0.6, 1.0), (0.6, 0.25), (1.0, 0.0)]
DIS_SET = ["Compulsory activation x1.5", "Voluntary support x1.5, all unemployed",
           "No compliance requirement", "Benefit 95% of need", "Housing allowance",
           "Replace benefit with 60% floor *"]


def experiments(n, seeds, procs):
    spec = []
    for lname, lab in LABOUR.items():
        for cname, feat in BASE_CONFIGS.items():
            for kind in ("idiosyncratic", "correlated"):
                spec.append((("B", lname, cname, kind), {**feat, **lab}, POP_DEFAULT, kind))
        for iname, over in INTERVENTIONS + PROBES:
            spec.append((("C", lname, iname), {**CONDITIONAL, **lab, **over}, POP_DEFAULT,
                         "correlated"))
    lab = LABOUR["recovering"]
    lookup = dict(INTERVENTIONS)
    for dlt in DISINCENTIVE:
        sc = {"disincentive": dlt[0], "scarring": dlt[1]}
        spec.append((("Dbase", dlt), {**CONDITIONAL, **lab, **sc}, POP_DEFAULT, "correlated"))
        for cname in ("Universal", "Family"):
            spec.append((("Dcfg", dlt, cname), {**BASE_CONFIGS[cname], **lab, **sc},
                         POP_DEFAULT, "correlated"))
        for iname in DIS_SET:
            spec.append((("D", dlt, iname), {**CONDITIONAL, **lab, **lookup[iname], **sc},
                         POP_DEFAULT, "correlated"))
    return run_grid(spec, n, seeds, procs)


def regression_test(n=2000, seeds=3):
    """Unlimited vacancies must reproduce v0.2.2 exactly."""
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


def classify(dA, hA, dDep, hDep, base_emp):
    material = 0.01 * base_emp            # 1% of baseline employment-months
    if abs(dA) > hA and dA > material:
        emp = "more employment"
    elif abs(dA) > hA and dA < -material:
        emp = "less employment"
    else:
        emp = "employment ~unchanged"
    dep = "less deprivation" if (abs(dDep) > hDep and dDep < 0) else (
        "more deprivation" if (abs(dDep) > hDep and dDep > 0) else "deprivation ~unchanged")
    return f"{emp}; {dep}"


def central_rows(R, base, keys_names):
    rows = []
    for key, iname in keys_names:
        rs = R[key]
        dS, hS = paired(rs, base, "emp_S")
        dO, hO = paired(rs, base, "emp_O")
        dA, hA = paired(rs, base, "emp_all")
        dD, hD = paired(rs, base, "dep_all")
        dc = (mean(rs, "cost_transfers") + mean(rs, "cost_support")
              - mean(base, "cost_transfers") - mean(base, "cost_support"))
        rows.append((iname, dS, hS, dO, hO, dA, hA, dD, hD, dc,
                     mean(rs, "n_S"), mean(rs, "n_O")))
    return rows


def print_central(rows, base):
    p = print
    p(f"  {'intervention':<42}{'Δemp shocked':>13}{'Δemp others':>12}{'Δemp all':>10}"
      f"{'Δdep [95% CI]':>24}{'Δcost':>8}   reading")
    for iname, dS, hS, dO, hO, dA, hA, dD, hD, dc, nS, nO in rows:
        p(f"  {iname:<42}{dS:>+13.2f}{dO:>+12.2f}{dA:>+10.2f}"
          f"{f'{dD:+.2f} [{dD - hD:+.2f},{dD + hD:+.2f}]':>24}{dc:>+8.2f}   "
          f"{classify(dA, hA, dD, hD, mean(base, 'emp_all'))}")


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
def report(R, seeds, reg):
    p = print
    p(f"Structural coupling v0.3 — {seeds} seeds; [ ] = 95% CI of paired differences. "
      "Simulated.\n")
    if reg is None:
        p("REGRESSION TEST: structural_coupling_v022.py not found next to this file; skipped.\n")
    else:
        p(f"REGRESSION TEST (unlimited vacancies vs v0.2.2, 3 configs x 2 shocks x 3 seeds): "
          f"max |difference| = {reg:.2e}  -> {'PASS' if reg < 1e-9 else 'FAIL'}\n")

    p("LABOUR SETTINGS x CONFIGURATIONS — job loss to 5% (idiosyncratic) or ~40% by region "
      "(correlated).\n  caused = shock-caused deprivation-months per shocked household; "
      "lasting = extra share still deprived at month 60;\n  unemp@12/@60 = unemployment of "
      "the whole population in the shocked world (undisturbed world at @60 in brackets).")
    p(f"  {'setting':<22}{'config':<13}{'caused idio':>12}{'caused corr':>12}{'lasting':>9}"
      f"{'unemp@12':>10}{'unemp@60':>16}{'others':>8}")
    for lname in LABOUR:
        for cname in BASE_CONFIGS:
            ri, rc = R[("B", lname, cname, "idiosyncratic")], R[("B", lname, cname, "correlated")]
            u, ub = mean(rc, "unemp"), mean(rc, "unemp_base")
            p(f"  {lname:<22}{cname:<13}{mean(ri, 'excess'):>12.1f}{mean(rc, 'excess'):>12.1f}"
              f"{mean(rc, 'lasting'):>9.0%}{u[11]:>10.1%}{f'{u[-1]:.1%} ({ub[-1]:.1%})':>16}"
              f"{mean(rc, 'others'):>8.1f}")
    p("  others = shock-caused deprivation-months among NOT-shocked households per shocked "
      "household.\n")

    p("CENTRAL QUESTION — interventions added to Conditional, regional job loss. Changes vs "
      "Conditional in the same setting,\n  measured in the shocked world over 60 months. emp = "
      "employment-months per household (shocked / others / all);\n  dep = deprivation-months "
      "per household, whole population; cost = transfers + support per household (months of "
      "need).\n  Rules apply to everyone, so 'others' are treated too; displacement is "
      "measured separately with probes (below).")
    for lname in LABOUR:
        base = R[("B", lname, "Conditional", "correlated")]
        p(f"\n  [{lname}]  baseline: dep {mean(base, 'dep_all'):.1f}, emp all "
          f"{mean(base, 'emp_all'):.1f}, cost "
          f"{mean(base, 'cost_transfers') + mean(base, 'cost_support'):.2f}")
        rows = central_rows(R, base, [(("C", lname, i), i) for i, _ in INTERVENTIONS])
        print_central(rows, base)
    p("\n  * replaces the benefit rule. Support costs 0.05 of monthly need"
      "\n  per participant-month. Boosts are assumptions, "
      "not evidence; whether security enables initiative is a scenario.\n  No work "
      "disincentive in this block (see next).\n")

    p("DISPLACEMENT PROBES (regional job loss, Conditional + support for a random half of the "
      "shocked only).\n  Employment-months per household vs Conditional. displaced = jobs lost by "
      "untreated shocked + others per job gained by\n  the treated (0% = pure creation or "
      "better matching, 100% = pure redistribution).")
    p(f"  {'setting':<22}{'probe':<38}{'Δ treated':>11}{'Δ untreated':>13}{'Δ others':>10}"
      f"{'Δ all':>8}{'displaced':>11}")
    for lname in LABOUR:
        base = R[("B", lname, "Conditional", "correlated")]
        for pname, _ in PROBES:
            rs = R[("C", lname, pname)]
            dT, hT = paired(rs, base, "emp_T")
            dU, hU = paired(rs, base, "emp_U")
            dO, hO = paired(rs, base, "emp_O")
            dA, _ = paired(rs, base, "emp_all")
            nT, nU, nO = mean(rs, "n_T"), mean(rs, "n_U"), mean(rs, "n_O")
            if dT > hT and dT > 0:
                lost = -(min(dU, 0) * nU + min(dO, 0) * nO)
                dsp = f"{lost / (dT * nT):>11.0%}"
            else:
                dsp = f"{'—':>11}"
            p(f"  {lname:<22}{pname:<38}{f'{dT:+.2f}±{hT:.2f}':>11}{f'{dU:+.2f}±{hU:.2f}':>13}"
              f"{dO:>+10.2f}{dA:>+8.2f}{dsp}")
    p("  '—' = no significant gain for the treated. ± = 95% CI.\n")

    p("WORK-DISINCENTIVE AND SCARRING SCENARIOS (recovering setting, regional job loss).\n"
      "  Job-finding of unemployed people x (1 - δ x replacement rate), replacement = last "
      "month's transfers / own wage.\n  scarring = weight of current (vs baseline) health and "
      "capacity in job-finding: 1 = deprivation fully damages\n  job prospects (used above), "
      "0.25 = mostly not. δ = 0 and scarring = 1 above.")
    for dlt in DISINCENTIVE:
        base = R[("Dbase", dlt)]
        p(f"\n  [δ = {dlt[0]}, scarring = {dlt[1]}]  Conditional baseline: dep {mean(base, 'dep_all'):.1f}, emp all "
          f"{mean(base, 'emp_all'):.1f}.   Universal: dep "
          f"{mean(R[('Dcfg', dlt, 'Universal')], 'dep_all'):.1f}, emp all "
          f"{mean(R[('Dcfg', dlt, 'Universal')], 'emp_all'):.1f}.   Family: dep "
          f"{mean(R[('Dcfg', dlt, 'Family')], 'dep_all'):.1f}, emp all "
          f"{mean(R[('Dcfg', dlt, 'Family')], 'emp_all'):.1f}")
        rows = central_rows(R, base, [(("D", dlt, i), i) for i in DIS_SET])
        print_central(rows, base)
    p("")

    p("DISTRIBUTION — deprivation-months of shocked households in the shocked world, change vs "
      "Conditional, by capacity third")
    p(f"  {'setting':<22}{'intervention':<42}{'lowest third':>14}{'highest third':>15}")
    for lname in ("limited", "recovering", "creation, optimistic"):
        base = R[("B", lname, "Conditional", "correlated")]
        for iname in ("Compulsory activation x1.5", "Voluntary support x1.5, all unemployed",
                      "Replace benefit with 60% floor *"):
            rs = R[("C", lname, iname)]
            dl, hl = paired(rs, base, "abs_low")
            dh, hh = paired(rs, base, "abs_high")
            p(f"  {lname:<22}{iname:<42}{f'{dl:+.1f}±{hl:.1f}':>14}{f'{dh:+.1f}±{hh:.1f}':>15}")


def plot_unemployment(R, path):
    import matplotlib.pyplot as plt
    ink, ink2 = "#191919", "#666666"
    colors = {"Conditional": "#257de0", "Universal": "#f47230", "Family": "#00b894"}
    fig, axes = plt.subplots(1, len(LABOUR), figsize=(17, 4.2), dpi=130, sharey=True)
    ymax = max(mean(R[("B", l, c, "correlated")], "unemp").max()
               for l in LABOUR for c in BASE_CONFIGS) * 100 * 1.1
    for ax, lname in zip(axes, LABOUR):
        for cname, col in colors.items():
            u = mean(R[("B", lname, cname, "correlated")], "unemp") * 100
            ax.plot(np.arange(1, len(u) + 1), u, color=col, lw=2, label=cname)
        ax.set_ylim(0, ymax)
        ax.set_title(lname, loc="left", fontsize=10.5, color=ink)
        ax.set_xlabel("months after regional job loss", fontsize=8.5, color=ink2)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#cccccc")
        ax.tick_params(colors=ink2, labelsize=8.5)
        ax.grid(axis="y", color="#eeeeee", lw=0.8)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("unemployment, whole population (%)", fontsize=9, color=ink2)
    axes[0].legend(frameon=False, fontsize=8.5, labelcolor=ink)
    fig.suptitle("Unemployment after a regional job loss under five labour-market settings "
                 "(simulated)", x=0.01, ha="left", fontsize=11, color=ink)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path)


def plot_scarcity(R, path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    ink, ink2 = "#191919", "#666666"
    names = [i for i, _ in INTERVENTIONS]
    labs = list(LABOUR)
    dep = np.zeros((len(names), len(labs)))
    emp = np.zeros_like(dep)
    for j, lname in enumerate(labs):
        base = R[("B", lname, "Conditional", "correlated")]
        b = mean(base, "dep_all")
        for i, iname in enumerate(names):
            rs = R[("C", lname, iname)]
            d, _ = paired(rs, base, "dep_all")
            dep[i, j] = -d / b * 100
            e, _ = paired(rs, base, "emp_all")
            emp[i, j] = e / mean(base, "emp_all") * 100
    div = LinearSegmentedColormap.from_list(
        "d", [(0, "#9e1f20"), (0.25, "#ec4647"), (0.5, "#efefef"), (0.75, "#338ced"),
              (1, "#0f4a96")])
    fig, axes = plt.subplots(1, 2, figsize=(16, 5.4), dpi=130)
    for ax, M, vmax, title in (
            (axes[0], dep, 100, "Less deprivation, whole population (% vs Conditional)"),
            (axes[1], emp, 20, "More employment, whole population (% vs Conditional)")):
        ax.imshow(M, cmap=div, vmin=-vmax, vmax=vmax, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                v = M[i, j]
                ax.text(j, i, f"{v:+.0f}%" if abs(v) >= 0.5 else "0%", ha="center",
                        va="center", fontsize=9,
                        color="white" if abs(v) > 0.6 * vmax else ink)
        ax.set_xticks(range(len(labs)), [l.replace(", ", ",\n") for l in labs],
                      fontsize=8.5, color=ink2)
        ax.xaxis.tick_top()
        ax.set_yticks(range(len(names)), names if ax is axes[0] else [""] * len(names),
                      fontsize=9, color=ink)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(length=0)
        ax.set_title(title, loc="left", fontsize=10, color=ink, pad=30)
    fig.suptitle("Regional job loss; interventions added to Conditional, by labour-market "
                 "setting. Blue = better. No work disincentive (δ = 0). Simulated.",
                 x=0.01, ha="left", fontsize=10.5, color=ink)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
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
    sys.stdout = Tee("v03_results.txt")
    report(R, a.seeds, reg)
    plot_unemployment(R, "v03_unemployment.png")
    plot_scarcity(R, "v03_scarcity.png")
    print("\nSaved v03_results.txt, v03_unemployment.png, v03_scarcity.png")
