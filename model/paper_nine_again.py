"""Is a way around the real problem a trap? Paper IX's own small model, with its assumptions as
switches. (v0.11.2)

Something works badly (D, from 0 to 1). People who can go another way do so (B, the share of them),
and only what is left to see makes anyone mend the real problem. After paper_ix_bypass_trap.py in
github.com/BjornKennethHolmstrom/gae-governance-simulator, with the same numbers.

    python3 paper_nine_again.py
"""
import numpy as np

STEPS, RUNS = 500, 200
DRIFT, REFORM, FLOOR, GROWS, FADES = 0.0015, 0.022, 0.001, 0.08, 0.004
QUALITY = 0.9


def run(way="permanent", tied=0.65, calms=1.0, boost=2.5, seed=0):
    """`tied`: how much worse the way around works while the real problem remains. `calms`: how
    much of what goes another way is out of sight. `boost`: how much harder reform is pushed once
    the way around is closed. Returns D and how well things work, step by step."""
    r = np.random.default_rng(seed)
    d, b, closing = np.full(RUNS, 0.8), np.zeros(RUNS), np.zeros(RUNS, bool)
    problem, works = np.zeros((STEPS, RUNS)), np.zeros((STEPS, RUNS))
    for t in range(STEPS):
        problem[t] = d
        works[t] = (1 - b) * (1 - d) + b * QUALITY * (1 - tied * d)
        seen = d * (1 - calms * b)
        most = np.maximum(0, 1 - tied * d)
        if way == "sunset":
            closing |= b >= 0.45
        push = np.where(closing, boost * REFORM * d, REFORM * seen + FLOOR * d * (way != "none"))
        grown = np.clip(b + GROWS * d * (1 - b) * np.maximum(0, most - b) - FADES * b
                        + r.normal(0, 0.002, RUNS), 0, most)
        b = np.zeros(RUNS) if way == "none" else np.where(closing, np.maximum(0, b - 0.016), grown)
        d = np.clip(d + DRIFT - push * d + r.normal(0, 0.004, RUNS), 0, 1)
    return problem, works


CASES = {
    "no way around": ("none", {}),
    "a way around, as published": ("permanent", {}),
    "... closed at 45%, as published": ("sunset", {}),
    "... closed, and no harder push": ("sunset", {"boost": 1.0}),
    "... it works well whatever else": ("permanent", {"tied": 0.0}),
    "... in between": ("permanent", {"tied": 0.3}),
    "... half of it still seen": ("permanent", {"calms": 0.5}),
    "... all of it still seen": ("permanent", {"calms": 0.0}),
}


def report(out=print):
    out("PAPER IX'S OWN MODEL OF A WAY AROUND THE REAL PROBLEM (0 to 100, 500 steps)")
    out(f"  {'':<34}{'real problem, end':<20}{'how well things work, end':<28}on average")
    for name, (way, more) in CASES.items():
        problem, works = run(way, **more)
        out(f"  {name:<34}{100 * np.median(problem[-1]):<20.0f}"
            f"{100 * np.median(works[-1]):<28.0f}{100 * works.mean():.0f}")


if __name__ == "__main__":
    report()
