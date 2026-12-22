"""Checks that the model does what it should. Run it after every change:

    python3 check.py

1. Same as before: the model reproduces v0.6.2 exactly, person by person, month by month.
   If you change how the world works on purpose, this check will fail, as it should: then
   compare the results, and write down the change in DESIGN_LOG.md.
2. Money is only a measure: starting with all prices doubled changes nothing real.
3. The books balance: money only enters or leaves through the state's deficit.
4. Nothing from nothing: goods and materials used never exceed what was made.
5. A benefit without any conditions is an income guarantee: written as two different rules,
   they must give exactly the same society.
6. Misspelled settings are caught.
"""
import copy
import os
import sys

import numpy as np

from coupling import shocks
from coupling.settings import SOCIETIES, Settings
from coupling.world import World

# v0.6.2 settings that v0.7 changed on purpose, set back for the comparison
AS_BEFORE = {"jg_is_a_job": False}
SAME = {        # new name: old name (one value per person unless marked)
    "savings": "savings", "shortfall": "unmet_phys", "health": "health", "capacity": "cap",
    "housing": "house", "employed": "employed", "hours": "hours", "support": "claim",
    "income": "resources", "shared_work": "contrib", "commons_given": "prov",
    "price": "P", "tax": "tax_t", "debt": "debt", "output": "Y", "nature_use": "throughput"}


def old_world(v62, society, s, n, seed):
    """The same society and settings in v0.6.2."""
    old_names = {"Means-tested": "Conditional", "Family": "Family", "Top-up": "Top-up",
                 "Taper": "Taper 50%", "Basic income": "Basic income",
                 "Partial basic income": "Partial BI", "Services and floor": "Services+floor"}
    f = {**v62.features("Conditional"), **v62.REGIMES[old_names[society]], **v62.MARKET,
         "agency": s.character, "time_cost": s.time_cost, "commons": "on" if s.commons else "off",
         "commons_access": "members" if s.commons_members_only else "open",
         "resources": "on", "money": "on", "tax": s.tax, "tax_cap": s.tax_max,
         "fiscal": {"fixed": "countercyclical"}.get(s.tax_rule, s.tax_rule),
         "jg": s.job_guarantee, "jg_commons": s.jg_commons, "materials": s.materials,
         "mat_first": s.materials_first, "interest": s.interest, "index_every": s.index_every,
         "rationing": "proportional" if s.rationing == "equal" else "purchasing power",
         "automation_g": s.automation, "ownership": s.automation_to,
         "horizon": s.automation_months}
    pop = {**v62.POP_DEFAULT, "wage_scale": s.productivity}
    return v62.World(n, v62.Config("x", f), np.random.default_rng(seed), pop,
                     np.random.default_rng(30_000 + seed), np.random.default_rng(40_000 + seed))


def same_as_before(n=600, months=60):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive"))
    try:
        import structural_coupling_v062 as v62
    except ImportError:
        return None
    old_shock = {"job loss": "job", "step out": "explore", "illness": "illness",
                 "eviction": "eviction", "lost entitlement": "entitlement", "slump": "slump",
                 "supply": "supply"}
    cases = [(name, {}, ["job loss", "slump"]) for name in SOCIETIES] + [
        ("Means-tested", dict(job_guarantee=True, jg_commons=0.5, tax_rule="balanced"),
         ["step out", "supply"]),
        ("Means-tested", dict(commons=False, interest=None, index_every=1, productivity=2.0),
         ["eviction"]),
        ("Basic income", dict(tax=0.3, tax_rule="fixed", rationing="money"),
         ["illness", "supply"]),
        ("Basic income", dict(tax=0.4, job_guarantee=True, jg_commons=1.0, materials_first=0.2,
                              character="pessimistic"), ["lost entitlement"]),
        ("Top-up", dict(productivity=2.0, commons_members_only=True, time_cost=1.0), ["slump"]),
    ] + [("Top-up", dict(productivity=2.0, automation=0.5, automation_to=to,
                         automation_months=40), ["job loss"])
         for to in ("owners", "wages", "prices", "dividend", "hours")]
    worst = 0.0
    for i, (society, changes, hits) in enumerate(cases):
        s = Settings(society, **{**AS_BEFORE, **changes})
        new, old = World(s, n, seed=i), old_world(v62, society, s, n, i)
        who = np.random.default_rng(i).random(n) < 0.1
        for month in range(months):
            if month == 24:
                for shock in hits:
                    shocks.hit(new, shock, who)
                    v62.apply_shocks(old, who, "idiosyncratic", (old_shock[shock],))
            new.one_month()
            old.step()
        for a, b in SAME.items():
            difference = np.max(np.abs(np.asarray(getattr(new, a), float) - getattr(old, b)))
            worst = max(worst, float(difference) / max(1.0, float(np.max(np.abs(getattr(old, b))))))
    return worst


def prices_do_not_matter(n=600, months=60):
    worst = 0.0
    for society in ("Means-tested", "Top-up", "Basic income"):
        s = Settings(society, job_guarantee=True, jg_commons=0.5, tax=0.3)
        one, two = World(s, n), World(s, n, price_at_start=2.0)
        for month in range(months):
            if month == 24:
                shocks.hit(one, "slump", None)
                shocks.hit(two, "slump", None)
            one.one_month()
            two.one_month()
        for name in ("shortfall", "health", "capacity", "hours", "commons_given", "output"):
            worst = max(worst, float(np.max(np.abs(getattr(one, name) - getattr(two, name)))))
    return worst


def books_and_goods(n=600, months=120):
    books = goods = materials = 0.0
    for society in SOCIETIES:
        w = World(Settings(society, job_guarantee=True, jg_commons=0.5, tax=0.3), n)
        shocks.hit(w, "late supply", None)
        for _ in range(months):
            w.one_month()
        books, goods = max(books, w.books_error), max(goods, w.goods_error)
        materials = max(materials, abs(w.materials_bought - w.materials_used
                                       - w.materials.sum()) / max(1.0, w.materials_bought))
    return books, goods, materials


def benefit_without_conditions(n=600, months=60):
    """A means-tested society with everything changed step by step into a guarantee."""
    worst = 0.0
    for productivity in (1.0, 2.0):
        common = dict(productivity=productivity, tax=0.07, job_guarantee=productivity == 1)
        protected = {k: SOCIETIES["Top-up"][k] for k in ("evict_after", "care_for_all", "rehouse")}
        one = World(Settings("Top-up", **common), n)
        two = World(Settings("Means-tested", **common, **protected, benefit=0.95,
                             must_search=False, savings_limit=float("inf"), benefit_wait=0,
                             benefit_paperwork=0.15, benefit_in_work=True), n)
        for _ in range(months):
            one.one_month()
            two.one_month()
        for name in SAME:
            worst = max(worst, float(np.max(np.abs(np.asarray(getattr(one, name), float)
                                                   - getattr(two, name)))))
    return worst


def typo_is_caught():
    try:
        Settings("Basic income", taxx=0.3)
    except KeyError:
        return 0.0
    return 1.0


def run_all(quiet=False):
    books, goods, materials = books_and_goods()
    results = [("same as v0.6.2", same_as_before(), 1e-9),
               ("doubling all prices changes nothing real", prices_do_not_matter(), 1e-9),
               ("the books balance", books, 1e-9),
               ("goods used never exceed goods made", goods, 1e-6),
               ("materials used never exceed materials bought", materials, 1e-9),
               ("a benefit without conditions is a guarantee", benefit_without_conditions(), 1e-9),
               ("misspelled settings are caught", typo_is_caught(), 0.5)]
    lines = [f"  {name:<48}" + ("skipped (archive/structural_coupling_v062.py not found)"
             if v is None else f"{v:.1e}  {'PASS' if v < limit else 'FAIL'}")
             for name, v, limit in results]
    if not quiet:
        print("\n".join(lines))
    return lines, all(v is None or v < limit for _, v, limit in results)


if __name__ == "__main__":
    sys.exit(0 if run_all()[1] else 1)
