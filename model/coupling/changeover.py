"""From one set of rules to another: everyone a little at a time, or some people at a time.
Also what goes wrong on the way, and volunteers who help meanwhile. (v0.11.2)"""
from functools import wraps

import numpy as np

# what can be raised or lowered bit by bit; everything else is either the old way or the new
AMOUNTS = ["benefit", "guarantee", "insurance_after", "sick_pay", "sick_floor", "absence_pay"]
LATE = ([2, 3, 5], [0.6, 0.2, 0.2])       # months without money when a payment fails


def start(w):
    w.old_s = w.old_rules = None          # the rules of those who have not moved yet
    w.moved = np.ones(w.n, bool)
    w.random_change = np.random.default_rng(250_000 + w.seed)
    w.comes_for_help = np.random.default_rng(251_000 + w.seed).random(w.n) < w.s.relief_reach
    w.relieved = np.zeros(w.n, bool)


def by_rules(function):
    """Makes a function that gives one value per person follow the rules each person lives by."""
    @wraps(function)
    def each(w, *more):
        result = function(w, *more)
        if w.old_s is None:
            return result
        now, w.s = w.s, w.old_s
        before = function(w, *more)
        w.s = now
        return np.where(w.moved, result, before)
    return each


def apply(w, kind):
    """Apply all rules of one kind, to each person the rules that he or she lives by."""
    for rule in w.rules[kind]:
        rule.apply(w, None if w.old_s is None else w.moved)
    for rule in w.old_rules[kind] if w.old_s is not None else []:
        rule.apply(w, ~w.moved)


def between(old, new, part, take=None, switch=0.5):
    """Settings a `part` of the way from old to new (0 to 1). `take` is how much of the old that
    is taken away, if not the same part. Yes-or-no choices change when `part` reaches `switch`."""
    take = part if take is None else take
    changes = {}
    for name, before in old.__dict__.items():
        after = new.__dict__[name]
        if name in AMOUNTS:
            changes[name] = before + (after - before) * (part if after > before else take)
        elif name == "insurance":
            steps = after or before
            old_share, new_share = dict(before), dict(after)
            changes[name] = tuple((until, share) for until, share in (
                (u, old_share.get(u, 0) * (1 - take) + new_share.get(u, 0) * part)
                for u, _ in steps) if share > 1e-9) if before != after else before
        elif before != after:
            changes[name] = after if part >= switch else before
    if new.guarantee > 0 and part > 0:
        changes["withdrawal"] = new.withdrawal
    return old.with_changes(**changes)


def payments_fail(w, who, size=1.0, year=0):
    """New payments sometimes fail at first, and less often as officials learn."""
    s = w.s
    risk = s.change_errors * (1 - s.change_learning) ** year * size ** s.change_scale
    draws = w.random_change.random((2, w.n))
    late = np.array(LATE[0])[np.searchsorted(np.cumsum(LATE[1])[:-1], draws[1])]
    failed = who & (w.support > 0) & (draws[0] < risk)
    w.barred_months[failed] = np.maximum(w.barred_months[failed], late[failed])
    return failed


def in_need(w):
    """What people lack for their needs this month, when income and savings are used up."""
    gap = w.need_cost - w.earnings - w.support - w.from_kin - w.savings
    return np.where(gap > 0.1 * w.price, gap, 0.0)


def volunteers(w):
    """Others give a little of what they have over, and it goes to those who come for help."""
    s = w.s
    w.relieved = np.zeros(w.n, bool)
    if s.relief <= 0:
        return
    gap = in_need(w)
    wanted = s.relief * gap * w.comes_for_help
    can_give = 0.05 * np.maximum(0, w.earnings + w.support - w.to_kin - 1.2 * w.need_cost)
    if can_give.sum() <= 0:
        return
    given = min(wanted.sum(), can_give.sum())
    if given <= 0:
        return
    w.from_kin += wanted * given / wanted.sum()
    w.to_kin += can_give * given / can_give.sum()
    w.relieved = wanted > 0


def pressure(w, need):
    """How loudly does the hardship that is left call for reform? 1 = as at the start. Help from
    volunteers calms it in two ways: fewer are in need, and fewer think that more is needed."""
    insecure = ~w.secure()
    reached = (insecure & w.relieved).sum() / max(1, insecure.sum())
    return insecure.mean() / max(need, 1e-9) * (1 - w.s.relief_calms * reached)
