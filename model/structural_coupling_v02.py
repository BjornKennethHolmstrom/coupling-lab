"""
Structural Coupling and Vulnerability — pilot model v0.2  (ICA-01)

What changed from v0.1
1. Institutions are built from FEATURE SWITCHES, so single rules can be
   changed one at a time and pairs of changes tested for interaction.
2. Every experiment is a TWIN RUN: the same world is copied after burn-in,
   one copy is disturbed, the other is not, and both share the same random
   numbers. Differences between the twins are therefore caused by the
   disturbance, not by chance or background churn.
3. Disturbances can ENTER ANY DOMAIN: job loss (income), loss of tenancy
   (housing), illness (health), or a bandwidth shock such as bereavement or
   burnout (capacity). This gives a 4x4 causal matrix per configuration:
   C[i, j] = extra deprivation-months in domain j caused by a shock to i,
   plus a column for extra deprivation among households that were NOT hit.
4. Conditionality can have a legitimate effect: `activation_boost`
   multiplies the job-finding chance of people who comply with job-search
   requirements. Default 1.0 (no effect); its sensitivity is tested.
   Caveat: there is no competition for vacancies, so a boost never displaces
   another job-seeker. Under scarce jobs this overstates activation.
5. Jobs can now be lost through ill health, depleted capacity or eviction,
   so shocks outside income can reach income.
6. Kin transfers are computed after the state budget is rationed.

Unchanged and still to come: people differ only in wages, savings, baseline
health and capacity, and thresholds. Admin friction, fit with available roles,
plural responses to security and "is the way back still open" belong to the
next (person-level) version. "Lasting harm" here is still the conventional,
narrow notion: being deprived in some domain at the horizon.

Usage
    python3 structural_coupling_v02.py              # all experiments + figures
    python3 structural_coupling_v02.py --quick      # fewer households/seeds
    python3 structural_coupling_v02.py --rules      # print rule sets
Requires numpy and matplotlib. Synthetic parameters: results describe the
model, not any real society.
"""

from __future__ import annotations

import argparse
import copy
from dataclasses import dataclass
from itertools import combinations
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


def _months(x: float) -> str:
    return "never" if not np.isfinite(x) else f"{x:g} months"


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
    return Rule(
        "Jobseeker allowance", who + ", not under sanction", "may",
        f"receive {lvl:.0%} of need",
        "they comply with job-search requirements" if req else "always", oe,
        target=lambda w: (~w.employed) & (w.spell > wait) & (w.savings < lim)
        & (w.sanction == 0),
        condition=(lambda w: w.complied) if req else ALL,
        effect=eff, or_else=or_else)


def income_floor_rule(level: float) -> Rule:
    return Rule("Income floor", "Every resident", "may",
                f"have income topped up to {level:.0%} of need", "always", "—",
                ALL, ALL,
                lambda w, m: w.claim.__setitem__(m, w.claim[m]
                                                 + np.maximum(0, level - w.earn[m])))


def housing_allowance_rule() -> Rule:
    def eff(w, m):
        gap = np.maximum(0, NEED - w.earn - w.claim)
        w.claim[m] += np.minimum(RENT, gap)[m]
    return Rule("Housing allowance", "Every resident", "may",
                "have rent covered up to the remaining shortfall",
                "income is below need", "—", ALL,
                lambda w: w.earn + w.claim < NEED, eff)


def minimal_assistance_rule(level: float, lim: float = 0.5) -> Rule:
    return Rule("Minimal assistance",
                f"Unemployed people with savings below {lim:g} months", "may",
                f"receive {level:.0%} of need", "always", "—",
                lambda w: (~w.employed) & (w.savings < lim), ALL,
                lambda w, m: w.claim.__setitem__(m, w.claim[m] + level))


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
    oe = (f"arrears accrue; eviction after {_months(evict_after)}"
          if np.isfinite(evict_after) else "arrears accrue; no eviction into homelessness")
    return Rule("Rent obligation", "Housed tenants", "must", "pay rent",
                "unmet need leaves rent payable", oe,
                lambda w: ~w.evicted, lambda w: w.unmet <= 0.2, pay, default)


def health_rule(universal: bool) -> Rule:
    return Rule("Health care", "Every resident", "may", "receive health care",
                "always" if universal else "they are employed (insurance through work)",
                "—" if universal else "slower recovery of health", ALL,
                ALL if universal else (lambda w: w.employed),
                lambda w, m: w.care_access.__setitem__(m, True))


# ---------------------------------------------------------------------------
# Configurations as feature switches
# ---------------------------------------------------------------------------
CONDITIONAL = dict(
    benefit_level=0.65, wait=1, asset_limit=1.0, compliance_required=True,
    sanctions=True, sanction_months=3, activation_boost=1.0,
    income_floor=0.0, housing_allowance=False, evict_after=2.0,
    universal_health=False, minimal_assistance=0.0, kin_obligation=False,
    fiscal_capacity=0.30, rehouse_base=0.03)

BASE_CONFIGS = {
    "Conditional": CONDITIONAL,
    "Universal": {**CONDITIONAL, "benefit_level": 0.0, "income_floor": 0.60,
                  "housing_allowance": True, "evict_after": np.inf,
                  "universal_health": True, "rehouse_base": 0.5},
    "Family": {**CONDITIONAL, "benefit_level": 0.0, "minimal_assistance": 0.30,
               "kin_obligation": True, "evict_after": 4.0, "universal_health": True},
}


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
    def __init__(self, n: int, cfg: Config, rng: np.random.Generator):
        self.n, self.cfg, self.rng = n, cfg, rng
        idx = np.arange(n)
        self.kin = idx // KIN_SIZE
        self.region = self.kin // KIN_PER_REGION
        self.n_kin = int(self.kin.max()) + 1
        # heterogeneity (drawn identically for every configuration: same people)
        self.wage = 1.0 + rng.lognormal(np.log(0.30), 0.5, n)
        self.h0 = np.clip(rng.beta(12, 2, n), 0.5, 1.0)
        self.c0 = np.clip(rng.beta(12, 2, n), 0.5, 1.0)
        self.save_rate = rng.uniform(0.2, 0.5, n)
        self.savings = rng.exponential(1.0, n)
        self.thr = np.stack([0.10 + rng.normal(0, 0.02, n),
                             0.50 + rng.normal(0, 0.03, n),
                             0.60 + rng.normal(0, 0.03, n),
                             0.50 + rng.normal(0, 0.03, n)], axis=1)
        # state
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
        self.earn, self.claim, self.unmet = z(), z(), z()
        self.kin_in, self.kin_out, self.kin_step, self.care_step = z(), z(), z(), z()
        self.state_cost = 0.0

    def deprived(self) -> np.ndarray:
        vals = np.stack([-self.unmet, self.house, self.health, self.cap], axis=1)
        thr = self.thr * np.array([-1, 1, 1, 1])
        return vals < thr

    def step(self) -> None:
        n, f, cfg = self.n, self.cfg.f, self.cfg
        # a fixed number of draws per step keeps twin worlds on the same random path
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
        for r in cfg.transfer:
            r.apply(self)
        budget = f["fiscal_capacity"] * n * NEED
        if self.claim.sum() > budget:
            self.claim *= budget / self.claim.sum()
        self.state_cost = self.claim.sum()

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
# Disturbances and twin runs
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


def perturb(w: World, S: Mask, entry: str, kind: str) -> None:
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


def twin(features: dict, entry: str, kind: str, n: int, seed: int,
         horizon: int = 60, burn_in: int = 24) -> dict:
    w = World(n, Config("x", features), np.random.default_rng(seed))
    for _ in range(burn_in):
        w.step()
    S = choose_shocked(w, kind, np.random.default_rng(10_000 + seed))
    base = copy.deepcopy(w)
    perturb(w, S, entry, kind)
    tb, ts = Tracker(n), Tracker(n)
    for _ in range(horizon):
        base.step()
        w.step()
        tb.record(base)
        ts.record(w)
    dd, k = ts.dep - tb.dep, S.sum()
    return dict(
        row=dd[S].mean(0),                                   # per domain, per shocked hh
        others=dd[~S].sum() / k,                             # spillover, per shocked hh
        excess=dd[S].sum(1).mean(),
        lasting=ts.last[S].any(1).mean() - tb.last[S].any(1).mean(),
        state=(ts.state - tb.state) / k,
        kin=(ts.kin - tb.kin) / k,
        care=(ts.care - tb.care) / k,
        unmet=(ts.unmet - tb.unmet).sum() / k)


def mean_twin(features, entry, kind, n, seeds) -> dict:
    rs = [twin(features, entry, kind, n, s) for s in range(seeds)]
    out = {k: np.mean([r[k] for r in rs], axis=0) for k in rs[0]}
    out["excess_sd"] = float(np.std([r["excess"] for r in rs]))
    return out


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
    ("Universal health care", {"universal_health": True}),
    ("Housing allowance", {"housing_allowance": True}),
    ("Replace benefit with 60% floor *", {"benefit_level": 0.0, "income_floor": 0.60}),
]
PAIR_SET = ["No savings test", "No sanctions", "No eviction into homelessness",
            "Universal health care", "Housing allowance"]
SETTINGS = [("income", "correlated"), ("health", "idiosyncratic")]


def exp_causal_matrices(n, seeds):
    out = {}
    for name, feat in BASE_CONFIGS.items():
        rows = [mean_twin(feat, e, "idiosyncratic", n, seeds) for e in DOMAINS]
        out[name] = (np.array([r["row"] for r in rows]), np.array([r["others"] for r in rows]))
    return out


def exp_rule_isolation(n, seeds):
    res = {}
    for entry, kind in SETTINGS:
        key = (entry, kind)
        res[key] = {"Conditional (baseline)": mean_twin(CONDITIONAL, entry, kind, n, seeds)}
        for name, over in SINGLE:
            res[key][name] = mean_twin({**CONDITIONAL, **over}, entry, kind, n, seeds)
    return res


def exp_interactions(n, seeds, entry="income", kind="correlated", single=None):
    lookup = dict(SINGLE)
    base = single["Conditional (baseline)"]["excess"]
    gain = {k: base - single[k]["excess"] for k in PAIR_SET}
    rows = []
    for a, b in combinations(PAIR_SET, 2):
        r = mean_twin({**CONDITIONAL, **lookup[a], **lookup[b]}, entry, kind, n, seeds)
        g_ab = base - r["excess"]
        rows.append((a, b, gain[a], gain[b], g_ab, g_ab - gain[a] - gain[b]))
    return rows


def exp_activation(n, seeds, entry="income", kind="correlated"):
    rows = []
    for b in (1.0, 1.25, 1.5, 2.0):
        r = mean_twin({**CONDITIONAL, "activation_boost": b}, entry, kind, n, seeds)
        rows.append((f"Conditional, activation x{b:g}", r))
    for b in (1.0, 1.5):
        r = mean_twin({**CONDITIONAL, "activation_boost": b, "sanctions": False}, entry, kind, n, seeds)
        rows.append((f"No sanctions, activation x{b:g}", r))
    r = mean_twin({**CONDITIONAL, "compliance_required": False}, entry, kind, n, seeds)
    rows.append(("No compliance requirement", r))
    return rows


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
def print_matrices(mats):
    print("\nCAUSAL MATRIX (idiosyncratic shock to 5% of households; twin-run differences)")
    print("rows: domain the shock enters; columns: extra deprivation-months per shocked household")
    for name, (C, oth) in mats.items():
        print(f"\n  {name}")
        print("  " + f"{'entry':<10}" + "".join(f"{d:>10}" for d in DOMAINS)
              + f"{'others':>10}{'total':>9}{'outside':>9}")
        for i, d in enumerate(DOMAINS):
            tot = C[i].sum()
            out = (tot - C[i, i]) / tot if tot > 1e-9 else np.nan
            print("  " + f"{d:<10}" + "".join(f"{v:>10.2f}" for v in C[i])
                  + f"{oth[i]:>10.2f}{tot:>9.2f}{out:>9.0%}")
    print("\n  'others' = extra deprivation-months among households NOT shocked, per shocked "
          "household;\n  'outside' = share of the shocked household's harm that lands outside "
          "the entry domain.")


def print_isolation(res):
    for (entry, kind), rows in res.items():
        base = rows["Conditional (baseline)"]
        print(f"\nRULE ISOLATION — shock enters {entry}, {kind}")
        print(f"  {'variant':<36}{'excess dep-mo':>14}{'change':>8}{'lasting':>9}"
              f"{'Δstate':>8}{'Δunmet':>8}")
        for name, r in rows.items():
            ch = (r["excess"] - base["excess"]) / base["excess"]
            print(f"  {name:<36}{r['excess']:>9.1f} ±{r['excess_sd']:<4.1f}{ch:>8.0%}"
                  f"{r['lasting']:>9.0%}{r['state']:>8.1f}{r['unmet']:>8.1f}")
    print("  * replaces the benefit rule set; not a single-rule change.  "
          "± = sd across seeds.  Δstate/Δunmet in months of need per shocked household.")


def print_interactions(rows):
    print("\nINTERACTIONS (income, correlated): gains in avoided deprivation-months")
    print(f"  {'A':<31}{'B':<31}{'gain A':>8}{'gain B':>8}{'A+B':>8}{'synergy':>9}")
    for a, b, ga, gb, gab, syn in rows:
        print(f"  {a:<31}{b:<31}{ga:>8.1f}{gb:>8.1f}{gab:>8.1f}{syn:>9.1f}")
    print("  synergy > 0: the pair does more than the sum of its parts; < 0: they overlap.")


def print_activation(rows):
    print("\nLEGITIMATE PURPOSE TEST: activation effect of conditionality (income, correlated)")
    print(f"  {'variant':<36}{'excess dep-mo':>14}{'lasting':>9}{'Δstate':>8}")
    for name, r in rows:
        print(f"  {name:<36}{r['excess']:>14.1f}{r['lasting']:>9.0%}{r['state']:>8.1f}")


def plot_matrices(mats, path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list(
        "blue", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
    ink, ink2 = "#191919", "#666666"
    vmax = max(max(C.max(), o.max()) for C, o in mats.values())
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.4), dpi=130)
    cols = DOMAINS + ["others"]
    for ax, (name, (C, oth)) in zip(axes, mats.items()):
        M = np.column_stack([C, oth])
        ax.imshow(np.clip(M, 0, None), cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                v = M[i, j]
                ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=9,
                        color="white" if v > 0.55 * vmax else ink)
        ax.axvline(D - 0.5, color="white", lw=4)
        ax.set_xticks(range(len(cols)), cols, fontsize=9, color=ink2)
        ax.set_yticks(range(D), [f"{d} shock" for d in DOMAINS], fontsize=9, color=ink2)
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(name, loc="left", fontsize=11, color=ink)
    fig.suptitle("Where a shock spreads: extra deprivation-months per shocked household "
                 "(twin-run differences; 'others' = households not shocked). Simulated.",
                 x=0.01, ha="left", fontsize=11, color=ink)
    fig.tight_layout()
    fig.savefig(path)


def plot_isolation(res, path):
    import matplotlib.pyplot as plt
    ink, ink2, blue = "#191919", "#666666", "#257de0"
    keys = list(res)
    first = res[keys[0]]
    base0 = first["Conditional (baseline)"]["excess"]
    names = sorted([k for k in first if k != "Conditional (baseline)"],
                   key=lambda k: first[k]["excess"])
    fig, axes = plt.subplots(1, len(keys), figsize=(15, 5.2), dpi=130)
    for ax, key in zip(axes, keys):
        rows = res[key]
        base = rows["Conditional (baseline)"]["excess"]
        y = np.arange(len(names))[::-1]
        pct = np.array([(base - rows[k]["excess"]) / base * 100 for k in names])
        bars = ax.barh(y, pct, color=blue, height=0.6)
        for b, k in zip(bars, names):
            if k.endswith("*"):
                b.set_hatch("///")
                b.set_facecolor("#84b9f3")
                b.set_edgecolor("white")
        base_state = rows["Conditional (baseline)"]["state"]
        for yi, p, k in zip(y, pct, names):
            p_txt = "0" if abs(p) < 0.5 else f"{p:.0f}"
            ax.text(max(p, 0) + 1.5, yi,
                    f"{p_txt}%   (state cost {rows[k]['state'] - base_state:+.1f})",
                    va="center", fontsize=8.5, color=ink)
        ax.axvline(0, color="#999999", lw=0.8)
        ax.set_xlim(min(-5, pct.min() - 5), max(40, pct.max() + 35))
        ax.set_yticks(y, names, fontsize=9, color=ink)
        ax.tick_params(axis="x", colors=ink2, labelsize=8.5)
        ax.tick_params(axis="y", length=0)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_color("#cccccc")
        ax.set_xlabel("reduction in shock-caused deprivation-months vs Conditional (%)",
                      fontsize=9, color=ink2)
        ax.set_title(f"Shock enters {key[0]} ({key[1]}); baseline "
                     f"{base:.0f} deprivation-months", loc="left", fontsize=10.5, color=ink)
    fig.suptitle("One rule at a time, starting from the Conditional configuration. "
                 "Hatched = replaces several rules. State cost = change vs baseline, months of "
                 "need per shocked household. Simulated.", x=0.01, ha="left", fontsize=10.5, color=ink)
    fig.tight_layout()
    fig.savefig(path)


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--rules", action="store_true")
    a = ap.parse_args()
    if a.quick:
        a.n, a.seeds = 2000, 2
    if a.rules:
        for name, feat in BASE_CONFIGS.items():
            print(f"\n{name}")
            for r in Config(name, feat).rules():
                print("  " + str(r))
        raise SystemExit

    mats = exp_causal_matrices(a.n, a.seeds)
    print_matrices(mats)
    iso = exp_rule_isolation(a.n, a.seeds)
    print_isolation(iso)
    inter = exp_interactions(a.n, a.seeds, single=iso[SETTINGS[0]])
    print_interactions(inter)
    print_activation(exp_activation(a.n, a.seeds))
    plot_matrices(mats, "v02_causal_matrix.png")
    plot_isolation(iso, "v02_rule_isolation.png")
    print("\nFigures: v02_causal_matrix.png, v02_rule_isolation.png")
