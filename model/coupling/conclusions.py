"""What we have claimed so far, written so that each claim can turn out to be false.

`run_societies` simulates the societies that the claims are about, all with the same numbers.
Each claim then looks at the results and gives a score. The claim holds if the score is above
its limit."""
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .measure import follow, warmed_up, with_and_without, yearly_inflation
from .settings import Settings
from .shocks import LATE

TEN_YEARS, TWENTY_YEARS = 120, 240
AFFLUENT = {"productivity": 2.0}


def run_societies(numbers, n, seed):
    """`numbers` are replacements for the invented numbers in settings.NUMBERS."""
    def society(name, **choices):
        return warmed_up(Settings(name, **{**numbers, **choices}), n, seed)

    r = {}
    # the affluent economy, hit by job loss or by people stepping out for a year
    for label, name, tax in (("means-tested", "Means-tested", 0.0),
                             ("guarantee", "Top-up", 0.07)):
        w = society(name, tax=tax, **AFFLUENT)
        r[label, "job loss"] = with_and_without(w, "job loss", 60, seed=seed)
        r[label, "step out"] = with_and_without(w, "step out", 36, seed=seed)
        r[label, "affluent"] = follow(w, TEN_YEARS)
    r["basic income", "affluent"] = follow(society("Basic income", tax=0.4, **AFFLUENT),
                                           TEN_YEARS)
    for kind in ("pessimistic", "optimistic"):
        r[kind, "affluent"] = follow(society("Top-up", tax=0.07, character=kind, **AFFLUENT),
                                     TEN_YEARS)
    # the lean economy
    r["means-tested", "lean"] = follow(society("Means-tested"), TEN_YEARS)
    for label, share in (("essentials", 0.0), ("commons", 1.0)):
        w = society("Means-tested", job_guarantee=True, jg_commons=share)
        r[label, "supply shock"] = with_and_without(w, "late supply", LATE + 11, seed=seed)
        r[label, "lean"] = follow(w, TEN_YEARS)
    r["basic income", "lean, 30% tax"] = follow(
        society("Basic income", tax_rule="fixed", tax=0.30), TEN_YEARS)
    r["basic income", "lean, tax to 95%"] = follow(society("Basic income", tax=0.30), TEN_YEARS)
    # interest on public debt, with and without a tax that responds
    for label, rule in (("fixed", "fixed"), ("responsive", "functional")):
        r["interest", label] = follow(society("Means-tested", job_guarantee=True, jg_commons=1.0,
                                              tax_rule=rule), TWENTY_YEARS)
    return r


# ----- small helpers for the claims ---------------------------------------------------------
def spread(run):
    """Extra months of insecure housing, poor health or exhaustion per person hit."""
    who, calm, shaken = run
    extra = sum(b["deprived"][who, 1:].astype(int) - a["deprived"][who, 1:]
                for a, b in zip(calm, shaken))
    return float(extra.sum(axis=1).mean())


def way_back(run):
    """Two years after a year out: the change in the share who are secure and settled."""
    who, calm, shaken = run

    def fine(month):
        return (month["secure"] & month["settled"])[who].mean()
    return float(fine(shaken[-1]) - fine(calm[-1]))


def extra_shortage(run):
    """Extra unmet need during the 12 months of the supply shock."""
    _, calm, shaken = run
    return float(np.mean([b["shortfall"].mean() - a["shortfall"].mean()
                          for a, b in zip(calm[-12:], shaken[-12:])]))


def secure(r, *key):
    return float(r[key]["secure"].mean())


def average_inflation(notes):
    p = notes["price"]
    return float((p[-1] / p[0]) ** (12 / (len(p) - 1)) - 1)


def sustained(notes):
    """How far security is above 90%, or inflation below 10% a year, whichever is worse."""
    return float(min(notes["secure"].mean() - 0.90, 0.10 - average_inflation(notes)))


@dataclass
class Claim:
    id: str
    text: str
    score: Callable
    limit: float
    unit: str               # what the score measures


CLAIMS = [
    Claim("C1", "Means-testing lets job loss spread into housing, health and capacity",
          lambda r: spread(r["means-tested", "job loss"]) - spread(r["guarantee", "job loss"]),
          5.0, "extra months of trouble per person, compared with a guarantee"),
    Claim("C2", "With means-testing it is harder to come back after a year out",
          lambda r: way_back(r["guarantee", "step out"]) - way_back(r["means-tested", "step out"]),
          0.10, "difference in the share who are back on their feet"),
    Claim("C3", "A guarantee works in an affluent economy (top-up)",
          lambda r: sustained(r["guarantee", "affluent"]), 0.0,
          "margin to 90% secure and 10% inflation"),
    Claim("C4", "A basic income works in an affluent economy",
          lambda r: sustained(r["basic income", "affluent"]), 0.0,
          "margin to 90% secure and 10% inflation"),
    Claim("C5", "People's character matters little for a guarantee",
          lambda r: 0.05 - abs(secure(r, "optimistic", "affluent")
                               - secure(r, "pessimistic", "affluent")), 0.0,
          "margin to a 5-point difference in security"),
    Claim("C6", "A job guarantee makes means-tested societies more secure",
          lambda r: secure(r, "essentials", "lean") - secure(r, "means-tested", "lean"), 0.05,
          "gain in the share who are secure"),
    Claim("C7", "Job-guarantee workers can build much more commons than volunteers alone",
          lambda r: r["commons", "lean"]["commons"][-1]
          / max(r["essentials", "lean"]["commons"][-1], 1e-9), 1.3, "times as much commons"),
    Claim("C8", "Commons of this size do not cushion a supply shock",
          lambda r: 0.02 - (extra_shortage(r["essentials", "supply shock"])
                            - extra_shortage(r["commons", "supply shock"])), 0.0,
          "margin to a 2-point smaller shortage"),
    Claim("C9", "A lean economy can meet almost everyone's needs with a basic income (30% tax)",
          lambda r: secure(r, "basic income", "lean, 30% tax"), 0.90, "share who are secure"),
    Claim("C10", "... but its prices race",
          lambda r: yearly_inflation(r["basic income", "lean, 30% tax"]), 0.20,
          "inflation in year 10"),
    Claim("C11", "... and taxing until prices calm down destroys the security",
          lambda r: secure(r, "basic income", "lean, 30% tax")
          - secure(r, "basic income", "lean, tax to 95%"), 0.20, "loss of security"),
    Claim("C12", "Interest on public debt feeds itself if taxes do not respond",
          lambda r: average_inflation(r["interest", "fixed"])
          - average_inflation(r["interest", "responsive"]), 0.10,
          "extra inflation a year"),
]


def judge(r):
    return {c.id: float(c.score(r)) for c in CLAIMS}
