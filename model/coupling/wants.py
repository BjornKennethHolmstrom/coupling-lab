"""What is enough? People who get richer year by year, and wants that follow. (v0.26)

As long as people make more each hour, someone has to choose: more goods, or more time? Here each
person has an idea of how many goods beyond basic needs are enough. Up to there more goods are
worth working for. Beyond it they are not, and people work fewer hours instead.

But what is enough can move. People get used to what they have. They see those around them who have
more. They are shown things that they did not know they wanted. Some want more when they feel
unsafe, and some when they have little time and little living nature. Part of what is enough stays
where it was when they grew up, and each generation grows up with what is usual by then. For some
people it does not move at all."""
import numpy as np

from . import nature, voting
from .settings import NEED

KEEPS = 0.5             # part of the money beyond what is enough that is saved
UNSAFE_YEARS = 2        # how long people remember a time when they were not secure
A_LITTLE_MORE = 0.1     # at first people think that a little more than they have is enough


def start(w):
    n = w.n
    w.richer, w.began, w.richer_from = 1.0, None, None
    w.has, w.has_long = np.zeros(n), np.zeros(n)    # goods beyond needs: lately, and over years
    w.beyond = np.zeros(n)                   # money for them, over some years
    w.extra_goods = np.zeros(n)
    w.enough = w.enough_young = None
    w.unsafe = np.zeros(n)
    w.still = np.random.default_rng(400_000 + w.seed).random(n)  # who is content? the lowest are


def gains(w):
    """People make more each hour than the year before. Pay follows, and part of the gain may be
    taken as a shorter working week for everyone. Returns how much more they make: 0.5 = 50%."""
    s = w.s
    if w.richer_from is None:
        w.richer_from = w.month
    more = (1 + s.gains) ** ((w.month - w.richer_from) / 12) - 1
    w.auto_hours = (1 + more) ** -s.gains_as_time
    now = (1 + more) * w.auto_hours
    w.wage_level *= now / w.richer
    w.richer = now
    return more


def around(w, has):
    """What people see: what they have, and what those in the region who have more have."""
    seen = np.empty(w.n)
    for r in range(w.n_regions):
        near = np.nonzero(w.region == r)[0]
        mine = has[near]
        seen[near] = mine + np.maximum(0, mine[None, :] - mine[:, None]).mean(axis=1)
    return seen


def begin(w):
    """At first enough is a little more than what people have, or would have if they had been able
    to work as much as they want to."""
    w.began = w.month
    would = voting.at_home(w, w.beyond_wanted) / np.maximum(voting.at_home(w, w.beyond), 0.05)
    w.enough = (1 + A_LITTLE_MORE) * voting.at_home(w, w.has_long) * np.clip(would, 1.0, 3.0)
    w.enough_young = w.enough.copy()         # ... and what they grew up with
    w.enough_at_first = float(w.enough.mean())
    # people want so much more than they have; as long as nobody gets richer this stays the same
    w.wants_more = w.enough_at_first / max(float(voting.at_home(w, w.has).mean()), 0.05)
    w.sees_more = w.enough_at_first / max(float(around(w, voting.at_home(w, w.has)).mean()), 0.05)
    w.joy_at_first = float(nature.joy(w).mean()) if w.s.nature else 0.0


def month(w):
    """What people have had lately, and what they now think is enough."""
    s = w.s
    w.has += (w.extra_goods - w.has) / 12
    w.has_long += (w.extra_goods - w.has_long) / 60
    w.beyond += (np.maximum(0, w.income - w.need_cost) / w.price - w.beyond) / 60
    w.unsafe += (~w.secure() - w.unsafe) / (12 * UNSAFE_YEARS)
    if s.wants == "none":
        return
    has = voting.at_home(w, w.has)
    if w.enough is None:
        begin(w)
    if s.wants == "still":
        return
    goal = (s.wants_used * w.wants_more * has + s.wants_seen * w.sees_more * around(w, has)
            + (1 - s.wants_used - s.wants_seen) * w.enough_young)
    goal = goal * (1 + s.wants_shown + s.wants_unsafe * w.unsafe)
    if s.wants_filled > 0:                   # time in a living nature, with energy to enjoy it
        goal = goal * (1 - s.wants_filled * (nature.joy(w) / w.joy_at_first - 1))
    speed = np.where(goal > w.enough, 1.0, s.wants_let_go) / (12 * s.wants_years)
    moves = speed * (goal - w.enough) * (w.still >= s.wants_still)
    w.enough = np.maximum(0.05, w.enough + moves)


def new_lives(w, who):
    """Those who turn 20 think that what others with such pay as theirs have is enough. If what is
    enough does not move, it is what such people had from the start."""
    if w.enough is None:
        return
    now = w.wants_more * float(w.has.mean())
    moves = (w.still[who] >= w.s.wants_still) & (w.s.wants != "still")
    pay = np.maximum(0.15, w.wage - 0.8 * NEED)
    w.enough_young[who] = np.where(moves, now, w.enough_at_first) * pay[who] / pay.mean()
    w.enough[who] = w.enough_young[who]


def worth_working_for(w):
    """How much money beyond needs, in goods, is enough for each person? Those who share a home, or
    live partly on savings, get other amounts of goods than their own pay gives."""
    each = np.maximum(w.beyond, 0.05) / np.maximum(voting.at_home(w, w.has_long), 0.05)
    return w.enough * np.clip(each, 0.3, 3.0)


def trim(w, hours, choices, surplus, likes):
    """No longer hours than it takes to get enough, if people do not like the work itself."""
    goal = worth_working_for(w)
    if len(np.unique(choices)) < 2:
        return hours
    new = hours.copy()
    for k in range(len(choices) - 1):        # where between two choices do they have enough?
        low, high = surplus[:, k], surplus[:, k + 1]
        here = (low < goal) & (goal <= high) & (hours >= choices[k + 1])
        part = (goal - low) / np.maximum(high - low, 1e-9)
        new = np.where(here, np.minimum(new, choices[k] + part * (choices[k + 1] - choices[k])),
                       new)
    return np.maximum(new, np.minimum(hours, likes))


def spend(w, money):
    """Part of the money for goods beyond what is enough is saved instead."""
    goods = money / (w.auto_prices * w.price)
    over = np.maximum(0, goods - np.maximum(w.enough, 0.05))
    kept = KEEPS * over * w.auto_prices * w.price
    w.savings += kept
    return money - kept


def feel_enough(w):
    """Do people have about what they think is enough? (a tenth less still counts)"""
    return voting.at_home(w, w.has) >= 0.9 * w.enough if w.enough is not None \
        else np.ones(w.n, bool)
