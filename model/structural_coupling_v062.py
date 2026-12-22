"""
Structural Coupling and Vulnerability — pilot model v0.6.2  (tidying up the money layer)

Questions
    Does commons work still pay when it needs materials from the market? What does interest
    on public debt change? And was it the economy or the tax rule that broke the lean basic
    income in v0.6?

New in v0.6.2 (every new switch off reproduces v0.6.1 exactly; see DESIGN_LOG.md)
A. MATERIALS. Each FTE-month of commons work uses `materials` need-units of market output,
   bought by the state. Orders come after essentials and before discretionary goods; a share
   mat_first of output can be reserved for them ahead of essentials. Work without materials
   builds and mends nothing.
B. SMOOTH SHORTFALL everywhere: average essentials shortfall and the shortfall of the
   worst-off tenth (% of need), next to the yes/no security measure.
C. INTEREST on public debt: a real annual rate plus expected inflation, paid to households in
   proportion to their savings.
D. INDEXATION: benefits and the job-guarantee wage follow prices every index_every months
   (1 = v0.6; 12 = yearly).
E. TAX CEILING tax_cap for the balanced and functional rules (0.95 = v0.6), and a sweep over
   fixed taxes. This corrects a v0.6 conclusion: see experiment 1.

Earlier, in v0.6.1 (jg_commons=0 reproduces v0.6)
   JG work directed to the commons (share jg_commons of JG time); commons provision lowers the
   need for market essentials; ten-year horizon; late supply shock.

Earlier, in v0.6 (money="off" reproduces v0.5.2)
1. MONEY AND PRICES. A price level P and a nominal wage index W. Monthly inflation =
   expected inflation + 0.05 x (real demand / real output - 1) + 0.05 x essentials
   shortage, clipped to -1%..+6% a month. Expectations adapt (10% a month); nominal wages
   follow prices with a lag (0.7 x inflation + 0.3 x expected). Transfers and needs are
   indexed to P; savings are nominal and lose value with inflation.
2. DEMAND. Real demand = essentials + investment + discretionary goods. Households also
   spend 10% a month of savings above six months of need (buffer-stock saving), so saving
   does not drain demand forever; firms pay out their monthly surplus to owners.
3. HIRING FOLLOWS DEMAND. The sustainable job stock is multiplied by a labour-demand
   factor that rises 5% x the demand gap a month (clipped), so excess demand opens
   vacancies (mobilising job-seekers) and weak demand sheds jobs.
4. FISCAL REGIMES (each starts from the flat tax that balances normal times):
     balanced          the tax rises with the (smoothed) deficit and falls with a surplus
     countercyclical   the tax stays fixed; deficits in downturns, surpluses in booms
     functional        the tax responds to the demand gap (demand vs real output) and to
                       expected inflation vs a 2%/year target, not to the deficit
                       (MMT-inspired functional finance)
     functional + JG   plus a job guarantee: anyone seeking work gets a public job at 0.8
                       FTE, paid 1.2 x need per FTE (indexed), producing public essentials
                       at 0.8 need-units per FTE; JG workers keep looking for private jobs
   Government debt = accumulated deficits (no interest yet).
5. SHOCKS for the whole economy: a demand slump (saving rates +0.3 and wealth spending
   halved for 12 months) and a supply shock (private essential production capped at 75%
   of its pre-shock level for 12 months; job-guarantee output is unaffected).
6. NOMINAL CONSISTENCY. Every money threshold scales with the price level (asset limits,
   rent arrears, housing allowance, the utility of income, costs).
7. CHECKS: regression vs v0.2.2 and v0.5.2 (money off); price neutrality (doubling every
   nominal starting value leaves every real outcome identical); stock-flow consistency
   (household + firm money change = government deficit, every month); conservation.

Not modelled: exchange rates and imports, banks and credit,
private investment, distribution of firm profits from the monetary side.

Usage
    python3 structural_coupling_v062.py              # all experiments (~11 min, 2 cores)
    python3 structural_coupling_v062.py --quick
    python3 structural_coupling_v062.py --jobs 16
    python3 structural_coupling_v062.py --replot
Needs structural_coupling_v022.py and structural_coupling_v061.py in the same folder for the
regression tests. Synthetic parameters: results describe the model, not any society.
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
        w.claim[m] += lvl * w.need_b[m]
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
                target=lambda w: (~w.employed) & ~w.jg & (w.spell > wait)
                & (w.savings < lim * w.nom) & (w.sanction == 0),
                condition=(lambda w: w.complied) if req else ALL,
                effect=eff, or_else=or_else, complexity=0.6 if req else 0.3)


def income_floor_rule(level: float) -> Rule:
    def eff(w, m):
        w.claim[m] += np.maximum(0, level * w.need_b[m] - w.earn[m])
    return Rule("Income floor", "Every resident", "may",
                f"have income topped up to {level:.0%} of need", "always", "—",
                ALL, ALL, eff, complexity=0.05, pays=lambda w: w.earn < level * w.need_b)


def guarantee_rule(G: float, wd: float) -> Rule:
    """Generic income guarantee: max(0, G - wd x net earnings)."""
    def eff(w, m):
        w.claim[m] += np.maximum(0, G * w.need_b[m] - wd * w.earn[m])
    if wd == 0:
        name, aim, cx = "Basic income", f"receive {G:.0%} of need, whatever they earn", 0.0
    elif wd >= 1:
        name, aim, cx = "Top-up guarantee", f"have income topped up to {G:.0%} of need", 0.15
    else:
        name = f"Tapered guarantee ({wd:.0%})"
        aim, cx = f"receive {G:.0%} of need minus {wd:.0%} of net earnings", 0.15
    return Rule(name, "Every resident", "may", aim, "always", "—", ALL, ALL, eff,
                complexity=cx, pays=lambda w: G * w.need_b - wd * w.earn > 0)


def housing_in_kind_rule() -> Rule:
    def eff(w, m):
        w.claim[m] += RENT * w.nom
        w.inkind[m] += RENT * w.nom
    return Rule("Housing provided", "Every resident", "may",
                "live in provided housing (rent paid in kind)", "always", "—",
                ALL, ALL, eff)


def housing_allowance_rule() -> Rule:
    def eff(w, m):
        gap = np.maximum(0, w.need_m - w.earn - w.claim)
        w.claim[m] += np.minimum(RENT * w.nom, gap)[m]
    return Rule("Housing allowance", "Every resident", "may",
                "have rent covered up to the remaining shortfall",
                "income is below need", "—", ALL,
                lambda w: w.earn + w.claim < w.need_m, eff, complexity=0.25)


def minimal_assistance_rule(level: float, lim: float = 0.5) -> Rule:
    def eff(w, m):
        w.claim[m] += level * w.need_b[m]
    return Rule("Minimal assistance",
                f"Unemployed people with savings below {lim:g} months", "may",
                f"receive {level:.0%} of need", "always", "—",
                lambda w: (~w.employed) & ~w.jg & (w.savings < lim * w.nom), ALL, eff,
                complexity=0.4)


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
                lambda w: ~w.evicted, lambda w: w.unmet <= 0.2 * w.nom, pay, default)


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
    eco_mode="rebound", eco_feedback=False, eco_ceiling=1.25,
    # v0.5.2: real resources
    resources="off", essentials_capacity=1.0, price_response=0.0, seed_months=36,
    auto_upkeep=0.2, rationing="proportional",
    # v0.6: money
    money="off", fiscal="countercyclical", jg=False, jg_commons=0.0, jg_wage=1.2, jg_hours=0.8,
    jg_prod=0.8, phillips=0.05, cost_push=0.05, pi_target=0.0017, price_level0=1.0,
    wealth_spend=0.10, wealth_buffer=6.0,
    # v0.6.2: materials for commons work, interest on public debt, a ceiling for the tax rules
    materials=0.0, mat_first=0.0,               # output per FTE-month of commons work; share
                                                # of output reserved for it ahead of essentials
    mat_buffer=1.5,                             # stock aimed for, in months of planned work
    interest=None, tax_cap=0.95,                # real annual rate (None = no interest)
    index_every=1)                              # months between benefit adjustments to prices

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
        self.money_on = f["money"] == "on"
        self.P = self.W = f["price_level0"] if self.money_on else 1.0
        self.nom = self.P                                # money threshold scale
        if self.money_on:
            self.savings = self.savings * self.P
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
        self.need_b = self.need_m                        # need as benefits are indexed (v0.6.2)
        self.P_idx = self.P
        self.commons_on = f["commons"] != "off"
        size = np.bincount(self.region, minlength=self.n_reg).astype(float)
        self.K = np.zeros(self.n_reg)                       # mature commons (need-units/month)
        self.res_on = f["resources"] == "on"
        if self.res_on:                                     # seeding is built from output
            self.I = np.zeros(self.n_reg)
            self.seed_left = f["commons_seed"] * size
        else:
            self.I = f["commons_seed"] * size               # immature stock (seeded)
            self.seed_left = np.zeros(self.n_reg)
        self.seed_total = float(self.seed_left.sum())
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
        # v0.5.2 state
        self.p_short = 1.0
        self.unmet_phys = np.zeros(n)
        self.Y = self.E_prod = self.I_prod = self.D_prod = 0.0
        self.rE = self.rD = 1.0
        self.conserve_err = 0.0
        self.prod_labour = 0.0
        # v0.6 state
        self.jg = np.zeros(n, bool)
        self.jg_cost = 0.0
        self.jg_out = 0.0
        self.jg_time_c = np.zeros(n)                     # JG FTE given to the commons (v0.6.1)
        self.tax_t = f["tax"]
        self.pi = self.pi_e = 0.0
        self.D_lab = 1.0
        self.debt = 0.0
        self.def_ratio = 0.0
        self.out_nom = 0.0
        self.deficit = 0.0
        self.gap = 0.0
        self.E_dem_tot = self.I_dem_tot = self.D_dem_tot = 0.0
        self.supply_timer = self.slump_timer = 0
        self.E_ref = 0.0
        self.late_supply = 0                     # countdown to a delayed supply shock
        self.sfc_err = 0.0
        # v0.6.2 state
        self.mat_stock = np.zeros(self.n_reg)            # materials delivered, not yet used
        self.mat_used = self.mat_bought = 0.0            # cumulative (conservation check)
        self.mat_cost = 0.0                              # public purchase this month
        self.mat_fill = 1.0                              # delivered / ordered
        self.interest = np.zeros(n)
        self.int_cost = 0.0
        self.firm_profit = 0.0                           # payout to owners this month
        self.firm_cash = 0.0                             # firms absorb losses here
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

    def u_dep(self) -> np.ndarray:
        """Income deprivation measure: physical with resources on, money otherwise."""
        return self.unmet_phys if self.res_on else self.unmet

    def secure(self) -> Mask:
        if self.res_on:
            return (self.u_dep() <= self.thr[:, 0]) & ~self.evicted & (self.arrears == 0)
        return (self.unmet <= self.thr[:, 0] * self.nom) & ~self.evicted & (self.arrears == 0)

    def secure_money(self) -> Mask:
        return (self.unmet <= self.thr[:, 0] * self.need_m) & ~self.evicted & (self.arrears == 0)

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
        self.p_e = pf * self.eco_price * self.p_short
        self.p_d = pf
        s_o = f["owner_saving"]
        self.D = (1 + g * (1 - s_o)) / (1 + g) if own == "owners" else 1.0

    def allocate_goods(self) -> None:
        f = self.cfg.f
        n = self.n
        need_real = NEED - self.prov
        aff = np.clip(1 - self.unmet / np.maximum(self.need_m, 1e-12), 0, 1)
        E_dem = need_real * aff
        own_spend = np.maximum(0, self.profit) * (1 - f["owner_saving"])
        other = self.resources - self.profit
        save_r = self.save_rate
        if self.slump_timer > 0:
            save_r = np.minimum(0.9, save_r + 0.3)
        D_nom = np.maximum(0, other - self.need_m) * (1 - save_r) + own_spend
        if self.money_on:                    # spending out of wealth above 3 months of need
            ws = f["wealth_spend"] * (0.5 if self.slump_timer > 0 else 1.0)
            spend_w = ws * np.maximum(0, self.savings - f["wealth_buffer"] * self.need_m)
            self.savings -= spend_w
            D_nom = D_nom + spend_w
        D_dem = D_nom / (self.p_d * self.nom)
        base_prod = float(self.wage.mean())
        build_out = f["commons_build"] * base_prod          # output needed per unit built
        seed_dem = 0.0
        if self.seed_left.sum() > 1e-12 and self.month > f["burn_in"]:
            seed_dem = min(self.seed_left.sum(), self.seed_total / f["seed_months"]) * build_out
        auto_dem = f["auto_upkeep"] * self.gain
        I_dem = seed_dem + auto_dem
        mat_dem = 0.0
        if f["materials"] > 0 and self.commons_on:   # order for the work planned (last month's)
            plan = np.bincount(self.region, self.contrib, minlength=self.n_reg)
            order = np.maximum(0, f["mat_buffer"] * f["materials"] * plan - self.mat_stock)
            mat_dem = float(order.sum())
            I_dem = I_dem + mat_dem
        Y_priv = float((self.wage * self.hours).sum()) * (1 + self.g) * self.hfac
        Y = Y_priv + self.jg_out
        E_tot = float(E_dem.sum())
        E_cap = f["essentials_capacity"] * Y_priv + self.jg_out
        if self.supply_timer > 0:            # essential production itself falls by a quarter
            E_cap = min(E_cap, 0.75 * self.E_ref + self.jg_out)
        if mat_dem > 0 and f["mat_first"] > 0:       # invest through scarcity
            E_cap = min(E_cap, Y - min(mat_dem, f["mat_first"] * Y))
        E_prod = min(E_tot, E_cap)
        rE = E_prod / E_tot if E_tot > 0 else 1.0
        rem = Y - E_prod
        I_prod = min(I_dem, rem)
        rem -= I_prod
        D_tot = float(D_dem.sum())
        D_prod = min(D_tot, rem)
        rD = D_prod / D_tot if D_tot > 0 else 1.0
        if I_dem > 0 and seed_dem > 0:
            units = I_prod * (seed_dem / I_dem) / build_out
            share = self.seed_left / self.seed_left.sum()
            add = np.minimum(self.seed_left, units * share)
            self.I += add
            self.seed_left -= add
        self.mat_cost, self.mat_fill = 0.0, 1.0
        if mat_dem > 0:                              # the state buys the materials
            got = I_prod * mat_dem / I_dem
            self.mat_stock += order * (got / mat_dem)
            self.mat_bought += got
            self.mat_cost = got * self.nom
            self.mat_fill = got / mat_dem
        if rE < 1 and f["rationing"] == "purchasing power":
            # a fixed-price market: those with the most money left are served first
            order = np.argsort(-(self.resources - self.need_m))
            cum = np.cumsum(E_dem[order])
            got = np.clip(E_prod - (cum - E_dem[order]), 0, E_dem[order])
            recv = np.empty(n)
            recv[order] = got
        else:
            recv = E_dem * rE
        self.unmet_phys = np.where(need_real > 0, 1 - recv / np.maximum(need_real, 1e-12), 0.0)
        self.savings += ((E_dem - recv) * self.p_e + D_dem * (1 - rD) * self.p_d) * self.nom  # unspent
        if rE < 1:
            self.p_short *= 1 + f["price_response"] * (1 - rE)
        else:
            self.p_short = 1 + (self.p_short - 1) * 0.98
        self.Y, self.E_prod, self.I_prod, self.D_prod = Y, E_prod, I_prod, D_prod
        self.E_dem_tot, self.I_dem_tot, self.D_dem_tot = E_tot, I_dem, D_tot
        if self.money_on:
            self.update_money()
        self.rE, self.rD = rE, rD
        self.conserve_err = max(self.conserve_err, E_prod + I_prod + D_prod - Y,
                                float(recv.sum()) - E_prod)
        self.prod_labour = (E_prod + I_prod) / (base_prod * (1 + self.g))   # FTE

    def update_money(self) -> None:
        f = self.cfg.f
        # stock-flow consistency: household + firm money change = government deficit
        hh = float(self.savings.sum()) - self.sav_before
        spending = float(self.resources.sum()) - hh
        firms = spending + self.mat_cost - self.gross_private - self.profit_paid
        self.firm_cash += spending + self.mat_cost - self.gross_private   # payout deducted
        self.deficit = (self.state_cost + self.support_cost + self.jg_cost - self.tax_rev
                        + self.mat_cost + self.int_cost)
        self.sfc_err = max(self.sfc_err, abs(hh + firms - self.deficit)
                           / max(1.0, abs(self.deficit), self.n * self.nom))
        # prices
        Y = max(self.Y, 1e-9)
        AD = self.E_dem_tot + self.I_dem_tot + self.D_dem_tot
        self.gap = AD / Y - 1
        anchor = 0.9 * self.pi_e + 0.1 * f["pi_target"]   # expectations partly anchored
        pi = (anchor + f["phillips"] * float(np.clip(self.gap, -0.3, 0.3))
              + f["cost_push"] * (1 - self.rE))
        pi = float(np.clip(pi, -0.01, 0.06))
        self.pi = pi
        self.pi_e = 0.9 * self.pi_e + 0.1 * pi
        self.P *= 1 + pi
        self.W *= 1 + 0.7 * pi + 0.3 * self.pi_e
        self.nom = self.P
        # hiring follows demand
        self.D_lab = float(np.clip(self.D_lab * (1 + 0.05 * np.clip(self.gap, -0.2, 0.2)),
                                   0.5, 1.5))
        # government
        self.debt += self.deficit
        self.out_nom = Y * self.P
        self.def_ratio = 0.9 * self.def_ratio + 0.1 * self.deficit / max(self.out_nom, 1e-9)
        if f["fiscal"] == "balanced":
            self.tax_t += 0.1 * self.def_ratio
        elif f["fiscal"] == "functional":      # match demand to real capacity, watch inflation
            self.tax_t += (0.05 * float(np.clip(self.gap, -0.3, 0.3))
                           + 0.3 * (self.pi_e - f["pi_target"]))
        self.tax_t = float(np.clip(self.tax_t, 0.0, max(f["tax_cap"], f["tax"])))

    def update_ecology(self) -> None:
        f = self.cfg.f
        g = self.g
        theta = 1.0 if f["eco_mode"] == "rebound" else 1.0 / (1 + 0.6 * g)
        own_spend = np.maximum(0, self.profit) * (1 - f["owner_saving"])
        other = self.resources - self.profit
        disc = (np.maximum(0, other - self.need_m) * (1 - self.save_rate) + own_spend) / self.p_d
        market_ess = NEED - self.prov
        if self.res_on:
            self.throughput = (theta * (self.E_prod + self.D_prod + self.I_prod) / self.n
                               + 0.3 * float(self.prov.mean()))
        else:
            T = theta * (market_ess + disc) + 0.3 * self.prov + theta * 0.2 * g
            self.throughput = float(T.mean())
        self.overshoot = max(0.0, self.throughput / f["eco_ceiling"] - 1)
        if f["eco_feedback"]:
            self.depletion += 0.02 * self.overshoot
            self.eco_price = 1.0 + self.depletion

    def update_commons(self) -> None:
        f = self.cfg.f
        free = np.where(self.employed, 0.15 + 0.85 * (1 - self.hours * self.hfac),
                        np.where(self.jg, 1.0 - f["jg_hours"],
                                 np.where(self.path == SEEKING, 0.3, 1.0)))
        security = np.where(self.secure(), 1.0, 0.3)
        # volunteer time plus job-guarantee time directed to the commons (v0.6.1)
        self.contrib = (free * self.disposition * security + self.jg_time_c) * self.cap
        self.contrib_avg = 0.92 * self.contrib_avg + 0.08 * self.contrib
        L = np.bincount(self.region, self.contrib, minlength=self.n_reg)
        if f["materials"] > 0:               # work without materials builds and mends nothing
            self.commons_labour_all = L.sum()
            L = np.minimum(L, self.mat_stock / f["materials"])
            self.mat_stock = np.maximum(0.0, self.mat_stock - f["materials"] * L)
            self.mat_used += float(f["materials"] * L.sum())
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
        vals = np.stack([-self.u_dep(), self.house, self.health, self.cap], axis=1)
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
        u_lay = self.rng2.random(n) if (f["automation_g"] > 0 or self.money_on) else None
        if self.late_supply > 0:
            self.late_supply -= 1
            if self.late_supply == 0:            # starts now: 12 full months, as "supply"
                self.supply_timer = 13
                self.E_ref = self.E_prod - self.jg_out
        if self.supply_timer > 0:
            self.supply_timer -= 1
        if self.slump_timer > 0:
            self.slump_timer -= 1
        self.u_take = u_take
        ag = self.agency_on
        secure_prev = self.secure()
        self.month += 1
        self.update_economy()
        if self.commons_on:
            self.update_provision()
        self.need_m = self.p_e * self.P * (NEED - self.prov)
        if self.month % f["index_every"] == 0:       # benefits and the JG wage follow prices
            self.P_idx = self.P
        self.need_b = self.need_m * (self.P_idx / self.P)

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
            safe_out = (cfg.out_of_work_guarantee >= 0.9) | (self.savings >= 3 * self.nom)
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
            repl = np.minimum(1.0, self.last_claim / (self.wage * self.wfac * self.W))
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
            eligible = (seekers & ~found & (self.unmet <= self.thr[:, 0] * self.nom) & ~self.evicted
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
            self.target = self.target_base * self.D * self.D_lab + self.init_added
            if u_lay is not None and (self.D < 1.0 or self.money_on):   # shed jobs above demand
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
        # job guarantee: anyone seeking work and without a private job
        if f["jg"]:
            self.jg = (~self.employed) & (self.path == SEEKING)
        else:
            self.jg[:] = False
        jg_gross = np.where(self.jg, f["jg_wage"] * self.P_idx * f["jg_hours"], 0.0)
        self.jg_cost = float(jg_gross.sum())
        sh = f["jg_commons"]
        self.jg_out = f["jg_prod"] * f["jg_hours"] * (1.0 - sh) * float(self.jg.sum())
        self.jg_time_c = np.where(self.jg, f["jg_hours"] * sh, 0.0)
        gross = self.wage * self.wfac * self.W * self.hours
        self.gross_private = float(gross.sum())
        gross = gross + jg_gross
        self.tax_rev = self.tax_t * gross.sum()
        # automation gain: g x what current paid hours produce at base productivity
        self.gain = self.g * float((self.wage * self.hours).sum()) * self.W
        own = f["ownership"]
        self.profit[:] = 0
        self.dividend[:] = 0
        if own == "owners" and self.gain > 0:
            self.profit = self.owner * (self.gain / self.owner.sum())
        elif own == "dividend" and self.gain > 0:
            self.dividend[:] = self.gain / n
        self.gain_paid = float(self.profit.sum() + self.dividend.sum())
        if own == "wages":
            self.gain_paid = float((self.wage * self.hours).sum() * (self.wfac - 1)) * self.W
        if self.money_on:                    # firms pay out half of any positive cash
            self.firm_profit = 0.5 * max(0.0, self.firm_cash)
            self.firm_cash -= self.firm_profit
            if self.firm_profit > 0:
                self.profit = self.profit + self.owner * (self.firm_profit / self.owner.sum())
        self.profit_paid = float(self.profit.sum())
        self.unearned = self.profit + self.dividend
        if f["interest"] is not None:        # paid on debt to savers, in proportion to savings
            rate = max(0.0, f["interest"] / 12 + self.pi_e)          # real rate + expected inflation
            sav = float(self.savings.sum())
            self.int_cost = rate * max(0.0, self.debt) if sav > 0 else 0.0
            self.interest = self.savings * (self.int_cost / sav) if sav > 0 else 0 * self.savings
            self.unearned = self.unearned + self.interest
        self.earn = gross * (1 - self.tax_t)                 # net earnings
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
        self.support_cost = f["support_cost"] * self.supported.sum() * self.nom
        if ag and f["admin_help"] > 0:
            self.support_cost += f["help_cost"] * (self.claim > 0).sum() * self.nom
        self.inkind[bar] = 0
        budget = f["fiscal_capacity"] * n * NEED * self.nom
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
        if f["interest"] is not None:
            self.resources = self.resources + self.interest
        self.sav_before = float(self.savings.sum())
        gap = self.need_m - self.resources
        draw = np.minimum(np.clip(gap, 0, None), self.savings)
        self.savings += self.save_rate * np.clip(-gap, 0, None) - draw
        self.unmet = np.clip(gap - draw, 0, None)
        if self.res_on:
            self.allocate_goods()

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
            involuntary = (~self.employed) & ~self.jg & ((self.path == SEEKING) | ~secure_now)
            unemp_stress = 0.1 * involuntary
        else:
            self.strain = np.zeros(n)
            unemp_stress = 0.1 * (~self.employed)
        stress = (0.6 * np.minimum(self.u_dep(), 1) + 0.5 * (1 - self.house)
                  + 0.2 * (self.sanction > 0) + unemp_stress
                  + 0.5 * self.care_step + 0.5 * self.strain)
        r_h = np.where(self.care_access, 0.08, 0.02)
        self.health = np.clip(self.health + r_h * (self.h0 - self.health) - 0.06 * stress, 0, 1)

        # 11. capacity (rest and chosen paths restore; misaligned work wears down)
        target = (self.c0 * (0.4 + 0.6 * self.health) * (1 - 0.5 * np.minimum(self.u_dep(), 1))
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
    net = w.wage * w.wfac * w.W * h * (1 - w.tax_t)
    tr = np.zeros(w.n)
    if f["guarantee"] > 0:
        tr += np.maximum(0, f["guarantee"] * w.need_b - f["withdrawal"] * net)
    if f["income_floor"] > 0:
        tr += np.maximum(0, f["income_floor"] * w.need_b - net)
    if f["inkind_housing"]:
        tr += RENT * w.nom
    if f["housing_allowance"]:
        tr += np.minimum(RENT * w.nom, np.maximum(0, w.need_m - net - tr))
    if h == 0 and f["minimal_assistance"] > 0:          # no-search support only out of work
        tr += f["minimal_assistance"] * w.need_b * (w.savings < 0.5 * w.nom)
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
    surplus = np.maximum(0, C - 0.95 * w.need_m[:, None]) / w.nom      # real
    shortfall = np.maximum(0, 0.95 * w.need_m[:, None] - C) / w.nom
    meaningful = np.minimum(grid[None, :], w.pref_hours[:, None])
    u_free = (w.cons_m[:, None] * surplus + w.work_value[:, None] * meaningful
              - w.cfg.f["time_cost"] * grid[None, :] * w.hfac)
    u = u_free - 10.0 * shortfall
    best_pos = 1 + np.argmax(u[:, 1:], axis=1)
    h = grid[best_pos]
    want_work = u[np.arange(w.n), best_pos] > u[:, 0]
    h_free = grid[np.argmax(u_free, axis=1)]
    emtr = 1 - (C[:, 3] - C[:, 2]) / (w.wage * w.wfac * w.W * 0.4)         # 0.6 -> 1.0 hours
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
        elif sh == "slump":                      # economy-wide: 12 full months
            w.slump_timer = 13
        elif sh == "supply":
            w.supply_timer = 13
            w.E_ref = w.E_prod - w.jg_out          # normal private essential production
        elif sh == "late supply":                # the same supply shock in year 8 (v0.6.1)
            w.late_supply = LATE_MONTH


LATE_MONTH = 85          # the shock starts in month 85, the first month of year 8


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
        self.macro = {k: [] for k in ("P", "W", "jg", "seek", "def", "gap", "tax", "debt")}
        self.sfc = 0.0
        self.prov_series: list[float] = []
        self.secure_series: list[float] = []
        self.short_series: list[float] = []
        self.worst_series: list[float] = []              # shortfall of the worst-off tenth
        self.y_series: list[float] = []
        self.int_series: list[float] = []
        self.sav10 = self.fill = 0.0
        self.necessary = self.commons_lab = self.excluded = 0.0
        self.free = self.top10 = self.thru = self.over_months = 0.0
        self.gain_err = 0.0
        self.secure_m = self.short_months = self.rE_sum = self.free_disp = 0.0
        self.conserve = 0.0
        self.price_series: list[float] = []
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
        o["involuntary"] += (~w.employed) & ~w.jg & ((w.path == SEEKING) | ~w.secure())
        o["strain"] += w.employed & (w.job_fit < 0.4) if w.agency_on else 0
        self.state += w.state_cost / w.nom
        self.support += w.support_cost / w.nom
        self.tax += w.tax_rev / w.nom
        self.inkind += w.inkind.sum() / w.nom
        if w.money_on:
            self.macro["P"].append(w.P)
            self.macro["W"].append(w.W)
            self.macro["jg"].append(float(w.jg.mean()))
            self.macro["seek"].append(float(((~w.employed) & ~w.jg
                                             & (w.path == SEEKING)).mean()))
            self.macro["def"].append(w.deficit / max(w.out_nom, 1e-9))
            self.macro["gap"].append(w.gap)
            self.macro["tax"].append(w.tax_t)
            self.macro["debt"].append(w.debt / max(12 * w.out_nom, 1e-9))
            self.sfc = max(self.sfc, w.sfc_err)
        self.emtr += w.emtr.mean()
        self.unemp.append(1 - w.employed.mean())
        sec = ~(dep[:, 0] | dep[:, 1])
        self.prov_series.append(float(w.prov.mean()))
        self.secure_series.append(float(sec.mean()))
        # average essentials shortfall as a share of total need (commons provision is not short)
        sf = w.unmet_phys * (NEED - w.prov) / NEED
        self.short_series.append(float((w.unmet_phys * (NEED - w.prov)).mean() / NEED))
        self.worst_series.append(float(np.sort(sf)[-(w.n // 10):].mean()))
        self.y_series.append(w.Y / w.n)
        self.int_series.append(w.int_cost / max(w.out_nom, 1e-9))
        sv = np.sort(w.savings)
        self.sav10 += float(sv[-(w.n // 10):].sum() / max(sv.sum(), 1e-12))
        self.fill += w.mat_fill
        if w.res_on:
            paid_needed = w.prod_labour                   # labour that actually produced
        else:
            avg_wage = float(w.wage.mean()) * (1 + w.g)  # productivity incl. automation
            paid_needed = (NEED - w.prov).sum() / avg_wage
        if w.res_on:      # labour per unit of need actually met (stable under shortage)
            met = w.E_prod + float(w.prov.sum())
            self.necessary += (paid_needed + w.commons_labour) / max(met, 1e-9)
        else:
            self.necessary += (paid_needed + w.commons_labour) / max(1, sec.sum())
        self.commons_lab += w.commons_labour / w.n
        jg_h = w.cfg.f["jg_hours"]
        self.free += float(np.where(w.employed, 1 - w.hours * w.hfac,
                                    np.where(w.jg, 1 - jg_h, 1.0)).mean())
        busy = np.where(w.employed, w.hours * w.hfac,
                        np.where(w.jg, jg_h, np.where(w.path == SEEKING, 0.3, 0.0)))
        volunteer = w.contrib - w.jg_time_c * w.cap          # JG time is already in busy
        self.free_disp += float(np.clip(1 - busy - volunteer, 0, 1).mean())
        self.secure_m += float(w.secure_money().mean())
        self.short_months += float(w.rE < 0.999)
        self.rE_sum += w.rE
        self.conserve = max(self.conserve, w.conserve_err)
        self.price_series.append(w.p_e)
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
    res["secure_money"] = tb.secure_m / horizon
    res["short_share"] = tb.short_months / horizon
    res["rE_mean"] = tb.rE_sum / horizon
    res["free_disp"] = tb.free_disp / horizon
    res["conserve"] = max(tb.conserve, ts.conserve)
    res["price_end"] = base.p_e
    res["price_series"] = np.array(tb.price_series)
    for name, tr in (("b", tb), ("s", ts)):
        m = tr.macro
        if m["P"]:
            P = np.array(m["P"])
            Wn = np.array(m["W"])
            yrs = len(P) / 12
            res[name + "_infl"] = (P[-1] / P[0]) ** (1 / yrs) - 1 if yrs > 0 else 0.0
            res[name + "_infl_max"] = float(np.max(P[12:] / P[:-12]) - 1) if len(P) > 12 else 0.0
            res[name + "_realwage"] = (Wn[-1] / P[-1]) / (Wn[0] / P[0])
            res[name + "_jg"] = float(np.mean(m["jg"]))
            res[name + "_seek"] = float(np.mean(m["seek"]))
            res[name + "_def"] = float(np.mean(m["def"]))
            res[name + "_debt"] = float(m["debt"][-1])
            res[name + "_gap"] = float(np.mean(m["gap"]))
            res[name + "_tax"] = float(m["tax"][-1])
            res[name + "_P"] = P
    res["secure_shock"] = float(ts.out["secure"].mean() / horizon)
    res["s_secure_series"] = np.array(ts.secure_series)
    res["short_series"] = np.array(tb.short_series)
    res["s_short_series"] = np.array(ts.short_series)
    res["sfc"] = max(tb.sfc, ts.sfc)
    res["worst_series"] = np.array(tb.worst_series)
    res["s_worst_series"] = np.array(ts.worst_series)
    res["short"], res["worst"] = float(np.mean(tb.short_series)), float(np.mean(tb.worst_series))
    res["y_series"] = np.array(tb.y_series)
    res["int_series"] = np.array(tb.int_series)
    res["debt_series"] = np.array(tb.macro["debt"])
    res["tax_series"] = np.array(tb.macro["tax"])
    res["sav10"], res["fill"] = tb.sav10 / horizon, tb.fill / horizon
    res["mat_err"] = max(abs(x.mat_bought - x.mat_used - float(x.mat_stock.sum()))
                         / max(1.0, x.mat_bought) for x in (base, w))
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
        acc += (w.state_cost + w.support_cost + w.jg_cost - w.tax_rev
                + w.mat_cost + w.int_cost) / w.nom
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
FISCAL = {                      # v0.6 regimes (kept for the v0.6 regression and neutrality)
    "balanced": {"fiscal": "balanced"},
    "countercyclical": {"fiscal": "countercyclical"},
    "functional": {"fiscal": "functional"},
    "functional + JG": {"fiscal": "functional", "jg": True},
}
VARIANTS = {                    # v0.6.1: all under functional finance, commons on
    "no JG": {"fiscal": "functional"},
    "JG essentials": {"fiscal": "functional", "jg": True, "jg_commons": 0.0},
    "JG split": {"fiscal": "functional", "jg": True, "jg_commons": 0.5},
    "JG commons": {"fiscal": "functional", "jg": True, "jg_commons": 1.0},
}
SHOCKS = ["slump", "supply", "late supply"]
HORIZON = 120
LONG = 240               # long run for the lean basic income


# v0.6.2 default money settings: yearly indexation and 2% real interest
NEWMONEY = {"index_every": 12, "interest": 0.02}
TAXES = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
SENS_TAX = [0.0, 0.2, 0.4, 0.6, 0.8]
SETTINGS = {"monthly, no interest": {}, "yearly, 2% interest": NEWMONEY}   # v0.6 vs v0.6.2
PLACES = [("lean", "Conditional"), ("affluent", "Conditional"), ("affluent", "Top-up"),
          ("affluent", "Basic income")]
MATS = [0.0, 0.5, 1.0]
JGUSE = {"JG essentials": 0.0, "JG commons": 1.0}
LONGRUN = {     # the v0.6.1 lean basic income result, retested (v0.6.1 money settings)
    "essentials": {"jg_commons": 0.0},
    "commons, no materials": {"jg_commons": 1.0},
    "commons, 0.25 materials": {"jg_commons": 1.0, "materials": 0.25},
    "commons, 0.5 materials": {"jg_commons": 1.0, "materials": 0.5},
    "same, 20% reserved": {"jg_commons": 1.0, "materials": 0.5, "mat_first": 0.2},
}
LONGCAP = {"essentials": LONGRUN["essentials"],
           "commons, 0.5 materials": LONGRUN["commons, 0.5 materials"]}
RATES = [None, 0.02, 0.04]
RULES = {"fixed tax": "countercyclical", "balanced": "balanced", "functional": "functional"}


def features(rname, variant="no JG", p0=1.0, **kw):
    return {**REGIMES[rname], **MARKET, "agency": "plural",
            "time_cost": TIME_COSTS[DEFAULT_TC], "horizon": HORIZON, "commons": "on",
            "commons_seed": 0.0, "commons_access": "open",
            "resources": "on", "money": "on", "price_level0": p0, **VARIANTS[variant], **kw}


def experiments(n, seeds, procs):
    cal_jobs = [((e, r), features(r, fiscal="countercyclical"), ECONOMIES[e]) for e, r in PLACES]
    if procs > 1:
        with get_context("fork").Pool(procs) as p:
            cal = dict(p.map(_cal_star, cal_jobs))
    else:
        cal = dict(_cal_star(j) for j in cal_jobs)
    spec = []

    def add(key, f, e, shock="slump"):
        spec.append((key, f, ECONOMIES[e], "idiosyncratic", (shock,)))
    # 1. fixed taxes and tax rules, lean economy
    for r in ("Basic income", "Top-up"):
        for name, st in SETTINGS.items():
            for t in TAXES:
                add(("T", r, name, t), features(r, fiscal="countercyclical", tax=t, **st), "lean")
            for cap in (0.95, 0.4):
                add(("F", r, name, cap), features(r, tax=0.2, tax_cap=cap, **st), "lean")
    for tc in ("weak", "strong"):            # how much people dislike giving up time
        for t in SENS_TAX:
            add(("S", tc, t), features("Basic income", fiscal="countercyclical", tax=t,
                                       time_cost=TIME_COSTS[tc], **NEWMONEY), "lean")
    # 2. materials for commons work
    for e, r in PLACES:
        for u, sh in JGUSE.items():
            for m in MATS:
                add(("M", e, r, u, m), features(r, u, jg_commons=sh, materials=m,
                                               tax=cal[(e, r)][0], **NEWMONEY), e, "late supply")
    # 3. the v0.6.1 lean basic income result, retested over 20 years
    for v, kw in LONGRUN.items():
        add(("L", "to 95%", v), features("Basic income", "JG commons", tax=0.8, horizon=LONG)
            | kw, "lean")
    for v, kw in LONGCAP.items():
        add(("L", "to 40%", v), features("Basic income", "JG commons", tax=0.2, tax_cap=0.4,
                                         horizon=LONG) | kw, "lean")
    # 4. interest on public debt, 20 years
    for e, r in PLACES:
        for rule, fs in RULES.items():
            for i in RATES:
                add(("I", e, r, rule, i), features(r, "JG commons", fiscal=fs, materials=0.5,
                                                   interest=i, index_every=12, horizon=LONG,
                                                   tax=cal[(e, r)][0]), e)
    R = run_grid(spec, n, seeds, procs)
    R["cal"] = cal
    return R


def regression_v061(n=800, seeds=2):
    """Every v0.6.2 switch off must reproduce v0.6.1 exactly (which reproduces v0.6, v0.5.2)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import structural_coupling_v061 as v61
    except ImportError:
        return None
    worst = 0.0
    for r in CONFIGS3:
        for v in v61.VARIANTS:
            f1 = {**v61.features(r, v), "horizon": 36, "tax": 0.3}
            for seed in range(seeds):
                a = v61.twin(f1, v61.POP_DEFAULT, "idiosyncratic", n, seed, ("slump", "supply"))
                b = twin({**CONDITIONAL, **f1}, POP_DEFAULT, "idiosyncratic", n, seed,
                         ("slump", "supply"))
                for k in ("excess", "base_secure", "rE_mean", "b_infl", "s_infl", "b_seek",
                          "s_debt", "b_tax", "b_jg", "secure_shock", "necessary", "prov_end"):
                    worst = max(worst, abs(float(a[k]) - float(b[k])))
    return worst


def neutrality_test(n=600, seed=0):
    """Doubling every nominal starting value must leave real outcomes identical."""
    worst = 0.0
    for r in CONFIGS3:
        for v in ("no JG", "JG commons"):
            for sh in SHOCKS:
                new = {**NEWMONEY, "materials": 0.5, "horizon": 36, "tax": 0.3}
                a = twin({**features(r, v, 1.0), **new}, POP_DEFAULT,
                         "idiosyncratic", n, seed, (sh,))
                b = twin({**features(r, v, 2.0), **new}, POP_DEFAULT,
                         "idiosyncratic", n, seed, (sh,))
                for k in ("excess", "base_secure", "base_employed", "rE_mean", "b_infl",
                          "s_infl", "b_seek", "s_debt", "b_tax", "secure_shock",
                          "prov_end", "short", "worst", "fill"):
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


def yr(rs, key, y):
    """Average of a monthly series over year y (1 = first)."""
    return float(np.mean([x[key][12 * y - 12:12 * y].mean() for x in rs]))


def infl_year(rs, y):
    return float(np.mean([x["b_P"][12 * y - 1] / x["b_P"][12 * y - 13] - 1 for x in rs]))


def extra_short(rs, lo):
    """Extra essentials shortfall over the 12 shock months: average and paired 95% CI."""
    return ci([(x["s_short_series"][lo:lo + 12] - x["short_series"][lo:lo + 12]).mean()
               for x in rs])


def report(R, seeds, reg, reg61, neu):
    p = print
    cal = R["cal"]
    keys = [k for k in R if k != "cal"]
    p(f"Structural coupling v0.6.2 — {seeds} seeds; recovering labour market with demand-led "
      "hiring; plural responses;\nreal resources and money on; commons built only by volunteers "
      "and the job guarantee (JG). Simulated.\n")
    p("CHECKS")

    def line(name, v, tol):
        p(f"  {name:<46}" + ("skipped" if v is None else
                             f"{v:.1e} -> {'PASS' if v < tol else 'FAIL'}"))
    line("v0.2.2 regression (all layers off):", reg, 1e-9)
    line("v0.6.1 regression (new switches off):", reg61, 1e-9)
    line("price neutrality (new switches on):", neu, 1e-9)
    line("stock-flow consistency (relative error):", max(x["sfc"] for k in keys for x in R[k]),
         1e-9)
    line("goods used <= produced:", max(x["conserve"] for k in keys for x in R[k]), 1e-6)
    line("materials bought = used + in stock:", max(x["mat_err"] for k in keys for x in R[k]),
         1e-9)
    p("")
    p("COMMON COLUMNS: secure = share physically secure; short = average essentials shortfall, % "
      "of need; worst = the same\n  for the worst-off tenth each month; output = need-units per "
      "person a month; infl = inflation a year. The model caps\n  inflation at 6% a month (101% "
      "a year), so figures near 100% mean 'at the ceiling', not a measured rate.\n")

    p("=" * 118)
    p("1. LEAN ECONOMY: DO THE GUARANTEES FAIL, OR DOES THE TAX? (10 years, no job guarantee)")
    p("=" * 118)
    for r in ("Basic income", "Top-up"):
        for name in SETTINGS:
            p(f"  {r}; benefits indexed {name}")
            p(f"    {'tax':<22}{'secure':>8}{'short':>8}{'worst':>8}{'employed':>10}{'output':>8}"
              f"{'infl':>8}{'infl y10':>10}{'debt/output':>13}")
            rows = [(f"fixed {t:.0%}", ("T", r, name, t)) for t in TAXES]
            rows += [(f"functional, max {c:.0%}", ("F", r, name, c)) for c in (0.95, 0.4)]
            for lab, k in rows:
                a = R[k]
                p(f"    {lab:<22}{mean(a, 'base_secure'):>8.0%}{mean(a, 'short'):>8.1%}"
                  f"{mean(a, 'worst'):>8.1%}{mean(a, 'base_employed'):>10.0%}"
                  f"{np.mean([x['y_series'].mean() for x in a]):>8.2f}"
                  f"{mean(a, 'b_infl'):>8.0%}{infl_year(a, 10):>10.0%}{mean(a, 'b_debt'):>13.2f}")
            p("")
    p("  Sensitivity: basic income, yearly indexation and 2% interest, by how much people value "
      "their time (time cost)")
    p(f"    {'fixed tax':<22}" + "".join(f"{tc + ': secure':>18}{'short':>8}"
                                         for tc in ("weak", "moderate", "strong")))
    for t in SENS_TAX:
        cells = [R[("S", "weak", t)], R[("T", "Basic income", "yearly, 2% interest", t)],
                 R[("S", "strong", t)]]
        p(f"    {f'{t:.0%}':<22}" + "".join(f"{mean(a, 'base_secure'):>18.0%}"
                                            f"{mean(a, 'short'):>8.1%}" for a in cells))
    p("")
    p("=" * 118)
    p("2. MATERIALS FOR COMMONS WORK (10 years; functional finance; yearly indexation, 2% real "
      "interest)")
    p("=" * 118)
    p("  materials = need-units of market output per full-time month of commons work. commons = "
      "provision in month 120, % of need.\n  shock = extra average shortfall (95% CI) over the "
      "12 months of a 25% cut in private essentials in year 8.")
    p(f"    {'economy, rules':<25}{'JG work':<15}{'materials':>10}{'commons':>9}{'infl':>7}"
      f"{'secure':>8}{'short':>7}{'worst':>7}{'debt':>7}{'shock':>17}")
    for e, r in PLACES:
        for u in JGUSE:
            for m in MATS:
                a = R[("M", e, r, u, m)]
                d, h = extra_short(a, LATE_MONTH - 1)
                p(f"    {e + ', ' + r:<25}{u:<15}{m:>10.1f}{mean(a, 'prov_end') / NEED:>9.1%}"
                  f"{mean(a, 'b_infl'):>7.1%}{mean(a, 'base_secure'):>8.0%}{mean(a, 'short'):>7.1%}"
                  f"{mean(a, 'worst'):>7.1%}{mean(a, 'b_debt'):>7.2f}"
                  f"{f'{d:+.1%} ±{h:.1%}':>17}")
        p("")
    p("=" * 118)
    p("3. LEAN BASIC INCOME OVER 20 YEARS, WITH A JOB GUARANTEE: v0.6.1 RETESTED (its money "
      "settings: monthly, no interest)")
    p("=" * 118)
    p("  Tax rule: functional finance, raising the tax to at most 95% (v0.6.1) or 40%.")
    ys = (5, 10, 15, 20)
    p(f"    {'tax rule':<10}{'JG work':<25}" + "".join(f"{'short y' + str(y):>10}" for y in ys)
      + f"{'20-y avg':>10}" + "".join(f"{'secure y' + str(y):>11}" for y in (10, 15, 20))
      + f"{'commons':>9}{'output':>8}")
    for cap, group in (("to 95%", LONGRUN), ("to 40%", LONGCAP)):
        for v in group:
            a = R[("L", cap, v)]
            p(f"    {cap:<10}{v:<25}" + "".join(f"{yr(a, 'short_series', y):>10.1%}" for y in ys)
              + f"{mean(a, 'short'):>10.1%}"
              + "".join(f"{yr(a, 'secure_series', y):>11.0%}" for y in (10, 15, 20))
              + f"{mean(a, 'prov_end'):>9.0%}{yr(a, 'y_series', 20):>8.2f}")
        p("")
    p("=" * 118)
    p("4. INTEREST ON PUBLIC DEBT (20 years; JG commons work with 0.5 materials; yearly "
      "indexation)")
    p("=" * 118)
    p("  real rate = above expected inflation; debt = public debt / yearly output; interest = "
      "payments, % of output in year 20;\n  top saver = share of savings, and so of interest, "
      "held by the richest tenth of savers.")
    p(f"    {'economy, rules':<25}{'tax rule':<12}{'rate':>6}{'debt y10':>10}{'debt y20':>10}"
      f"{'interest':>10}{'tax y20':>9}{'infl':>7}{'secure':>8}{'short':>7}{'top saver':>11}")
    for e, r in PLACES:
        for rule in RULES:
            for i in RATES:
                a = R[("I", e, r, rule, i)]
                p(f"    {e + ', ' + r:<25}{rule:<12}{'none' if i is None else f'{i:.0%}':>6}"
                  f"{yr(a, 'debt_series', 10):>10.2f}{yr(a, 'debt_series', 20):>10.2f}"
                  f"{yr(a, 'int_series', 20):>10.1%}{yr(a, 'tax_series', 20):>9.1%}"
                  f"{mean(a, 'b_infl'):>7.1%}{mean(a, 'base_secure'):>8.0%}{mean(a, 'short'):>7.1%}"
                  f"{mean(a, 'sav10'):>11.0%}")
        p("")
    p("Starting taxes (balance normal times without JG, interest or materials): "
      + "; ".join(f"{e} {r} {cal[(e, r)][0]:.0%}" for e, r in PLACES))


INK = {"blue": "#257de0", "green": "#00875f", "orange": "#d9480f", "gray": "#7a7a7a"}


def plot_money(R, path):
    """(a) shortfall and (b) inflation against a fixed tax, lean economy; (c) lean basic income
    over 20 years by what the job guarantee does; (d) public debt with and without interest."""
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9,
                         "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.titlelocation": "left", "legend.frameon": False,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.8))
    tax = np.array(TAXES) * 100
    new, old = "yearly, 2% interest", "monthly, no interest"
    look = {("Basic income", new): ("basic income", INK["blue"], "-", "o"),
            ("Basic income", old): ("basic income, v0.6 settings", INK["gray"], ":", "^"),
            ("Top-up", new): ("top-up", INK["orange"], "--", "s")}
    for ax, key, lab, title in (
            (axes[0, 0], "short", "essentials shortfall (% of need)",
             "Lean economy: shortage grows with the tax"),
            (axes[0, 1], "b_infl", "inflation (% a year)",
             "Lean economy: prices race at every tax")):
        for (r, st), (lab_r, c, ls, mk) in look.items():
            m, h = zip(*[ci([x[key] * 100 for x in R[("T", r, st, t)]]) for t in TAXES])
            ax.errorbar(tax, m, yerr=h, color=c, ls=ls, marker=mk, ms=4, lw=1.5, capsize=2,
                        label=lab_r)
        ax.set_xlabel("fixed tax on earnings (%)")
        ax.set_ylabel(lab)
        ax.set_title(title)
    axes[0, 0].legend(loc="upper left")
    axes[0, 0].set_ylim(-3, 118)
    axes[0, 0].set_yticks(range(0, 101, 20))
    axes[0, 1].set_ylim(0, 108)
    yrs = (np.arange(LONG) + 1) / 12
    ax = axes[1, 0]
    for v, lab, c, ls in (("commons, 0.5 materials", "commons, needing materials",
                           INK["orange"], "-"),
                          ("same, 20% reserved", "same, 20% of output reserved",
                           INK["green"], "-."),
                          ("essentials", "essentials", INK["blue"], "--"),
                          ("commons, no materials", "commons, no materials (v0.6.1)",
                           INK["gray"], ":")):
        ax.plot(yrs, 100 * np.mean([x["short_series"] for x in R[("L", "to 95%", v)]], axis=0),
                color=c, ls=ls, lw=1.6, label=lab)
    ax.set_ylim(0, 112)
    ax.set_title("Lean basic income: what JG workers do")
    ax.set_xlabel("years")
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_ylabel("essentials shortfall (% of need)")
    ax.legend(loc="upper left", ncol=1, labelspacing=0.25)
    ax = axes[1, 1]
    for rule, i, lab, c, ls in (("fixed tax", 0.04, "fixed tax, 4% interest", INK["orange"], "-"),
                                ("fixed tax", 0.02, "fixed tax, 2% interest", INK["green"], "-."),
                                ("fixed tax", None, "fixed tax, no interest", INK["gray"], ":"),
                                ("functional", 0.04, "functional, 4% interest", INK["blue"], "--")):
        ax.plot(yrs, 100 * np.mean([x["debt_series"] for x in
                                    R[("I", "lean", "Conditional", rule, i)]], axis=0),
                color=c, ls=ls, lw=1.6, label=lab)
    ax.set_title("Lean, means-tested: interest needs a tax rule")
    ax.set_xlabel("years")
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_ylabel("public debt (% of yearly output)")
    ax.legend(loc="upper left", labelspacing=0.25)
    for ax, letter in zip(axes.flat, "abcd"):
        ax.margins(x=0.03)
        ax.text(-0.16, 1.04, letter, transform=ax.transAxes, fontsize=10, fontweight="bold",
                va="bottom")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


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
                    help="redraw the figure from v062_cache.pkl without simulating")
    a = ap.parse_args()
    if a.replot:
        import pickle
        with open("v062_cache.pkl", "rb") as fh:
            plot_money(pickle.load(fh), "v062_money.png")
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
    reg61 = regression_v061()
    neu = neutrality_test()
    R = experiments(a.n, a.seeds, a.jobs)
    import pickle
    with open("v062_cache.pkl", "wb") as fh:
        pickle.dump(R, fh)
    sys.stdout = Tee("v062_results.txt")
    report(R, a.seeds, reg, reg61, neu)
    plot_money(R, "v062_money.png")
    print("\nSaved v062_results.txt, v062_money.png")
