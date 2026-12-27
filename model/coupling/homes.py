"""Homes: losing one, getting one again, and living in one that is noisy, damp or crowded."""
import numpy as np

from .together import of_both


def start(w):
    n = w.n
    w.housing = np.ones(n)                   # 1 = secure home, 0 = none
    w.rent_debt = np.zeros(n, int)           # months of unpaid rent
    w.homeless = np.zeros(n, bool)
    w.home_first = np.full(n, w.s.home_first)        # gets a home at once if homeless
    w.homes_mended = 0.0                     # share of the poor homes made good so far
    w.mended = 0                             # ... and how many, while someone lived there
    w.poor_home = w.random_v082.random(n) < w.s.poor_home_other
    w.poor_home_months = np.zeros(n, int)    # how long they have lived in a poor home


def month(w):
    """Unpaid rent makes the home insecure and may end in eviction. The homeless wait for a
    home, and people sometimes move: to a better home, or to a worse one."""
    was_homeless = w.homeless.copy()
    for rule in w.rules["housing"]:
        rule.apply(w)
    w.homeless &= ~(w.homeless & (w.luck.rehouse < chance_of_home(w)))
    w.housing = np.where(w.homeless, 0.15, np.clip(1 - 0.2 * w.rent_debt, 0.2, 1))
    move(w, got_home=was_homeless & ~w.homeless)


def chance_of_home(w):
    """The staircase: those who are ill or exhausted have to get better before they get a home.
    Housing First: a home at once, and help with the rest afterwards."""
    s = w.s
    chance = (s.rehouse + 0.12 * of_both(w, w.has_job * 1.0)) \
        * (1 - s.staircase * of_both(w, w.unwell * 1.0))
    return np.where(w.home_first, np.maximum(chance, s.home_first_speed), chance)


def move(w, got_home):
    """Those with low incomes more often end up in noisy, damp or crowded homes."""
    s = w.s
    chance = of_both(w, np.where(low_income(w), s.poor_home_low, s.poor_home_other))
    if s.homes_for_all:                      # what you earn no longer decides where you live
        chance = np.full(w.n, chance.mean())
    w.homes_mended += s.mend_homes * (1 - w.homes_mended)
    chance = chance * (1 - w.homes_mended)
    moves = got_home | (w.luck.move < s.move_rate)
    w.poor_home = np.where(moves, w.luck.home < chance, w.poor_home)
    mended = w.poor_home & (w.luck.mend < s.mend_homes)
    w.poor_home &= ~mended
    w.mended += int(mended.sum())
    w.poor_home_months = np.where(w.in_poor_home(), w.poor_home_months + 1, 0)


def low_income(w):
    """Less than 60% of the median income, as in European statistics."""
    return w.income < 0.6 * np.median(w.income)
