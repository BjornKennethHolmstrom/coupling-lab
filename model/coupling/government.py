"""A government that looks at the situation, reacts, and looks again. (v0.11)

It cannot see the present, only what has been measured, counted and reported. Here it opens
public jobs when unemployment is higher than usual, and closes them when it is lower."""
import numpy as np


def start(w):
    w.jobless_past = []                      # unemployment, month by month, as it really was
    w.jobless_usual = None                   # what the government thinks is normal
    w.public_places = 0.0                    # public jobs there is money for
    w.places_wanted = 0.0
    w.random_government = np.random.default_rng(230_000 + w.seed)


def month(w, jobless):
    """`jobless`: people without a job who look for one. Returns who gets a public job."""
    s = w.s
    if s.public_jobs == "none":
        w.jobless_past.append(float(jobless.mean()))
        return np.zeros(w.n, bool)
    if w.jobless_usual is None:
        w.jobless_usual = float(np.mean(w.jobless_past[-12:] or jobless.mean()))
    if s.public_jobs == "automatic":         # a right: it opens by itself, no one has to notice
        needed = max(0.0, jobless.mean() - w.jobless_usual) * w.n
        w.public_places = max(needed, w.public_places * (1 - 1 / s.right_closes))
    else:
        _look_and_react(w)
        # it takes time to start projects, and to end them
        w.public_places += (w.places_wanted - w.public_places) / max(1, s.gov_build)
    # those who have been without a job the longest come first
    order = np.lexsort((w.luck.tie, -w.jobless_months, ~jobless))
    chosen = np.zeros(w.n, bool)
    chosen[order[:int(round(w.public_places))]] = True
    chosen &= jobless
    w.jobless_past.append(float((jobless & ~chosen).mean()))     # those in public jobs not counted
    return chosen


def _look_and_react(w):
    """Every half year: is unemployment, as far as one can see, higher than usual?"""
    s = w.s
    if len(w.jobless_past) == 0 or len(w.jobless_past) % s.gov_every != 0:
        return
    late = min(len(w.jobless_past) - 1, s.gov_delay)
    seen = w.jobless_past[-1 - late] + w.random_government.normal(0, s.gov_error)
    above = seen - w.jobless_usual
    if 0 < above < s.gov_waits:              # not serious enough to act on
        return
    w.places_wanted = max(0.0, w.places_wanted + s.gov_reacts * above * w.n)
