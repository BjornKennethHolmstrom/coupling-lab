"""Falling ill while one has a job: staying at home, with or without pay (v0.9.3).

Those who are ill or exhausted cannot do all of their work. With sick pay they stay at home and
keep most of their pay. Without it they choose: stay at home and lose it, or, if they cannot
afford that, go to work ill, which makes them slower to recover."""
import numpy as np

from . import together
from .changeover import by_rules

AFFORD = 1.0                            # months of need saved that make it possible to stay home
ENOUGH = 0.78                           # ... and the share of the pay that does, without savings


def start(w):
    w.absent = np.zeros(w.n)                 # hours of work missed through illness
    w.works_ill = np.zeros(w.n, bool)        # goes to work although ill
    w.sick_leave_pay = np.zeros(w.n)         # pay that is lost, before any sick pay


def after_work(w):
    s = w.s
    if not s.sick_leave:
        return
    ill = w.employed & w.unwell & ~w.on_leave
    can_stay = can_stay_home(w)
    w.works_ill = ill & ~can_stay
    w.absent = np.where(ill & can_stay, s.absent_share * w.hours, 0.0)
    w.sick_leave_pay = w.wage * w.auto_wages * w.wage_level * w.absent
    w.hours = w.hours - w.absent


@by_rules
def can_stay_home(w):
    needed = AFFORD * w.price * max(0.0, 1 - w.s.absence_pay / ENOUGH)
    return together.of_both(w, w.savings) >= needed


@by_rules
def risk_of_losing_job(w):
    """Being away is a reason to lose the job, unless the law protects it."""
    s = w.s
    if not s.sick_leave or s.job_kept_when_ill:
        return 0.0
    return s.leave_absent * (w.absent > 0)
