"""Unpaid care: for small children, for relatives who are old or ill, and for each other.

Need for care comes and goes over a working life. Public care covers part of it. Somebody has to
do the rest, and by custom one in each couple does more than the other (most often the woman).
Time is counted in full-time jobs: 0.25 is ten hours a week."""
import numpy as np

from . import childhood

LIFE = 46 * 12                          # months from 20 to 66; then someone new takes over
BIRTHS = (120, 156)                     # two children, when the parents are 30 and 33
LEAVE, SCHOOL, GROWN = 12, 72, 144      # a child's age in months when things change
COVERED_TODAY = 0.45                    # share of relatives' need that public care covers


def start(w):
    s, n = w.s, w.n
    r = np.random.default_rng(150_000 + w.seed)
    pairs = (n + 1) // 2

    def for_couples(x):
        return np.repeat(x, 2)[:n]
    w.first = np.arange(n) % 2 == 0          # does more of the care, by custom
    w.partner = np.minimum(np.arange(n) ^ 1, n - 1)
    w.apart = for_couples(r.random(pairs) < 0.2)         # couples who have separated
    w.couple_with_children = for_couples(r.random(pairs) < 0.85)
    w.parents = w.couple_with_children & s.children
    w.life = for_couples(r.integers(0, LIFE, pairs))     # months into working life
    w.random_care = np.random.default_rng(160_000 + w.seed)
    w.kin_need = np.zeros(n)                 # care that this person's relative needs, in all
    w.career = np.ones(n)                    # wage left after years of working less for care
    w.child_load, w.kin_load, w.ill_load = np.zeros(n), np.zeros(n), np.zeros(n)
    w.care_load = np.zeros(n)                # unpaid care, beside the months of parental leave
    w.on_leave = np.zeros(n, bool)
    w.usual_pay = np.zeros(n)
    w.overload = np.zeros(n)                 # paid work and care beyond what a week has room for
    w.cut = np.zeros(n)                      # paid work given up because of care
    w.care_cost = 0.0                        # what public care costs
    w.care_wanted = 0.0                      # what is needed for it this month


def month(w):
    """Who needs care now, how much of it is public, and who does the rest?"""
    s = w.s
    if not s.care_needs:
        return
    w.life += 1
    new = w.life >= LIFE                     # a career ends, another begins
    w.life[new] = 0
    if s.generations:                        # ... that of someone who has grown up here
        childhood.new_lives(w, new)
    else:
        w.wage[new] /= w.career[new]
    w.career[new], w.kin_need[new] = 1.0, 0.0

    at_preschool = _children(w)
    covered = _relatives(w)
    # someone ill or exhausted in the couple needs help from the other
    w.ill_load = s.ill_need * (w.unwell[w.partner] & ~w.apart)
    w.care_load = w.child_load + w.kin_load + w.ill_load
    public = s.preschool_cost * at_preschool + s.elder_care_cost * covered
    w.services_wanted += public
    w.care_wanted = public


def _children(w):
    """One in the couple at a time stays at home for the first year. Then preschool takes the
    days, if there is one; mornings, evenings, illness and errands remain."""
    s = w.s
    ages = [np.where(w.parents, w.life - born, -1) for born in BIRTHS]
    first_part = round(LEAVE * s.leave_share)
    w.on_leave = np.zeros(w.n, bool)
    small, home = np.zeros(w.n), np.zeros(w.n, bool)
    for age in ages:
        baby = (age >= 0) & (age < LEAVE)
        w.on_leave |= baby & (w.first == (age < first_part))
        small += (age >= LEAVE) & (age < SCHOOL)
        home |= (age >= 0) & (age < GROWN)
    share = np.where(w.first, s.first_share, 1 - s.first_share)
    share = np.where(w.apart, np.clip(share + np.where(w.first, 0.2, -0.2), 0, 1), share)
    w.child_load = s.child_home * share * home
    at_preschool = 0.0
    if s.preschool:
        at_preschool = float(small.sum()) / 2                       # both parents counted
    else:                                    # the days fall mostly on the one who does most
        days = np.clip(0.5 + 3 * (share - 0.5), 0, 1)
        w.child_load = w.child_load + 0.9 * np.minimum(1, small) * days
    return at_preschool


def _relatives(w):
    """Parents grow old, someone falls ill. How much help they need varies enormously."""
    s, r = w.s, w.random_care
    lot, end, size = r.random(w.n), r.random(w.n), r.normal(size=w.n)
    ends = (w.kin_need > 0) & (end < 1 / 48)
    rate = s.kin_rate * np.where(w.life < LIFE / 2, 0.6, 1.4)
    starts = (w.kin_need == 0) & (lot < rate)
    # half of the carers give less than five hours a week today, a few more than full time
    need = np.minimum(1.5, 0.125 * np.exp(1.25 * size)) / (1 - COVERED_TODAY)
    w.kin_need = np.where(starts, need, np.where(ends, 0.0, w.kin_need))
    covered = np.minimum(s.elder_care, s.kin_growth)
    load = w.kin_need * (s.kin_growth - covered)
    if s.jg_care > 0 and load.sum() > 0:     # guaranteed jobs in care
        hands = 0.8 * s.jg_hours * s.jg_care * w.in_jg.sum()
        load = load * (1 - min(0.9, hands / load.sum()))
    if s.share_kin:                          # couples share the care for each other's parents
        load = np.where(w.apart, load, (load + load[w.partner]) / 2)
    w.kin_load = load
    return float(w.kin_need.sum()) * covered


def squeezed(w, hours):
    """How far paid work and care together go beyond a full-time week and some of the evenings."""
    return np.maximum(0, hours + w.care_load + w.hearts_work - 1 - w.s.slack)


def after_work(w):
    """Parents on leave keep their job. Working less for the sake of care costs pay later on."""
    s = w.s
    if not s.care_needs:
        return
    w.on_leave &= w.employed
    before = np.where(w.employed, w.hours_without_care, 0.0)
    w.hours = np.where(w.on_leave, 0.0, w.hours)
    w.cut = np.maximum(0, before - w.hours)
    left = 1 - s.career_cost * w.cut
    w.wage *= left
    w.career *= left
    w.overload = np.where(w.on_leave, 0.0, squeezed(
        w, np.where(w.in_jg, s.jg_hours, w.hours * w.auto_hours)))


def kin_time_off(w, hours):
    """Hours of care for a relative that leave no room for paid work, with these hours of it."""
    return np.minimum(w.kin_load, np.maximum(0, 1 - hours))


def strain(w):
    """Too long days, and worry about someone who needs much help."""
    s = w.s
    return s.stress_double * w.overload + s.stress_worry * np.minimum(1, w.kin_load / 0.28)
