"""Automation raises productivity step by step. Who gets the gain is a choice."""
import numpy as np

from . import wants


def update(w):
    s = w.s
    months = w.month - 24                    # the first two years are a warm-up
    g = s.automation * min(1.0, max(0.0, months / s.automation_months)) if s.automation else 0.0
    to = s.automation_to
    if s.gains > 0:                          # people make more each year (v0.26)
        w.auto_level, w.auto_wages = wants.gains(w), 1.0     # sets w.auto_hours, and moves pay
        w.auto_prices = w.auto_demand = 1.0
        return
    w.auto_level = g
    w.auto_wages = 1 + g if to == "wages" else 1.0            # higher pay
    w.auto_hours = 1 / (1 + g) if to == "hours" else 1.0      # shorter hours, same pay
    w.auto_prices = 1 / (1 + g) if to == "prices" else 1.0    # cheaper goods
    # gains that go to owners are partly saved, so demand and jobs shrink
    w.auto_demand = (1 + g * (1 - s.owner_saving)) / (1 + g) if to == "owners" else 1.0
    if s.base_moves_pay != 0:
        w.auto_wages = w.auto_wages * bargain(w)


def bargain(w):
    """What does an income guarantee do to low pay? (Rival ideas, v0.19.) Those who can say no are
    paid more, or employers pay less when the state pays a part. Companies bear it, or gain by it.
    Fully for those with half of the usual pay or less, and not at all above the usual pay."""
    usual = float(np.median(w.wage))
    low = np.clip(2 * (1 - w.wage / usual), 0, 1)
    moves = w.s.base_moves_pay * w.s.guarantee * w.need_alike / (w.wage * w.wage_level)
    return 1 + low * np.clip(moves, -0.4, 0.8)
