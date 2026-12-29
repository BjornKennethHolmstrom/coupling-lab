"""Paying for nature: Leaves, charges on use, and paid restoration. (v0.10.1)

In Global Governance Frameworks, a Leaf is a record of restored nature that has been checked,
and a reward for it. Leaves do not lose value with time, and charges on the use of nature are
meant to pay for them. Here people can be paid for "deeds" (they sign up to take less, and are
paid for what they say they would have taken otherwise) or for "results" (the neighbours in a
place are paid for how much more alive it has become in a year)."""
import numpy as np


def start(w):
    n, shape = w.n, w.users.shape
    r = np.random.default_rng(210_000 + w.seed)
    spread = w.s.appetite_spread             # some users want to take much more than others
    appetite = np.exp(spread * r.normal(size=shape))
    w.appetite = appetite / appetite.mean(axis=1, keepdims=True)
    w.leaves_turn = r.random(shape)          # who is offered an agreement first
    w.random_leaves = r
    w.funded = 1.0                           # share of the users there is money for
    w.leaves_on = False
    w.leaves_owed = np.zeros(w.n_regions)    # reward for last year's results, per month
    w.alive_a_year_ago = w.alive.copy()
    w.leaves_due = np.zeros(n)               # paid next month
    w.shared_back = 0.0
    w.leaves_spared = w.leaves_claimed = 0.0      # nature truly spared, and paid for
    w.signed_up = 0.0


def unit_worth(w):
    """What a unit taken from nature is worth to the one who takes it."""
    return w.s.nature_work * w.price


def budget(w):
    """Money for Leaves this month: a share of all output, or what the charge brings in."""
    if w.s.charge_to == "leaves":
        return w.charge_paid
    return w.s.leaves_budget * w.output * w.price


def rate(w):
    """What it costs to use nature, on top of the work it takes. (1 = doubled)"""
    return w.s.nature_charge + w.permit_price


def paid(w):
    """Rations are not paid for in money, but goods that take little of nature still go further."""
    return w.s.nature_charge + (0.0 if w.s.use_rations else w.permit_price)


# ---- what makes people take less ----------------------------------------------------------------
def use_after_charge(w):
    """When nature costs more to use, goods are made with less of it, but not with less than
    they can be made with. (1 = as before)"""
    return max((1 + rate(w)) ** -w.s.charge_response, min(1.0, w.s.nature_need))


def pull(w):
    """How much a reward counts, on the same scale as the temptation to take more."""
    s = w.s
    if s.leaves == "none":
        return 0.0
    if not w.leaves_on:                      # nobody has signed up yet
        w.leaves_on = True
        if s.nature_rule == "none":
            w.keeps_rules = np.zeros(w.users.shape, bool)
    if s.leaves == "deeds":
        return s.pay_pull * (w.leaves_turn < w.funded)
    # a reward for results comes late, is shared with neighbours and depends on the weather.
    # Those who are not secure themselves find it harder to wait.
    return s.pay_pull * s.results_pull * np.where(w.was_secure[w.users], 1.0, 0.5)


def others_take_it(w, before, each):
    """Part of what some spare is taken by those who have not agreed to anything."""
    spared = (before - each).sum(axis=(1, 2), keepdims=True)
    free = before * ~w.keeps_rules
    share = free / np.maximum(free.sum(axis=(1, 2), keepdims=True), 1e-12)
    return each + w.s.leakage * spared * share


# ---- what it costs, and who gets it --------------------------------------------------------------
def settle(w, before, fair, each):
    """Work out this month's reward. `before`: what each user would have taken."""
    s = w.s
    due = np.zeros(w.users.shape)
    if s.leaves == "deeds":
        signed = w.keeps_rules & (w.leaves_turn < w.funded)
        # nobody knows what they would have taken, so they are paid as if it were a lot
        usual = before.mean(axis=2, keepdims=True) * (1 + s.overclaim)
        claimed = np.maximum(0, usual - np.minimum(before, fair)) * signed
        due = claimed.sum(axis=0) * unit_worth(w)
        w.leaves_spared = float(((before - each) * signed).sum())
        w.leaves_claimed = float(claimed.sum())
        w.signed_up = float(signed.mean())
        # as many are offered an agreement as there is money for
        room = budget(w) / max(due.sum(), 1e-9)
        w.funded = float(np.clip(w.funded * np.clip(room, 0.8, 1.1), 0.02, 1.0))
        due *= min(1.0, room)
    elif s.leaves == "results":
        if (w.month - w.nature_began) % 12 == 0:
            error = w.random_leaves.normal(0, s.measure_error, w.alive.shape)
            better = np.maximum(0, w.alive - w.alive_a_year_ago + error * w.alive)
            w.alive_a_year_ago = w.alive.copy()
            w.leaves_owed = (better * w.nature_size).sum(axis=0) / 12
        due += w.leaves_owed[:, None] / w.users.shape[1] * unit_worth(w)
        due *= min(1.0, budget(w) / max(due.sum(), 1e-9))
        w.signed_up = float(w.keeps_rules.mean())
    w.leaves_due = np.bincount(w.users.ravel(), due.ravel(), minlength=w.n)


def charge(w, taken):
    """The charge is paid by those who make goods, and they raise their prices by as much."""
    w.charge_paid = paid(w) * unit_worth(w) * taken


def at_the_border(w):
    """Goods from abroad pay the charge, too, and those who sell abroad get it back."""
    if w.s.use_limit > 0:                    # permits are needed for what is used here
        w.charge_paid = paid(w) * unit_worth(w) * max(0.0, w.used)
        w.nature_per_good = max(0.0, w.used) / w.goods_used
        return
    w.charge_paid += (paid(w) * unit_worth(w) * w.nature_per_good
                      * (w.imports - w.exports))


def pay(w):
    """Last month's rewards, and the rest of the charge in equal parts to everyone."""
    if not w.s.nature:
        return
    w.nature_income = w.leaves_due.copy()
    w.shared_back = 0.0                      # what everyone gets of the charge
    charged = w.s.nature_charge > 0 or w.s.use_limit > 0
    if charged and w.s.charge_to != "tax":   # "tax": see `lower_tax`
        left = w.charge_paid - (w.leaves_due.sum() if w.s.charge_to == "leaves" else 0.0)
        w.shared_back = max(0.0, left) / w.n
        w.nature_income += w.shared_back
    w.nature_cost = float(w.nature_income.sum())


def restore(w):
    """People are paid to plant, clear and wet the land. It takes staff and materials."""
    if w.s.nature and w.s.restore_budget > 0:
        w.services_wanted += w.s.restore_budget * w.output
