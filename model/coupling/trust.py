"""Trust in those who run the rules: what lowers it, what brings it back, what it does. (v0.11.1)

Everyone has a level of trust of their own, from 0 to 1, that they tend to come back to. Being
let down moves them away from it. With little trust people stay away from support that has to
be applied for, are not counted by the authorities, and keep less to limits set by officials.
"""
import numpy as np

from .changeover import by_rules

HIGH = 0.6                                # "high or moderately high": 6 to 10 on a scale to 10
BAD_NEWS = 0.5                            # nature less alive than this is bad news
NEWS = {"open": (0.02, 0.15), "vague": (-0.05, 0.09)}       # trust, and people less willing,
#                                           after one message (Petersen et al. 2021, vaccines)


def start(w):
    s = w.s
    w.stays_away = np.zeros(w.n, bool)
    w.unwilling = 0.0                     # what bad news does to the will to keep to limits
    if not s.trust:
        return
    r = np.random.default_rng(240_000 + w.seed)
    w.random_trust = r
    w.trust_home = np.clip(r.normal(s.trust_level, 0.2, w.n), 0.02, 0.98)
    w.trust = w.trust_home.copy()
    w.used_to = w.employed.mean() if w.month else 1.0     # the share in work people are used to
    w.usual_gap, w.trust_months = 0.0, 0  # between trust and people's own level


def month(w):
    s = w.s
    if not s.trust:
        return
    if w.month <= 60:                     # a new society has no "usual" yet
        w.used_to, w.usual_gap, w.trust_months = w.employed.mean(), 0.0, 0
    around = np.bincount(w.region, w.trust, minlength=w.n_regions) / w.region_size
    loss = (s.trust_let_down * ~w.secure()
            + s.trust_lost_job * (w.jobless_months == 1)
            + s.trust_checked * checked(w)
            + s.trust_hard_times * max(0.0, w.used_to - w.employed.mean())
            + s.trust_refused * ((w.sanctioned == s.sanction_months) & (w.sanctioned > 0)))
    w.used_to += (w.employed.mean() - w.used_to) / 60
    if s.nature:                          # those who live from a place that is worn out
        worn = (w.alive.mean(axis=0) < 0.3)[:, None]
        loss[w.users] += s.trust_let_down * np.broadcast_to(worn, w.users.shape)
    # what does trust go back to: a level of one's own, or only what one lives through?
    towards = w.secure().astype(float) if s.trust_earned else w.trust_home
    w.trust = np.clip(w.trust * (1 - np.minimum(loss, 1))
                      + s.trust_return * (towards - w.trust)
                      + s.trust_spreads * (around[w.region] - w.trust), 0, 1)
    # a long time that is worse, or better, than people are used to leaves its mark
    w.trust_months += 1
    gap = float((w.trust - w.trust_home).mean())
    if w.trust_months <= 60:
        w.usual_gap += (gap - w.usual_gap) / w.trust_months
    else:
        w.trust_home = np.clip(
            w.trust_home + s.trust_scar * (w.trust - w.trust_home - w.usual_gap), 0, 1)
    # now and then people think again about whether to ask for help
    thinks_again = w.random_trust.random(w.n) < 1 / 6
    away = w.random_trust.random(w.n) < s.stays_away * np.maximum(0, 1 - 2 * w.trust)
    w.stays_away = np.where(thinks_again, away, w.stays_away)
    if s.nature and s.news != "none" and (w.month - w.nature_began) % 12 == 0:
        tell(w)


@by_rules
def checked(w):
    """People without a job who have to show that they do as they are told."""
    return (w.s.must_search and w.s.benefit > 0) * (
        ~w.employed & ~w.in_jg & (w.support > 0) & ~w.exempt & ~w.on_sick_pay)


def tell(w):
    """Once a year: how is nature doing? Is the truth told, wrapped in fog, or hidden?"""
    s = w.s
    w.unwilling = 0.0
    if w.alive.mean() >= BAD_NEWS:
        return
    if s.news == "hidden":                # nobody hears of it, unless it comes out
        if w.random_trust.random() < s.found_out:
            w.trust *= 1 - s.trust_betrayed
        return
    change, unwilling = NEWS[s.news]
    w.trust = np.clip(w.trust + change, 0, 1)
    w.unwilling = 1.1 * unwilling         # temptation is spread over 1.1, see nature.py


def willing(w):
    """How much more, or less, those who use nature keep to limits set by officials."""
    if not w.s.trust or w.s.nature_rule not in ("officials", "both"):
        return 0.0
    return w.s.trust_rules * 2 * (w.trust[w.users] - w.s.trust_level) - w.unwilling
