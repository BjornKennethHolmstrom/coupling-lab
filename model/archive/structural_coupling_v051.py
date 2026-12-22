"""
Structural Coupling and Vulnerability — pilot model v0.5.1  (resource accounting)

Questions
    When automation raises productivity, who receives the gain, and what does that do to
    security, freedom, inequality, jobs and the ecological load? Can ecological limits
    feed back into deprivation?

New in v0.5.1 (automation_g = 0 and eco_feedback off reproduce v0.5; see DESIGN_LOG.md)
1. AUTOMATION. Labour productivity rises linearly from 0 to +50% over the 10-year horizon.
   The gain each month = g x the output that current paid hours would produce at base
   productivity.
2. WHO GETS THE GAIN (five scenarios, plus "none" = no automation):
     owners     profit income to the top 10% by wage; owners save 60% of it, so spending,
                and with it labour demand, falls: the sustainable job stock shrinks by
                (1 + 0.4 g) / (1 + g) and surplus jobs are shed (10% of the excess a month)
     wages      wages rise by g (labour demand unchanged: spending grows with output)
     prices     prices of essentials and other goods fall to 1 / (1 + g)
     dividend   the gain is paid out equally to every household (a public dividend)
     hours      the same pay for 1 / (1 + g) of the time: shorter working time
   Profits and dividends are not taxed by the flat earnings tax (a stated simplification).
3. PRICES. Monetary need = price of essentials x (1 - commons provision); every rule,
   budget and the hours choice scale with it (as v0.5 did with commons).
4. ECOLOGICAL ACCOUNTING. Material throughput per household = intensity x (essentials
   bought on the market + discretionary goods bought) + 0.3 x commons provision
   (low-intensity) + 0.2 x g (energy and materials for automation). Discretionary goods =
   unsaved income above need, in real terms. The ceiling is 1.25 per household-month.
   Overshoot depletes resources (2% of the overshoot a month) and depletion raises the
   price of essentials one for one: ecological limits feed back into deprivation.
   "rebound": intensity unchanged by automation; "efficient": intensity / (1 + 0.6 g).
5. NECESSARY LABOUR now uses actual productivity: essentials bought on the market divided
   by (average base wage x (1 + g)), plus commons labour, per person whose needs are met.
6. NEW MEASURES: free time, top-10% share of disposable income, unemployment at year 10,
   throughput, share of months in overshoot, essentials price at year 10.
7. CHECKS (self-review, as ChatGPT could not review this version): regression against
   v0.2.2 and against v0.5; gain accounting (cash gains paid out = gain generated).

Usage
    python3 structural_coupling_v051.py               # all experiments (~4-5 min, 2 cores)
    python3 structural_coupling_v051.py --quick
    python3 structural_coupling_v051.py --jobs 16
Needs structural_coupling_v022.py and structural_coupling_v05.py in the same folder for
the regression tests. Synthetic parameters: results describe the model, not any society.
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
    pays: Optional[Callable[["World"], Mask]] = None   # who would get a positive amount

    def apply(self, w: "World") -> None:
        t = self.target(w)
        if self.complexity > 0 and w.agency_on:
            take = w.takes_up(self.complexity)
            would = t & self.condition(w)
            if self.pays is not None:
                would = would & self.pays(w)
            w.eligible_count += would.sum()
            w.nontake_count += (would & ~take).sum()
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
        w.claim[m] += lvl * w.need_m[m]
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
        w.claim[m] += np.maximum(0, level * w.need_m[m] - w.earn[m])
    return Rule("Income floor", "Every resident", "may",
                f"have income topped up to {level:.0%} of need", "always", "—",
                ALL, ALL, eff, complexity=0.05, pays=lambda w: w.earn < level * w.need_m)


def guarantee_rule(G: float, wd: float) -> Rule:
    """Generic income guarantee: max(0, G - wd x net earnings)."""
    def eff(w, m):
        w.claim[m] += np.maximum(0, G * w.need_m[m] - wd * w.earn[m])
    if wd == 0:
        name, aim, cx = "Basic income", f"receive {G:.0%} of need, whatever they earn", 0.0
    elif wd >= 1:
        name, aim, cx = "Top-up guarantee", f"have income topped up to {G:.0%} of need", 0.15
    else:
        name = f"Tapered guarantee ({wd:.0%})"
        aim, cx = f"receive {G:.0%} of need minus {wd:.0%} of net earnings", 0.15
    return Rule(name, "Every resident", "may", aim, "always", "—", ALL, ALL, eff,
                complexity=cx, pays=lambda w: G * w.need_m - wd * w.earn > 0)


def housing_in_kind_rule() -> Rule:
    def eff(w, m):
        w.claim[m] += RENT
        w.inkind[m] += RENT
    return Rule("Housing provided", "Every resident", "may",
                "live in provided housing (rent paid in kind)", "always", "—",
                ALL, ALL, eff)


def housing_allowance_rule() -> Rule:
    def eff(w, m):
        gap = np.maximum(0, w.need_m - w.earn - w.claim)
        w.claim[m] += np.minimum(RENT, gap)[m]
    return Rule("Housing allowance", "Every resident", "may",
                "have rent covered up to the remaining shortfall",
                "income is below need", "—", ALL,
                lambda w: w.earn + w.claim < w.need_m, eff, complexity=0.25)


def minimal_assistance_rule(level: float, lim: float = 0.5) -> Rule:
    def eff(w, m):
        w.claim[m] += level * w.need_m[m]
    return Rule("Minimal assistance",
                f"Unemployed people with savings below {lim:g} months", "may",
                f"receive {level:.0%} of need", "always", "—",
                lambda w: (~w.employed) & (w.savings < lim), ALL, eff, complexity=0.4)


def kin_rule(give_share=0.6, savings_share=0.2, care_cost=0.5) -> Rule:
    def eff(w: "World", m: Mask) -> None:
        gap = np.maximum(0, w.need_m - w.earn - w.claim)
        surplus = np.maximum(0, w.earn + w.claim - w.need_m)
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
    agency="off", admin_help=0.0, help_cost=0.02,
    # v0.4.1: forms of security, financing, and the hours trade-off
    guarantee=0.0, withdrawal=1.0, inkind_housing=False, tax=0.0,
    hours_model="utility", cons_mix="mixed", pref_mix="default", fit_mix="default",
    time_cost=0.6,
    # v0.5: commons
    commons="off", commons_access="open", commons_seed=0.0, automation=False,
    commons_max=0.5, horizon=60,
    commons_build=36.0, commons_maint=0.25,     # FTE-months per unit built; FTE per unit
    # v0.5.1: automation, ownership of gains, ecology
    automation_g=0.0, ownership="none", owner_saving=0.6, burn_in=24,
    eco_mode="rebound", eco_feedback=False, eco_ceiling=1.25)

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
# v0.4.1: productivity of the economy relative to basic need
ECONOMIES = {"lean": POP_DEFAULT, "affluent": {**POP_DEFAULT, "wage_scale": 2.0}}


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
        if f["inkind_housing"]:
            self.transfer.append(housing_in_kind_rule())
        if f["guarantee"] > 0:
            self.transfer.append(guarantee_rule(f["guarantee"], f["withdrawal"]))
        self.informal = [kin_rule()] if f["kin_obligation"] else []
        self.housing = [rent_rule(f["evict_after"])]
        self.health = [health_rule(f["universal_health"])]
        # what the rules guarantee someone in work (for hours choice)
        self.in_work_guarantee = (f["income_floor"]
                                  + (RENT if f["housing_allowance"] else 0.0))
        # would someone stay secure after leaving a job? (for refusing/quitting)
        self.out_of_work_guarantee = (self.in_work_guarantee + f["guarantee"]
                                      + (RENT if f["inkind_housing"] else 0.0))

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
        self.wage = (1.0 + rng.lognormal(np.log(0.30), 0.5, n)) * pop.get("wage_scale", 1.0)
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
        # v0.4.1 traits (drawn after the v0.4 traits, so those stay identical)
        self.cons_m = rng3.choice([0.2, 1.0, 3.0], p=CONS_MIXES[f["cons_mix"]], size=n)
        # intrinsic value of paid work: how much one misses work below one's preferred hours
        self.work_value = rng3.choice([0.0, 0.5, 1.5], p=[0.3, 0.4, 0.3], size=n)
        if f["pref_mix"] == "mostly full-time":
            self.pref_hours = rng3.choice([1.0, 0.6, 0.3], p=[0.80, 0.15, 0.05], size=n)
        else:
            rng3.random(n)                       # keep the stream aligned
        if f["fit_mix"] == "better fit":
            self.fit_base = rng3.beta(5, 2, n)
            self.job_fit = np.clip(self.fit_base + 0.1, 0, 1)
        else:
            rng3.random(n)
        self.h_free = self.pref_hours.copy()
        self.want_work = np.ones(n, bool)
        self.h_choice = np.ones(n)
        # v0.5 trait: share of free time a person likes to give to shared work
        self.disposition = rng3.choice([0.0, 0.2, 0.5], p=[0.35, 0.40, 0.25], size=n)
        self.contrib = np.zeros(n)
        self.contrib_avg = np.zeros(n)
        self.prov = np.zeros(n)
        self.need_m = np.full(n, NEED)
        self.commons_on = f["commons"] != "off"
        size = np.bincount(self.region, minlength=self.n_reg).astype(float)
        self.K = np.zeros(self.n_reg)                       # mature commons (need-units/month)
        self.I = f["commons_seed"] * size                   # immature stock (seeded)
        self.commons_labour = 0.0
        # v0.5.1 state
        self.month = 0
        self.g = 0.0
        self.wfac = self.hfac = self.p_e = self.p_d = self.D = 1.0
        self.eco_price = 1.0
        self.depletion = 0.0
        self.throughput = self.overshoot = 0.0
        self.owner = self.wage >= np.quantile(self.wage, 0.9)
        self.profit = np.zeros(n)
        self.dividend = np.zeros(n)
        self.unearned = np.zeros(n)
        self.gain = self.gain_paid = 0.0
        self.resources = np.zeros(n)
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
        self.tax_rev = 0.0
        self.inkind = np.zeros(n)
        self.emtr = np.zeros(n)
        self.overhire = self.slot_excess = 0.0
        self.eligible_count = self.nontake_count = 0
        size = np.bincount(self.region, minlength=self.n_reg).astype(float)
        if f["labour_mode"] == "unlimited":
            self.vac = None
        else:
            self.vac = f["vac_rate"] * size
            self.target = size + self.vac
            self.target_base = self.target.copy()
            self.init_added = np.zeros(self.n_reg)

    # ----- helpers --------------------------------------------------------
    def takes_up(self, complexity: float) -> Mask:
        burden = self.friction * complexity * (1 - self.cfg.f["admin_help"])
        return self.u_take >= burden

    def secure(self) -> Mask:
        return (self.unmet <= self.thr[:, 0]) & ~self.evicted & (self.arrears == 0)

    # ----- commons (v0.5) -------------------------------------------------
    def eligible(self) -> Mask:
        if self.cfg.f["commons_access"] == "members":
            return self.contrib_avg >= 0.02          # contributed in the past year
        return np.ones(self.n, bool)

    def update_provision(self) -> None:
        el = self.eligible()
        n_el = np.bincount(self.region, el, minlength=self.n_reg).astype(float)
        per = np.divide(self.K, n_el, out=np.zeros(self.n_reg), where=n_el > 0)
        per = np.minimum(per, self.cfg.f["commons_max"])
        self.prov = np.where(el, per[self.region], 0.0)

    def update_economy(self) -> None:
        f = self.cfg.f
        g = 0.0
        if f["automation_g"] > 0:
            g = f["automation_g"] * min(1.0, max(0.0, (self.month - f["burn_in"])
                                                     / f["horizon"]))
        self.g = g
        own = f["ownership"]
        self.wfac = 1 + g if own == "wages" else 1.0
        self.hfac = 1 / (1 + g) if own == "hours" else 1.0
        pf = 1 / (1 + g) if own == "prices" else 1.0
        self.p_e = pf * self.eco_price
        self.p_d = pf
        s_o = f["owner_saving"]
        self.D = (1 + g * (1 - s_o)) / (1 + g) if own == "owners" else 1.0

    def update_ecology(self) -> None:
        f = self.cfg.f
        g = self.g
        theta = 1.0 if f["eco_mode"] == "rebound" else 1.0 / (1 + 0.6 * g)
        own_spend = self.profit * (1 - f["owner_saving"])
        other = self.resources - self.profit
        disc = (np.maximum(0, other - self.need_m) * (1 - self.save_rate) + own_spend) / self.p_d
        market_ess = NEED - self.prov
        T = theta * (market_ess + disc) + 0.3 * self.prov + theta * 0.2 * g
        self.throughput = float(T.mean())
        self.overshoot = max(0.0, self.throughput / f["eco_ceiling"] - 1)
        if f["eco_feedback"]:
            self.depletion += 0.02 * self.overshoot
            self.eco_price = 1.0 + self.depletion

    def update_commons(self) -> None:
        f = self.cfg.f
        free = np.where(self.employed, 0.15 + 0.85 * (1 - self.hours * self.hfac),
                        np.where(self.path == SEEKING, 0.3, 1.0))
        security = np.where(self.secure(), 1.0, 0.3)
        self.contrib = free * self.disposition * security * self.cap
        self.contrib_avg = 0.92 * self.contrib_avg + 0.08 * self.contrib
        L = np.bincount(self.region, self.contrib, minlength=self.n_reg)
        auto = f["automation"]
        m_need = f["commons_maint"] * (0.5 if auto else 1.0) * self.K
        b = (1.5 if auto else 1.0) / f["commons_build"]
        maint = np.minimum(L, m_need)
        share = np.divide(maint, m_need, out=np.ones(self.n_reg), where=m_need > 0)
        self.K *= 1 - (0.005 + 0.03 * (1 - share))
        mature = self.I / 24.0
        self.K += mature
        self.I += b * (L - maint) - mature
        self.commons_labour = L.sum()

    def deprived(self) -> np.ndarray:
        vals = np.stack([-self.unmet, self.house, self.health, self.cap], axis=1)
        return vals < self.thr * np.array([-1, 1, 1, 1])

    def agency_ok(self) -> Mask:
        """Doing what one would choose, given options (a structural proxy)."""
        if self.cfg.f["hours_model"] == "utility":
            hours_ok = np.abs(self.hours - self.h_free) < 1e-9   # h_free = 0: would rather not work
        else:
            hours_ok = np.abs(self.hours - self.pref_hours) <= 0.15
        work_ok = hours_ok & (self.job_fit >= 0.4)
        out_ok = (self.path != SEEKING) & self.secure()
        return np.where(self.employed, work_ok, out_ok)

    # ----- one month ------------------------------------------------------
    def step(self) -> None:
        n, f, cfg = self.n, self.cfg.f, self.cfg
        u_sep, u_find, u_comp, u_house = (self.rng.random(n) for _ in range(4))
        # fixed number of secondary draws every month (paired twins stay paired)
        u_init, u_tie, u_take, u_resp, u_offer, u_quit = (self.rng2.random(n)
                                                          for _ in range(6))
        u_lay = self.rng2.random(n) if f["automation_g"] > 0 else None
        self.u_take = u_take
        ag = self.agency_on
        secure_prev = self.secure()
        self.month += 1
        self.update_economy()
        if self.commons_on:
            self.update_provision()
        self.need_m = self.p_e * (NEED - self.prov)

        # 0. what people out of paid work are doing (timers run in every mode, so
        #    exploration ends even with agency off; choices only with agency)
        out = ~self.employed
        self.path_timer = np.maximum(0, self.path_timer - 1)
        ended = out & (self.path != SEEKING) & (self.path_timer == 0)
        done_training = ended & (self.path == TRAINING)
        self.fit_base[done_training] = np.minimum(1, self.fit_base[done_training] + 0.15)
        self.wage[done_training] *= 1.10
        self.path[ended] = SEEKING
        utility = ag and f["hours_model"] == "utility"
        if utility:
            self.h_choice, self.h_free, self.want_work, self.emtr = choose_hours(self)
            # people who would rather not do paid work stop searching (a chosen path)
            no_search = out & (self.path == SEEKING) & ~self.want_work
            self.path[no_search], self.path_timer[no_search] = CHOSEN_PATH, 6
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
            if utility:                         # leaving paid work by choice
                quit_ |= self.employed & ~sep & ~self.want_work & (u_quit < 0.2)

        # 2. search
        seekers = (~self.employed) & (self.path == SEEKING)
        boost = (np.where(self.activated, f["activation_boost"], 1.0)
                 * np.where(self.supported, f["support_boost"], 1.0))
        if ag:
            boost = boost * np.where(secure_prev & (self.rtype == SEARCH_LESS), 0.6, 1.0)
            boost = boost * np.where(secure_prev & (self.rtype == SEARCH_BETTER), 1.3, 1.0)
        if f["disincentive"] > 0:
            repl = np.minimum(1.0, self.last_claim / (self.wage * self.wfac))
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
            self.init_added += np.bincount(self.region, init, minlength=nr)
            self.target = self.target_base * self.D + self.init_added
            if u_lay is not None and self.D < 1.0:          # shed jobs above demand
                emp_r = np.bincount(self.region, self.employed, minlength=nr)
                excess = np.maximum(0, emp_r - self.target)
                p_lay = np.divide(0.1 * excess, emp_r, out=np.zeros(nr), where=emp_r > 0)
                lay = self.employed & (u_lay < p_lay[self.region])
                self.employed &= ~lay
                self.vac = np.minimum(self.vac, np.maximum(0, self.target - emp_r))
            emp_r = np.bincount(self.region, self.employed, minlength=nr)
            missing = np.maximum(0, self.target - emp_r - self.vac)
            self.vac += f["recovery_rate"] * missing
            self.slot_excess = max(self.slot_excess,
                                   float((emp_r + self.vac - self.target).max()))
        self.spell = np.where(self.employed, 0, self.spell + 1)
        self.sanction = np.maximum(0, self.sanction - 1)
        self.demand = np.minimum(1.0, self.demand + 0.04)

        # 4. hours
        if ag and f["hours_model"] == "utility":
            self.hours = np.where(self.employed, self.h_choice, 0.0)
        elif ag:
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
        gross = self.wage * self.wfac * self.hours
        self.tax_rev = f["tax"] * gross.sum()
        # automation gain: g x what current paid hours produce at base productivity
        self.gain = self.g * float((self.wage * self.hours).sum())
        own = f["ownership"]
        self.profit[:] = 0
        self.dividend[:] = 0
        if own == "owners" and self.gain > 0:
            self.profit = self.owner * (self.gain / self.owner.sum())
        elif own == "dividend" and self.gain > 0:
            self.dividend[:] = self.gain / n
        self.gain_paid = float(self.profit.sum() + self.dividend.sum())
        if own == "wages":
            self.gain_paid = float((self.wage * self.hours).sum() * (self.wfac - 1))
        self.unearned = self.profit + self.dividend
        self.earn = gross * (1 - f["tax"])                   # net earnings
        self.claim = np.zeros(n)
        self.inkind[:] = 0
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
        self.inkind[bar] = 0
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
        self.resources = (self.earn + self.claim + self.kin_in - self.kin_out
                          + self.profit + self.dividend)
        gap = self.need_m - self.resources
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
            self.strain = np.where(self.employed, self.hours * self.hfac
                                   * np.clip(0.45 - self.job_fit, 0, None), 0.0)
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
            target = target + 0.05 * restoring + 0.03 * self.employed * (1 - self.hours * self.hfac)
        if self.commons_on:
            target = target + 0.03 * np.minimum(1.0, self.contrib / 0.2)   # meaning
        self.cap = np.clip(self.cap + 0.25 * (target - self.cap), 0, 1)
        if self.commons_on:
            self.update_commons()
        self.update_ecology()


# ---------------------------------------------------------------------------
# Hours choice (v0.4.1)
# ---------------------------------------------------------------------------
HOURS_GRID = np.array([0.3, 0.6, 1.0])
CONS_MIXES = {"low": [0.6, 0.3, 0.1], "mixed": [0.34, 0.33, 0.33], "high": [0.1, 0.3, 0.6]}


def in_work_income(w: World, h: float) -> np.ndarray:
    """Consumption (incl. in-kind) at h paid hours under the world's rules."""
    f = w.cfg.f
    net = w.wage * w.wfac * h * (1 - f["tax"])
    tr = np.zeros(w.n)
    if f["guarantee"] > 0:
        tr += np.maximum(0, f["guarantee"] * w.need_m - f["withdrawal"] * net)
    if f["income_floor"] > 0:
        tr += np.maximum(0, f["income_floor"] * w.need_m - net)
    if f["inkind_housing"]:
        tr += RENT
    if f["housing_allowance"]:
        tr += np.minimum(RENT, np.maximum(0, w.need_m - net - tr))
    if h == 0 and f["minimal_assistance"] > 0:          # no-search support only out of work
        tr += f["minimal_assistance"] * w.need_m * (w.savings < 0.5)
    return net + tr + w.unearned


def choose_hours(w: World):
    """Participation and hours. Utility = consumption motivation x surplus above 95% of
    need + work value x min(hours, preferred hours) - time cost x hours
    - 10 x shortfall below 95% of need. Options: 0, 0.3, 0.6, 1.0 paid hours.
    Preferred hours = how much paid work a person finds meaningful in itself.
    Out-of-work support that requires job search is not counted at 0 hours: choosing
    not to work forfeits it."""
    grid = np.array([0.0, 0.3, 0.6, 1.0])
    C = np.stack([in_work_income(w, h) for h in grid], axis=1)
    surplus = np.maximum(0, C - 0.95 * w.need_m[:, None])
    shortfall = np.maximum(0, 0.95 * w.need_m[:, None] - C)
    meaningful = np.minimum(grid[None, :], w.pref_hours[:, None])
    u_free = (w.cons_m[:, None] * surplus + w.work_value[:, None] * meaningful
              - w.cfg.f["time_cost"] * grid[None, :] * w.hfac)
    u = u_free - 10.0 * shortfall
    best_pos = 1 + np.argmax(u[:, 1:], axis=1)
    h = grid[best_pos]
    want_work = u[np.arange(w.n), best_pos] > u[:, 0]
    h_free = grid[np.argmax(u_free, axis=1)]
    emtr = 1 - (C[:, 3] - C[:, 2]) / (w.wage * w.wfac * 0.4)               # 0.6 -> 1.0 hours
    return h, h_free, want_work, emtr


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
            if hasattr(w, "target_base"):
                w.target_base -= destroyed + cut


def explore(w: World, S: Mask) -> None:
    """Step out of paid work by choice for 12 months; the job is refilled by others."""
    quit_ = S & w.employed
    w.employed[S] = False
    w.hours[S] = 0.0
    w.path[S] = EXPLORING
    w.path_timer[S] = 13          # the timer ticks before the first month: 12 full months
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
        self.state = self.support = self.tax = self.inkind = self.emtr = 0.0
        self.last = np.zeros((n, D), bool)
        self.unemp: list[float] = []
        self.snap36: dict = {}
        self.option12 = None
        self.prov_series: list[float] = []
        self.secure_series: list[float] = []
        self.necessary = self.commons_lab = self.excluded = 0.0
        self.free = self.top10 = self.thru = self.over_months = 0.0
        self.gain_err = 0.0
        self.thru_series: list[float] = []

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
        self.tax += w.tax_rev
        self.inkind += w.inkind.sum()
        self.emtr += w.emtr.mean()
        self.unemp.append(1 - w.employed.mean())
        sec = ~(dep[:, 0] | dep[:, 1])
        self.prov_series.append(float(w.prov.mean()))
        self.secure_series.append(float(sec.mean()))
        avg_wage = float(w.wage.mean()) * (1 + w.g)      # productivity incl. automation
        paid_needed = (NEED - w.prov).sum() / avg_wage   # FTE to produce market essentials
        self.necessary += (paid_needed + w.commons_labour) / max(1, sec.sum())
        self.commons_lab += w.commons_labour / w.n
        self.free += float(np.where(w.employed, 1 - w.hours * w.hfac, 1.0).mean())
        y = np.sort(w.resources)
        tot = y.sum()
        self.top10 += float(y[-(w.n // 10):].sum() / tot) if tot > 0 else 0.0
        self.thru += w.throughput
        self.thru_series.append(w.throughput)
        self.over_months += float(w.overshoot > 0)
        if w.cfg.f["ownership"] in ("owners", "dividend", "wages") and w.gain > 0:
            self.gain_err = max(self.gain_err, abs(w.gain_paid - w.gain) / w.gain)
        if w.commons_on:
            self.excluded += float(((w.prov == 0) & (w.K[w.region] > 0)).mean())
        if t == 11:      # end of a 12-month exploration: is the option to return intact?
            self.option12 = ~(dep[:, 0] | dep[:, 1] | dep[:, 3])
        if t == 35:
            self.snap36 = dict(
                back=(~(dep[:, 0] | dep[:, 1]))
                & (w.employed | (w.path != SEEKING)),
                employed=w.employed.copy())


def twin(features: dict, pop: dict, kind: str, n: int, seed: int,
         shocks=("job",), horizon: int = 60, burn_in: int = 24) -> dict:
    horizon = features.get("horizon", horizon)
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
        nontake=(w.nontake_count / w.eligible_count) if w.eligible_count else 0.0,
        option12=ts.option12[S].mean() - tb.option12[S].mean(),
        option12_abs=ts.option12[S].mean(),
        net_base=(tb.state + tb.support - tb.tax) / (n * horizon),
        net_shock=(ts.state + ts.support - ts.tax) / (n * horizon),
        gross_base=tb.state / (n * horizon), inkind_base=tb.inkind / (n * horizon),
        tax_base=tb.tax / (n * horizon), emtr_base=tb.emtr / horizon)
    res["prov_series"] = np.array(tb.prov_series)
    res["secure_series"] = np.array(tb.secure_series)
    res["necessary"] = tb.necessary / horizon
    res["commons_lab"] = tb.commons_lab / horizon
    res["prov_end"] = tb.prov_series[-1]
    res["excluded"] = tb.excluded / horizon
    res["free"] = tb.free / horizon
    res["top10"] = tb.top10 / horizon
    res["thru"] = tb.thru / horizon
    res["thru_series"] = np.array(tb.thru_series)
    res["over_share"] = tb.over_months / horizon
    res["eco_price_end"] = base.eco_price
    res["unemp_end"] = 1 - base.employed.mean()
    res["gain_err"] = tb.gain_err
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
MARKET = LABOUR["recovering"]
PROTECT = {"evict_after": np.inf, "universal_health": True, "rehouse_base": 0.5,
           "fiscal_capacity": 1e9}
_U = {**CONDITIONAL, "benefit_level": 0.0, **PROTECT}
REGIMES = {
    "Conditional": {**CONDITIONAL, "fiscal_capacity": 1e9},
    "Family": {**BASE_CONFIGS["Family"], "fiscal_capacity": 1e9},
    "Top-up": {**_U, "guarantee": 0.95, "withdrawal": 1.0},
    "Taper 50%": {**_U, "guarantee": 0.95, "withdrawal": 0.5},
    "Basic income": {**_U, "guarantee": 0.95, "withdrawal": 0.0},
    "Partial BI": {**_U, "guarantee": 0.60, "withdrawal": 0.0},
    "Services+floor": {**_U, "guarantee": 0.60, "withdrawal": 1.0, "inkind_housing": True},
}
TIME_COSTS = {"weak": 0.3, "moderate": 0.6, "strong": 1.0}
DEFAULT_TC = "moderate"
SENS = {"mostly full-time": {"pref_mix": "mostly full-time"},
        "better job fit": {"fit_mix": "better fit"}}


def net_cost_run(features, pop, n, seed, months=None, burn=24):
    months = months or features.get("horizon", 60)
    w = World(n, Config("x", features), np.random.default_rng(seed), pop,
              np.random.default_rng(30_000 + seed), np.random.default_rng(40_000 + seed))
    for _ in range(burn):
        w.step()
    acc = 0.0
    for _ in range(months):
        w.step()
        acc += w.state_cost + w.support_cost - w.tax_rev
    return acc / (months * n)


TAX_GRID = [0.0, 0.005, 0.01, 0.02, 0.04, 0.07, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40,
            0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]


def calibrate(features, pop, n=2000, seeds=(0, 1), iters=8):
    """Lowest flat earnings tax that makes net public cost zero in normal times.
    Scans upward (net cost need not fall steadily with the tax: high taxes shrink
    earnings), then bisects. If no rate balances, returns the rate with the lowest
    net cost (the revenue peak) and flags it."""
    def net(t):
        return float(np.mean([net_cost_run({**features, "tax": t}, pop, n, s) for s in seeds]))
    prev, best_t, best_v = 0.0, 0.0, np.inf
    for t in TAX_GRID:
        v = net(t)
        if v < best_v:
            best_t, best_v = t, v
        if v <= 0:
            if t == 0.0:
                return 0.0, True
            lo, hi = prev, t
            for _ in range(iters):
                mid = (lo + hi) / 2
                if net(mid) > 0:
                    lo = mid
                else:
                    hi = mid
            return hi, True
        prev = t
    return best_t, False


def _cal_star(args):
    key, feat, pop = args
    return key, calibrate(feat, pop)


CONFIGS3 = ["Conditional", "Top-up", "Basic income"]
OWN = {
    "none": {},
    "owners": {"automation_g": 0.5, "ownership": "owners"},
    "wages": {"automation_g": 0.5, "ownership": "wages"},
    "prices": {"automation_g": 0.5, "ownership": "prices"},
    "dividend": {"automation_g": 0.5, "ownership": "dividend"},
    "hours": {"automation_g": 0.5, "ownership": "hours"},
}
COMMONS_MAIN = {"commons": "on", "commons_seed": 0.3}
HORIZON = 120


def features(rname, own, eco="rebound"):
    return {**REGIMES[rname], **MARKET, "agency": "plural",
            "time_cost": TIME_COSTS[DEFAULT_TC], "horizon": HORIZON, **COMMONS_MAIN,
            **OWN[own], "eco_mode": eco, "eco_feedback": True}


def plan():
    out = []
    for r in CONFIGS3:
        for own in OWN:
            out.append(("lean", r, own, "rebound"))
        for own in ("wages", "dividend", "hours"):
            out.append(("lean", r, own, "efficient"))
    for own in ("none", "wages", "dividend", "hours"):
        out.append(("affluent", "Top-up", own, "rebound"))
    for own in ("none", "owners", "wages"):
        out.append(("affluent", "Conditional", own, "rebound"))
    return out


def experiments(n, seeds, procs):
    cal_jobs = [((e, r, o, eco), features(r, o, eco), ECONOMIES[e]) for e, r, o, eco in plan()]
    if procs > 1:
        with get_context("fork").Pool(procs) as p:
            cal = dict(p.map(_cal_star, cal_jobs))
    else:
        cal = dict(_cal_star(j) for j in cal_jobs)
    spec = []
    for e, r, o, eco in plan():
        t, _ = cal[(e, r, o, eco)]
        spec.append((("B", e, r, o, eco), {**features(r, o, eco), "tax": t}, ECONOMIES[e],
                     "correlated"))
    R = run_grid(spec, n, seeds, procs)
    R["cal"] = cal
    return R


def regression_v05(n=1000, seeds=2):
    """Automation and ecology off must reproduce v0.5 exactly."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import structural_coupling_v05 as v5
    except ImportError:
        return None
    worst = 0.0
    for r, sc in [("Top-up", "open, seeded"), ("Conditional", "open"), ("Basic income", "none")]:
        f5 = {**v5.regime_features(r, sc), "horizon": 36, "tax": 0.2}
        f51 = {**REGIMES[r], **MARKET, "agency": "plural", "time_cost": TIME_COSTS[DEFAULT_TC],
               "horizon": 36, "tax": 0.2, **v5.COMMONS[sc]}
        for seed in range(seeds):
            a = v5.twin(f5, v5.POP_DEFAULT, "correlated", n, seed)
            b = twin(f51, POP_DEFAULT, "correlated", n, seed)
            for k in ("excess", "base_secure", "base_hours", "prov_end", "net_base"):
                worst = max(worst, abs(float(a[k]) - float(b[k])))
    return worst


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
             "agency": "agency", "involuntary": "involuntary exclusion",
             "strain": "badly fitting work"}
DOM_DIMS = ["secure", "health_ok", "employed", "agency", "involuntary", "strain"]
LOWER_BETTER = {"involuntary", "strain"}


def report(R, seeds, reg, reg5):
    p = print
    cal = R["cal"]
    p(f"Structural coupling v0.5.1 — {seeds} seeds; {HORIZON} months after burn-in; recovering "
      "labour market; plural responses;\nmoderate labour-supply response; open, seeded commons "
      "(mid productivity); ecological feedback on. Simulated.\n")
    p("SELF-REVIEW CHECKS")
    p("  v0.2.2 regression (agency, commons, automation off): " + (
        "skipped (file not found)" if reg is None else
        f"max |difference| = {reg:.2e} -> {'PASS' if reg < 1e-9 else 'FAIL'}"))
    p("  v0.5 regression (automation and ecology off):        " + (
        "skipped (file not found)" if reg5 is None else
        f"max |difference| = {reg5:.2e} -> {'PASS' if reg5 < 1e-9 else 'FAIL'}"))
    errs = [mean(R[k], "gain_err") for k in R if k != "cal"]
    p(f"  gain accounting (cash paid out = gain generated; owners, wages, dividend): max "
      f"relative error {max(errs):.1e} -> {'PASS' if max(errs) < 1e-9 else 'FAIL'}\n")

    cols = [("tax", None), ("net cost", "net_base"), ("secure", "base_secure"),
            ("in work", "base_employed"), ("no job y10", "unemp_end"), ("hours", "base_hours"),
            ("free time", "free"), ("agency", "base_agency"), ("top 10%", "top10"),
            ("nec. labour", "necessary"), ("throughput", "thru"), ("overshoot", "over_share"),
            ("ess. price", "eco_price_end"), ("commons", "prov_end"), ("caused", "excess")]
    pct = {"base_secure", "base_employed", "unemp_end", "base_agency", "top10", "over_share",
           "prov_end", "free"}

    def table(econ, eco, configs, owns):
        p(f"  {'configuration':<14}{'gain goes to':<11}" + "".join(f"{c:>12}" for c, _ in cols))
        for r in configs:
            for o in owns:
                key = ("B", econ, r, o, eco)
                if key not in R:
                    continue
                rs = R[key]
                t, ok = cal[(econ, r, o, eco)]
                cells = [f"{t:.0%}" + ("" if ok else "!")]
                for _, k in cols[1:]:
                    v = mean(rs, k)
                    cells.append(f"{v:.0%}" if k in pct else (f"{v:+.3f}" if k == "net_base"
                                                              else f"{v:.2f}" if k != "excess"
                                                              else f"{v:.1f}"))
                p(f"  {r:<14}{o:<11}" + "".join(f"{c:>12}" for c in cells))
            p("")

    legend = ("  tax = flat earnings tax for zero net public cost (! = not reachable; deficit in "
              "'net cost', per household-month);\n  no job y10 = share not in paid work at year 10 "
              "(by choice or not); free "
              "time = share of time not in paid work (shorter hours count); top 10% = share\n"
              "  of disposable income; nec. labour = FTE needed to produce market essentials "
              "plus commons labour, per person\n  whose needs are met; throughput per "
              "household-month (ceiling 1.25); overshoot = share of months above it;\n  ess. "
              "price = price of essentials at year 10 (1 = no depletion, no price change); "
              "caused = shock-caused\n  deprivation-months after regional job loss.")
    p("=" * 120)
    p("LEAN ECONOMY — automation +50% over 10 years, rebound (intensity unchanged)")
    p("=" * 120)
    p(legend)
    table("lean", "rebound", CONFIGS3, list(OWN))
    p("=" * 120)
    p("LEAN ECONOMY — efficient automation (intensity falls with productivity)")
    p("=" * 120)
    table("lean", "efficient", CONFIGS3, ["wages", "dividend", "hours"])
    p("=" * 120)
    p("AFFLUENT ECONOMY — rebound")
    p("=" * 120)
    table("affluent", "rebound", ["Conditional", "Top-up"], list(OWN))


def plot_automation(R, path):
    import matplotlib.pyplot as plt
    ink, ink2 = "#191919", "#666666"
    ccol = {"Conditional": "#257de0", "Top-up": "#f47230", "Basic income": "#00b894"}
    owns = list(OWN)
    fig, axes = plt.subplots(2, 3, figsize=(17, 8.6), dpi=125)
    ax = axes[0, 0]
    ocol = {"none": "#9c9c9c", "owners": "#257de0", "wages": "#f47230", "prices": "#00b894",
            "dividend": "#f2a600", "hours": "#6a4ce2"}
    for o in owns:
        ser = mean(R[("B", "lean", "Top-up", o, "rebound")], "thru_series")
        ax.plot(np.arange(1, len(ser) + 1) / 12, ser, color=ocol[o], lw=2, label=o)
    ax.axhline(CONDITIONAL["eco_ceiling"], color="#191919", lw=1, ls="--")
    ax.text(0.2, CONDITIONAL["eco_ceiling"] + 0.01, "ecological ceiling", fontsize=8, color=ink)
    ax.set_title("Throughput per household, Top-up, by who gets the gain", loc="left",
                 fontsize=10, color=ink)
    ax.set_xlabel("years", fontsize=9, color=ink2)
    ax.legend(frameon=False, fontsize=8, labelcolor=ink, ncol=2)
    panels = [("base_secure", "materially secure (%)", 100), ("free", "free time (%)", 100),
              ("top10", "top-10% income share (%)", 100),
              ("necessary", "necessary labour per person served (FTE)", 1),
              ("unemp_end", "not in paid work at year 10 (%)", 100)]
    x = np.arange(len(owns))
    w_ = 0.27
    for ax, (k, title, sc) in zip(list(axes.flat)[1:], panels):
        for i, (r, c) in enumerate(ccol.items()):
            vals = [mean(R[("B", "lean", r, o, "rebound")], k) * sc for o in owns]
            ax.bar(x + (i - 1) * w_, vals, width=w_ - 0.03, color=c, label=r)
        ax.set_xticks(x, owns, fontsize=8.5, color=ink)
        ax.set_title(title, loc="left", fontsize=10, color=ink)
    h, l = axes[0, 1].get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", ncol=3, frameon=False, fontsize=9, labelcolor=ink)
    for ax in axes.flat:
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#cccccc")
        ax.tick_params(colors=ink2, labelsize=8)
        ax.grid(axis="y", color="#eeeeee", lw=0.8)
        ax.set_axisbelow(True)
    fig.suptitle("Lean economy: automation (+50% productivity over 10 years) and who receives "
                 "the gain; rebound, ecological feedback on (simulated)", x=0.01, ha="left",
                 fontsize=11, color=ink)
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
    ap.add_argument("--replot", action="store_true",
                    help="redraw the figure from v051_cache.pkl without simulating")
    a = ap.parse_args()
    if a.replot:
        import pickle
        with open("v051_cache.pkl", "rb") as fh:
            plot_automation(pickle.load(fh), "v051_automation.png")
        raise SystemExit
    if a.quick:
        a.n, a.seeds = 2000, 4
    if a.rules:
        for name, feat in BASE_CONFIGS.items():
            print(f"\n{name}")
            for r in Config(name, feat).rules():
                print("  " + str(r))
        raise SystemExit

    reg = regression_test()
    reg5 = regression_v05()
    R = experiments(a.n, a.seeds, a.jobs)
    import pickle
    with open("v051_cache.pkl", "wb") as fh:
        pickle.dump(R, fh)
    sys.stdout = Tee("v051_results.txt")
    report(R, a.seeds, reg, reg5)
    plot_automation(R, "v051_automation.png")
    print("\nSaved v051_results.txt, v051_automation.png")
