"""Things that go wrong: for some people, or for the whole economy."""
import numpy as np

from . import together
from .people import EXPLORING

LATE = 85               # a "late supply" shock starts in this month (the start of year 8)


def start(w):
    w.supply_months = w.slump_months = w.late_supply_in = 0
    w.recession_month = 0


def hit(w, shock, who):
    """Apply one shock. `who` marks the people it hits; economy-wide shocks ignore it."""
    if shock == "job loss":
        w.employed[who] = False
        w.hours[who] = 0.0
    elif shock == "step out":                # a year out of paid work, by choice
        filled_by_others = who & w.employed
        w.employed[who] = False
        w.hours[who] = 0.0
        w.path[who], w.path_months[who] = EXPLORING, 13
        w.vacancies += np.bincount(w.region, filled_by_others, minlength=w.n_regions)
    elif shock == "illness":
        w.health[who] = np.clip(w.health[who] - 0.35, 0, 1)
    elif shock == "care need":               # a relative comes to need 25 hours of help a week
        w.kin_need[who] = np.maximum(w.kin_need[who], 25 / 40)
    elif shock == "eviction":
        who = together.of_both(w, who) > 0   # all who live there
        w.homeless[who], w.rent_debt[who], w.housing[who] = True, 0, 0.15
    elif shock == "bill":                    # four months of basic need, owed to the state
        owed = 4 * w.price * who
        paid = np.minimum(owed, w.savings)
        w.savings -= paid
        w.debt -= paid.sum()
        if w.s.live_together and w.s.share_money:                # the other helps to pay
            helps = np.where(w.alone, 0.0, np.minimum((owed - paid)[w.mate], w.savings))
            w.savings -= helps
            w.debt -= helps.sum()
            paid = paid + helps[w.mate] * ~w.alone
        w.rent_debt[who] += np.minimum(2, np.ceil((owed - paid) / w.price)).astype(int)[who]
        if w.s.live_together:
            w.rent_debt = np.maximum(w.rent_debt, w.rent_debt[w.mate])
    elif shock == "lost entitlement":
        w.barred_months[who] = 12
    elif shock == "slump":                   # 12 months of worried saving
        w.slump_months = w.slump_length = 13 if not w.s.sticky else 37
    elif shock == "long recession":          # jobs vanish for a year and return after three
        w.recession_month = 1
        w.jobs_before = np.bincount(w.region, w.employed, minlength=w.n_regions)
    elif shock == "supply":                  # 12 months with less essential production
        w.supply_months = 13
        w.normal_essentials = w.essentials - w.jg_essentials
    elif shock == "late supply":
        w.late_supply_in = LATE
    else:
        raise ValueError(f"unknown shock: {shock}")


def worry(w):
    """How much more people save in a slump: 1 = fully. With sticky prices the worry fades."""
    if w.slump_months <= 0:
        return 0.0
    return w.s.slump_size * w.slump_months / w.slump_length if w.s.sticky else 1.0


def pass_month(w):
    if w.late_supply_in > 0:
        w.late_supply_in -= 1
        if w.late_supply_in == 0:
            hit(w, "supply", None)
    w.supply_months = max(0, w.supply_months - 1)
    w.slump_months = max(0, w.slump_months - 1)
    if w.recession_month > 0:
        w.recession_month += 1


def most_jobs(w):
    """A long recession: over a year, a share of the jobs people had vanish. They stay away for
    two years and come back over the next two. Returns the most jobs there can be, by region."""
    if not 0 < w.recession_month < 61:
        return np.inf
    lost = np.interp(w.recession_month, [1, 13, 37, 61], [0, 1, 1, 0])
    return w.jobs_before * (1 - w.s.recession_depth * lost)
