"""When does Paper XIII's trap appear? Its own model, one change at a time. (v0.11.1)

    python3 paper_thirteen_again.py       (about a minute)

The model is Björn Kenneth Holmström's, from "Governance as Engineering", Paper XIII
(paper_xiii_legitimacy_trap.py, MIT licence), rewritten shorter. An institution tries to keep two
problems at zero. With little trust it sees them badly and can do little about them, and when
problems grow, trust falls. The switch: do problems heal, stay or grow if nobody does anything?
"""
import numpy as np

RUNS, MONTHS, SETTLING = 60, 320, 20
FALLS, RETURNS, OPENNESS_HELPS, DRIFT = 0.12, 0.03, 0.08, 0.005       # as in the paper
SHAKES, BLUR = 0.01, 0.05                     # variance of chance events, and of what is seen


def best_reaction(growth):
    """How strongly to react to a problem, when acting costs a tenth of what problems do."""
    worth = 1.0
    for _ in range(1000):
        worth = 1 + growth ** 2 * worth - (growth * worth) ** 2 / (0.1 + worth)
    return growth * worth / (0.1 + worth)


def caught(growth, trust, openness, shock, shock_month, seed):
    """Does trust fall below 25 and stay below 50 (of 100)?"""
    r = np.random.default_rng(seed)
    react = best_reaction(growth)
    problem, seen, doubt, before = np.zeros(2), np.zeros(2), 1.0, None
    past = np.zeros(MONTHS)
    for month in range(MONTHS):
        act = -react * seen
        problem = growth * problem + trust * act + r.normal(0, SHAKES ** 0.5, 2)
        if month == shock_month:
            problem[0] += shock
        blur = BLUR / max(trust, 1e-6)
        report = problem + r.normal(0, blur ** 0.5, 2)
        guess, doubt = growth * seen + trust * act, growth ** 2 * doubt + SHAKES
        weight = doubt / (doubt + blur)
        seen, doubt = guess + weight * (report - guess), (1 - weight) * doubt
        size = float((problem ** 2).sum())
        worse = before is not None and size > before
        trust = np.clip(trust - (FALLS if worse else RETURNS) * size
                        + OPENNESS_HELPS * openness + DRIFT, 0, 1)
        past[month], before = trust, size
    return past[SETTLING:].min() < 0.25 and past[-50:].mean() < 0.5


STARTS = {"high trust, open": (0.7, 1.0, 3.0, 50), "very low trust, open": (0.1, 1.0, 2.0, 0),
          "very low, little openness": (0.1, 0.3, 2.0, 0)}
GROWTH = {"heal by 5% a month": 0.95, "stay as they are": 1.0, "grow by 2% a month": 1.02,
          "grow by 5% (the paper)": 1.05}


def report(out=print):
    out(f"Paper XIII again: its own model. Share of {RUNS} runs that end in the trap after a shock")
    out(f"  {'if nobody acts, problems ...':<32}" + "".join(f"{name:<28}" for name in STARTS))
    for name, growth in GROWTH.items():
        out(f"  {name:<32}" + "".join(
            f"{np.mean([caught(growth, *start, i) for i in range(RUNS)]):<28.0%}"
            for start in STARTS.values()))


if __name__ == "__main__":
    report()
