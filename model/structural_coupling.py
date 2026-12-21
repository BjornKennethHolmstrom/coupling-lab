"""
Structural Coupling and Vulnerability — minimal pilot model (v0.1)

Question: how do institutional rules amplify, attenuate or displace the same
disturbance across life domains?

Design
- Heterogeneous households, monthly steps, four life domains:
  income adequacy, housing security, health, recovery capacity ("bandwidth").
- Institutions are lists of rules in Ostrom's ADICO form:
  Attribute (who), Deontic (may / must / must not), aIm (what),
  Condition (when), Or else (consequence of failing the condition).
  Each rule acts on households where Attribute holds: the aim applies where the
  Condition holds and the Or-else applies where it fails.
- Three synthetic configurations (no national identities):
    CONDITIONAL  means-tested, compliance-conditioned benefit with sanctions;
                 eviction after 2 months of arrears; health care tied to a job.
    UNIVERSAL    unconditional floor + housing allowance; universal health care;
                 no eviction into homelessness.
    FAMILY       minimal state floor; kin must share any surplus;
                 caring costs fall on the givers.
- Two shocks, same kind of disturbance (job loss):
    idiosyncratic  5% of households at random
    correlated     ~40% of households, clustered by region (so kin are hit
                   together and local labour demand falls)
- State spending is limited by a fiscal-capacity parameter, so a buffer can
  itself be overwhelmed by a correlated shock (coupling at the macro level).

Outputs (for shocked households over the horizon)
- deprivation-months per household (how long deprivation lasts)
- cascade breadth: distinct domains deprived per household
- R_dis: a disadvantage "reproduction number", estimated as the spectral radius
  of an empirical next-generation matrix M[i, j] = expected onsets in domain j
  within W months after an onset in domain i. Approximate: it counts what
  follows an onset, not what was caused by it.
- recovery time and share still trapped at the horizon
- where the burden goes: state cost, kin transfers, care burden on givers,
  unmet need, and new deprivations among households that were NOT shocked.

Usage
    python3 structural_coupling.py                # runs everything, saves a figure
    python3 structural_coupling.py --n 8000 --seeds 5
Requires numpy and matplotlib.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
NEED = 1.0            # monthly need, the unit of account
RENT = 0.35           # share of need that is rent
KIN_SIZE = 4          # households per kin group
KIN_PER_REGION = 25   # kin groups per region (=100 households)
DOMAINS = ["income", "housing", "health", "capacity"]
D = len(DOMAINS)


# ---------------------------------------------------------------------------
# Rules (ADICO)
# ---------------------------------------------------------------------------
Mask = np.ndarray


@dataclass
class Rule:
    name: str
    attribute: str                      # who, in words
    deontic: str                        # "may" | "must" | "must not"
    aim: str                            # what, in words
    condition_text: str                 # when, in words
    or_else_text: str                   # consequence, in words
    target: Callable[["World"], Mask]   # Attribute as a mask
    condition: Callable[["World"], Mask]
    effect: Callable[["World", Mask], None]
    or_else: Optional[Callable[["World", Mask], None]] = None

    def apply(self, w: "World") -> None:
        t = self.target(w)
        if not t.any():
            return
        c = self.condition(w)
        ok, fail = t & c, t & ~c
        if ok.any():
            self.effect(w, ok)
        if self.or_else is not None and fail.any():
            self.or_else(w, fail)

    def __str__(self) -> str:
        return (f"[{self.name}] {self.attribute} {self.deontic} {self.aim}, "
                f"if {self.condition_text}; or else {self.or_else_text}.")


@dataclass
class Config:
    name: str
    transfer_rules: list[Rule]
    housing_rules: list[Rule]
    health_rules: list[Rule]
    fiscal_capacity: float = 0.30      # state budget as share of n * NEED per month
    rehouse_base: float = 0.03         # monthly chance of rehousing when evicted
    rehouse_employed: float = 0.12     # extra chance when employed
    describe: str = ""

    def rules(self) -> list[Rule]:
        return self.transfer_rules + self.housing_rules + self.health_rules


# ---------------------------------------------------------------------------
# World state
# ---------------------------------------------------------------------------
class World:
    def __init__(self, n: int, cfg: Config, rng: np.random.Generator):
        self.n, self.cfg, self.rng = n, cfg, rng
        idx = np.arange(n)
        self.kin = idx // KIN_SIZE
        self.region = self.kin // KIN_PER_REGION
        self.n_kin = self.kin.max() + 1

        # heterogeneity
        self.wage = 1.0 + rng.lognormal(np.log(0.30), 0.5, n)   # all jobs cover need
        self.h0 = np.clip(rng.beta(12, 2, n), 0.5, 1.0)          # baseline health
        self.c0 = np.clip(rng.beta(12, 2, n), 0.5, 1.0)          # baseline capacity
        self.save_rate = rng.uniform(0.2, 0.5, n)

        # state
        self.employed = np.ones(n, bool)
        self.savings = rng.exponential(1.0, n)                   # months of need
        self.health = self.h0.copy()
        self.cap = self.c0.copy()
        self.house = np.ones(n)
        self.arrears = np.zeros(n, int)
        self.evicted = np.zeros(n, bool)
        self.sanction = np.zeros(n, int)
        self.spell = np.zeros(n, int)                            # unemployment spell
        self.demand = np.ones(n)                                 # local labour demand
        self.care_access = np.ones(n, bool)

        # deprivation thresholds (household-specific)
        self.thr = {
            "income": 0.10 + rng.normal(0, 0.02, n),   # unmet share of need
            "housing": 0.50 + rng.normal(0, 0.03, n),
            "health": 0.60 + rng.normal(0, 0.03, n),
            "capacity": 0.50 + rng.normal(0, 0.03, n),
        }

        # per-step scratch
        self.earn = np.zeros(n)
        self.claim = np.zeros(n)
        self.kin_in = np.zeros(n)
        self.kin_out = np.zeros(n)
        self.care_load = np.zeros(n)
        self.unmet = np.zeros(n)
        self.complied = np.ones(n, bool)
        self.state_cost = 0.0

    # --- helpers used by rules -------------------------------------------
    def shortfall(self) -> np.ndarray:
        return np.maximum(0.0, NEED - self.earn - self.claim)

    def deprived(self) -> np.ndarray:
        """Boolean array (n, D) of current deprivation per domain."""
        return np.stack([
            self.unmet > self.thr["income"],
            self.house < self.thr["housing"],
            self.health < self.thr["health"],
            self.cap < self.thr["capacity"],
        ], axis=1)

    # --- one month ---------------------------------------------------------
    def step(self) -> None:
        rng, n, cfg = self.rng, self.n, self.cfg

        # 1. labour market: finding a job depends on capacity, health, demand
        p_find = 0.25 * self.cap * self.health * self.demand
        found = (~self.employed) & (rng.random(n) < p_find)
        self.employed |= found
        self.spell = np.where(self.employed, 0, self.spell + 1)
        self.sanction = np.maximum(0, self.sanction - 1)
        self.demand = np.minimum(1.0, self.demand + 0.04)        # slow local recovery

        # compliance with job-search conditions is a bandwidth phenomenon
        self.complied = rng.random(n) < 1 / (1 + np.exp(-12 * (self.cap - 0.5)))

        # 2. earnings and state transfers
        self.earn = self.wage * self.employed
        self.claim = np.zeros(n)
        for r in cfg.transfer_rules:
            r.apply(self)
        budget = cfg.fiscal_capacity * n * NEED
        total = self.claim.sum()
        if total > budget:                                       # rationing
            self.claim *= budget / total
        self.state_cost = self.claim.sum()

        # 3. kin transfers happen inside transfer rules (FAMILY); resources:
        resources = self.earn + self.claim + self.kin_in - self.kin_out
        gap = NEED - resources
        draw = np.clip(gap, 0, None)
        draw = np.minimum(draw, self.savings)
        self.savings -= draw
        self.savings += self.save_rate * np.clip(-gap, 0, None)
        self.unmet = np.clip(gap - draw, 0, None)

        # 4. housing rules (obligations and protections)
        for r in cfg.housing_rules:
            r.apply(self)
        rehouse = self.evicted & (rng.random(n) < cfg.rehouse_base
                                  + cfg.rehouse_employed * self.employed)
        self.evicted &= ~rehouse
        self.house = np.where(self.evicted, 0.15,
                              np.clip(1.0 - 0.2 * self.arrears, 0.2, 1.0))

        # 5. health
        self.care_access[:] = False
        for r in cfg.health_rules:
            r.apply(self)
        stress = (0.6 * np.minimum(self.unmet, 1.0) + 0.5 * (1 - self.house)
                  + 0.2 * (self.sanction > 0) + 0.1 * (~self.employed)
                  + 0.5 * self.care_load)
        r_h = np.where(self.care_access, 0.08, 0.02)
        self.health = np.clip(self.health + r_h * (self.h0 - self.health)
                              - 0.06 * stress, 0, 1)

        # 6. recovery capacity (scarcity narrows bandwidth; caring uses it)
        target = (self.c0 * (0.4 + 0.6 * self.health)
                  * (1 - 0.5 * np.minimum(self.unmet, 1.0))
                  * (0.5 + 0.5 * self.house)
                  - 0.6 * self.care_load)
        self.cap = np.clip(self.cap + 0.25 * (target - self.cap), 0, 1)

        # reset per-step kin flows
        self.kin_in[:] = 0
        self.kin_out[:] = 0
        self.care_load[:] = 0


# ---------------------------------------------------------------------------
# Rule library
# ---------------------------------------------------------------------------
ALL = lambda w: np.ones(w.n, bool)                 # noqa: E731
UNEMPLOYED = lambda w: ~w.employed                 # noqa: E731


def _grant(amount_fn):
    def eff(w: World, m: Mask) -> None:
        w.claim[m] += amount_fn(w)[m]
    return eff


def jobseeker_benefit(level=0.65, wait=1, asset_limit=1.0, sanction_months=3):
    return Rule(
        name="Jobseeker allowance",
        attribute=f"Unemployed people with savings below {asset_limit} months, "
                  f"after a {wait}-month wait and not under sanction",
        deontic="may", aim=f"receive {level:.0%} of need",
        condition_text="they comply with job-search requirements",
        or_else_text=f"benefit is withdrawn for {sanction_months} months",
        target=lambda w: (~w.employed) & (w.spell > wait)
        & (w.savings < asset_limit) & (w.sanction == 0),
        condition=lambda w: w.complied,
        effect=_grant(lambda w: np.full(w.n, level)),
        or_else=lambda w, m: w.sanction.__setitem__(m, sanction_months),
    )


def income_floor(level=0.60):
    return Rule(
        name="Income floor",
        attribute="Every resident", deontic="may",
        aim=f"have income topped up to {level:.0%} of need",
        condition_text="always", or_else_text="—",
        target=ALL, condition=ALL,
        effect=_grant(lambda w: np.maximum(0, level - w.earn)),
    )


def housing_allowance():
    return Rule(
        name="Housing allowance",
        attribute="Every resident", deontic="may",
        aim="have rent covered up to the remaining shortfall",
        condition_text="income is below need", or_else_text="—",
        target=ALL, condition=lambda w: w.shortfall() > 0,
        effect=_grant(lambda w: np.minimum(RENT, w.shortfall())),
    )


def minimal_assistance(level=0.30, asset_limit=0.5):
    return Rule(
        name="Minimal assistance",
        attribute=f"Unemployed people with savings below {asset_limit} months",
        deontic="may", aim=f"receive {level:.0%} of need",
        condition_text="always", or_else_text="—",
        target=lambda w: (~w.employed) & (w.savings < asset_limit),
        condition=ALL,
        effect=_grant(lambda w: np.full(w.n, level)),
    )


def kin_obligation(give_share=0.6, savings_share=0.2, care_cost=0.5):
    def eff(w: World, m: Mask) -> None:
        # The rule runs before rationing; it uses unrationed claims. Good enough
        # for v0.1, noted as a known simplification.
        gap = np.maximum(0, NEED - w.earn - w.claim)
        income_surplus = np.maximum(0, w.earn + w.claim - NEED)
        can_give = np.where(gap > 0, 0,
                            give_share * income_surplus + savings_share * w.savings)
        pool = np.bincount(w.kin, can_give, minlength=w.n_kin)
        need_k = np.bincount(w.kin, gap, minlength=w.n_kin)
        covered = np.minimum(pool, need_k)
        recv_frac = np.divide(covered, need_k, out=np.zeros_like(covered), where=need_k > 0)
        give_frac = np.divide(covered, pool, out=np.zeros_like(covered), where=pool > 0)
        received = gap * recv_frac[w.kin]
        given = can_give * give_frac[w.kin]
        from_income = np.minimum(given, give_share * income_surplus)
        w.savings -= (given - from_income)
        w.kin_in += received
        w.kin_out += from_income
        w.care_load += care_cost * given            # time, worry, care work
        w.kin_given_total += given.sum()
        w.care_total += (care_cost * given).sum()

    return Rule(
        name="Kin obligation",
        attribute="Members of a kin group", deontic="must",
        aim="share surplus with members in shortfall",
        condition_text="they have surplus", or_else_text="the shortfall stays unmet",
        target=ALL, condition=ALL, effect=eff,
    )


def rent_obligation(evict_after=2):
    def pay(w: World, m: Mask) -> None:
        w.arrears[m] = np.maximum(0, w.arrears[m] - 1)

    def default(w: World, m: Mask) -> None:
        w.arrears[m] += 1
        if np.isfinite(evict_after):
            ev = m & (w.arrears >= evict_after) & ~w.evicted
            w.evicted |= ev
            w.arrears[ev] = 0

    txt = (f"arrears accrue; eviction after {evict_after} months"
           if np.isfinite(evict_after) else "arrears accrue; no eviction into homelessness")
    return Rule(
        name="Rent obligation",
        attribute="Housed tenants", deontic="must", aim="pay rent",
        condition_text="unmet need leaves rent payable",
        or_else_text=txt,
        target=lambda w: ~w.evicted,
        condition=lambda w: w.unmet <= 0.2,
        effect=pay, or_else=default,
    )


def health_care(universal: bool):
    return Rule(
        name="Health care",
        attribute="Every resident", deontic="may", aim="receive health care",
        condition_text="always" if universal else "they are employed (insurance through work)",
        or_else_text="—" if universal else "slower recovery of health",
        target=ALL,
        condition=ALL if universal else (lambda w: w.employed),
        effect=lambda w, m: w.care_access.__setitem__(m, True),
    )


def make_configs(fiscal_capacity=0.30) -> list[Config]:
    return [
        Config("Conditional",
               transfer_rules=[jobseeker_benefit()],
               housing_rules=[rent_obligation(evict_after=2)],
               health_rules=[health_care(universal=False)],
               fiscal_capacity=fiscal_capacity,
               describe="means-tested, sanctioned benefit; fast eviction; job-linked care"),
        Config("Universal",
               transfer_rules=[income_floor(), housing_allowance()],
               housing_rules=[rent_obligation(evict_after=np.inf)],
               health_rules=[health_care(universal=True)],
               fiscal_capacity=fiscal_capacity, rehouse_base=0.5,
               describe="unconditional floor + housing allowance; universal care"),
        Config("Family",
               transfer_rules=[minimal_assistance(), kin_obligation()],
               housing_rules=[rent_obligation(evict_after=4)],
               health_rules=[health_care(universal=True)],
               fiscal_capacity=fiscal_capacity,
               describe="minimal state floor; kin share surplus; care burden on givers"),
    ]


# ---------------------------------------------------------------------------
# Experiment
# ---------------------------------------------------------------------------
@dataclass
class Result:
    config: str
    shock: str
    dep_curve: np.ndarray            # mean deprived domains per shocked hh, by month
    dep_months: float
    breadth: float
    r_dis: float
    ngm: np.ndarray
    recovery_times: np.ndarray       # months; np.inf if not recovered
    trapped: float
    burden: dict = field(default_factory=dict)


def choose_shocked(w: World, kind: str, rng) -> Mask:
    if kind == "idiosyncratic":
        return rng.random(w.n) < 0.05
    # correlated: whole regions, 80% of households within them
    regions = rng.permutation(w.region.max() + 1)
    hit = np.zeros(w.n, bool)
    for r in regions:
        if hit.mean() >= 0.40:
            break
        hit |= (w.region == r) & (rng.random(w.n) < 0.8)
    return hit


def run(cfg: Config, shock: str, n=4000, burn_in=24, horizon=60, window=6,
        seed=0) -> Result:
    rng = np.random.default_rng(seed)
    w = World(n, cfg, rng)
    w.kin_given_total = 0.0
    w.care_total = 0.0
    for _ in range(burn_in):
        w.step()

    S = choose_shocked(w, shock, rng)
    w.employed[S] = False
    if shock == "correlated":
        w.demand[S | np.isin(w.region, np.unique(w.region[S]))] = 0.4

    dep0 = w.deprived()
    prev = dep0.copy()
    w.kin_given_total = 0.0
    w.care_total = 0.0
    state_cost = unmet_total = 0.0
    curve = np.zeros(horizon)
    onset_time = np.full((n, D), -1)            # first onset after shock
    onsets = []                                  # (hh, domain, t) all onsets
    ever = np.zeros((n, D), bool)
    ok_streak = np.zeros(n, int)
    recovered_at = np.full(n, np.inf)

    for t in range(horizon):
        w.step()
        dep = w.deprived()
        new = dep & ~prev
        for h, d in zip(*np.nonzero(new)):
            onsets.append((h, d, t))
        first = new & (onset_time < 0)
        onset_time[first] = t
        ever |= dep
        prev = dep
        curve[t] = dep[S].sum(axis=1).mean() if S.any() else 0
        state_cost += w.state_cost
        unmet_total += w.unmet.sum()
        fine = w.employed & ~dep.any(axis=1)
        ok_streak = np.where(fine, ok_streak + 1, 0)
        just = (ok_streak == 3) & np.isinf(recovered_at)
        recovered_at[just] = t - 2

    # next-generation matrix over domains (shocked households)
    on = np.array(onsets) if onsets else np.zeros((0, 3), int)
    on = on[S[on[:, 0]]] if len(on) else on
    M = np.zeros((D, D))
    counts = np.zeros(D)
    if len(on):
        by_h: dict[int, list[tuple[int, int]]] = {}
        for h, d, t in on:
            by_h.setdefault(int(h), []).append((int(d), int(t)))
        for lst in by_h.values():
            for di, ti in lst:
                counts[di] += 1
                followers = {dj for dj, tj in lst if dj != di and ti < tj <= ti + window}
                for dj in followers:
                    M[di, dj] += 1
        M = np.divide(M, counts[:, None], out=np.zeros_like(M), where=counts[:, None] > 0)
    r_dis = float(np.max(np.abs(np.linalg.eigvals(M)))) if M.any() else 0.0

    not_S = ~S
    spill = (ever[not_S] & ~dep0[not_S]).any(axis=1).mean()
    rec = recovered_at[S]
    return Result(
        config=cfg.name, shock=shock, dep_curve=curve,
        dep_months=curve.sum(),
        breadth=(ever[S] & ~dep0[S]).sum(axis=1).mean(),
        r_dis=r_dis, ngm=M, recovery_times=rec,
        trapped=np.isinf(rec).mean(),
        burden={
            "state cost / shocked hh": state_cost / S.sum(),
            "kin transfers / shocked hh": w.kin_given_total / S.sum(),
            "care burden / shocked hh": w.care_total / S.sum(),
            "unmet need / shocked hh": unmet_total / S.sum(),
            "spillover: unshocked hh newly deprived": spill,
        },
    )


def run_all(n=4000, seeds=3, fiscal_capacity=0.30):
    out = {}
    for cfg in make_configs(fiscal_capacity):
        for shock in ("idiosyncratic", "correlated"):
            rs = [run(cfg, shock, n=n, seed=s) for s in range(seeds)]
            out[(cfg.name, shock)] = rs
    return out


def summarise(results) -> None:
    hdr = (f"{'config':<12}{'shock':<15}{'dep-months':>11}{'breadth':>9}"
           f"{'R_dis':>7}{'median rec':>11}{'trapped':>9}"
           f"{'state':>8}{'kin':>7}{'care':>7}{'unmet':>7}{'spill':>7}")
    print(hdr)
    print("-" * len(hdr))
    for (c, s), rs in results.items():
        m = lambda f: np.mean([f(r) for r in rs])               # noqa: E731
        rec = np.concatenate([r.recovery_times for r in rs])
        med = np.median(rec)
        b = lambda k: m(lambda r: r.burden[k])                   # noqa: E731
        print(f"{c:<12}{s:<15}{m(lambda r: r.dep_months):>11.1f}"
              f"{m(lambda r: r.breadth):>9.2f}{m(lambda r: r.r_dis):>7.2f}"
              f"{('>60' if np.isinf(med) else f'{med:.0f}'):>11}"
              f"{m(lambda r: r.trapped):>9.0%}"
              f"{b('state cost / shocked hh'):>8.1f}"
              f"{b('kin transfers / shocked hh'):>7.1f}"
              f"{b('care burden / shocked hh'):>7.1f}"
              f"{b('unmet need / shocked hh'):>7.1f}"
              f"{b('spillover: unshocked hh newly deprived'):>7.1%}")
    print("\nColumns: deprivation-months and breadth per shocked household; R_dis = "
          "spectral radius of the domain next-generation matrix;\nmedian recovery in "
          "months; state/kin/care/unmet in months-of-need per shocked household; "
          "spill = share of unshocked households newly deprived.")


def plot(results, path="structural_coupling.png") -> None:
    import matplotlib.pyplot as plt

    colors = {"Conditional": "#257de0", "Universal": "#f47230", "Family": "#00b894"}
    ink, ink2 = "#191919", "#666666"
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=130)
    for ax in axes:
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#cccccc")
        ax.tick_params(colors=ink2, labelsize=9)
        ax.grid(axis="y", color="#eeeeee", lw=0.8)
        ax.set_axisbelow(True)

    # panels 1-2: deprivation over time (shared y scale)
    ymax = max(np.mean([r.dep_curve for r in rs], axis=0).max()
               for rs in results.values()) * 1.15
    for ax, shock in zip(axes[:2], ("idiosyncratic", "correlated")):
        ends = []
        for cname, col in colors.items():
            curve = np.mean([r.dep_curve for r in results[(cname, shock)]], axis=0)
            ax.plot(np.arange(1, len(curve) + 1), curve, color=col, lw=2)
            ends.append([curve[-1], cname])
        # keep end labels apart (lines that coincide still get separate names)
        ends.sort()
        gap = ymax * 0.06
        for i in range(1, len(ends)):
            ends[i][0] = max(ends[i][0], ends[i - 1][0] + gap)
        for y, cname in ends:
            ax.annotate(cname, (len(curve), y), xytext=(4, 0),
                        textcoords="offset points", va="center", fontsize=9, color=ink)
        ax.set_ylim(0, ymax)
        ax.set_xlim(0, 72)
        ax.set_title(f"{shock.capitalize()} shock", loc="left", fontsize=11, color=ink)
        ax.set_xlabel("months after job loss", color=ink2, fontsize=9)
    axes[0].set_ylabel("deprived life domains per shocked household (of 4)",
                       color=ink2, fontsize=9)

    # panel 3: share recovered over time, solid = idiosyncratic, dashed = correlated
    ax = axes[2]
    months = np.arange(0, 61)
    for cname, col in colors.items():
        for shock, ls in (("idiosyncratic", "-"), ("correlated", "--")):
            rec = np.concatenate([r.recovery_times for r in results[(cname, shock)]])
            share = [(rec <= m).mean() for m in months]
            ax.plot(months, share, color=col, lw=2, ls=ls,
                    label=f"{cname}, {shock}")
    ax.set_ylim(0, 1.02)
    ax.set_title("Share recovered (job + no deprivation, 3 months)",
                 loc="left", fontsize=11, color=ink)
    ax.set_xlabel("months after job loss", color=ink2, fontsize=9)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.legend(frameon=False, fontsize=8, labelcolor=ink, loc="lower right")

    fig.suptitle("Same disturbance, different rules: synthetic configurations "
                 "(simulated, not empirical)", x=0.01, ha="left", fontsize=12, color=ink)
    fig.tight_layout()
    fig.savefig(path)
    print(f"\nFigure saved to {path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--fiscal", type=float, default=0.30,
                    help="state budget per month as share of n * need")
    ap.add_argument("--rules", action="store_true", help="print the rule sets and exit")
    a = ap.parse_args()

    if a.rules:
        for cfg in make_configs(a.fiscal):
            print(f"\n{cfg.name}: {cfg.describe}")
            for r in cfg.rules():
                print("  " + str(r))
        raise SystemExit

    res = run_all(n=a.n, seeds=a.seeds, fiscal_capacity=a.fiscal)
    summarise(res)
    plot(res)
