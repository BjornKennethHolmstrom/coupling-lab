"""Housing, health and capacity: where money problems turn into life problems, and back."""
import numpy as np

from . import people as p


def start(w):
    n = w.n
    w.health, w.capacity = w.best_health.copy(), w.best_capacity.copy()
    w.housing = np.ones(n)                   # 1 = secure home, 0 = none
    w.rent_debt = np.zeros(n, int)           # months of unpaid rent
    w.homeless = np.zeros(n, bool)
    w.has_care = np.ones(n, bool)
    w.caring = np.zeros(n)                   # burden of supporting relatives


def housing(w):
    """Unpaid rent makes the home insecure and may end in eviction."""
    for rule in w.rules["housing"]:
        rule.apply(w)
    w.homeless &= ~(w.homeless & (w.luck.rehouse < w.s.rehouse + 0.12 * w.has_job))
    w.housing = np.where(w.homeless, 0.15, np.clip(1 - 0.2 * w.rent_debt, 0.2, 1))


def must_seek(w):
    """People who have to look for work to get support, though hardly any of it fits them."""
    s = w.s
    asked = s.must_search and (s.benefit > 0 or bool(s.insurance))
    free = w.unwell & s.exempt_unwell
    return asked & w.misfit & ~w.employed & ~w.in_jg & (w.path == p.SEEKING) & ~free


def health(w):
    """Stress wears health down; health care speeds up recovery."""
    s = w.s
    w.has_care = np.zeros(w.n, bool)
    for rule in w.rules["health"]:
        rule.apply(w)
    w.bad_job_strain = np.where(w.employed, w.hours * w.auto_hours
                                * np.clip(0.45 - w.job_fit, 0, None), 0.0)
    unwillingly_jobless = ~w.employed & ~w.in_jg & ((w.path == p.SEEKING) | ~w.secure())
    stress = (s.stress_shortfall * np.minimum(w.shortfall, 1)
              + s.stress_housing * (1 - w.housing) + s.stress_sanction * (w.sanctioned > 0)
              + s.stress_jobless * unwillingly_jobless + s.stress_caring * w.caring
              + s.stress_bad_job * w.bad_job_strain
              + s.stress_misfit * must_seek(w))
    healing = np.where(w.has_care, s.heal_with_care, s.heal_without)
    healing = healing * (1 - s.illness_lock * w.locked)
    harm = s.stress_harm * stress
    if s.health_wears_slower:            # otherwise lasting stress takes health all the way to zero
        harm = harm * w.health
    w.health = np.clip(w.health + healing * (w.best_health - w.health) - harm, 0, 1)


def capacity(w):
    """The energy to cope: lowered by poor health, shortfall, insecure housing and strain;
    restored by rest, free time and meaningful shared work."""
    s = w.s
    level = (w.best_capacity * ((1 - s.health_capacity) + s.health_capacity * w.health)
             * (1 - s.shortfall_capacity * np.minimum(w.shortfall, 1))
             * ((1 - s.housing_capacity) + s.housing_capacity * w.housing)
             - 0.6 * w.caring - 0.6 * w.bad_job_strain)
    resting = ~w.employed & np.isin(w.path, [p.RESTING, p.ON_OWN_PATH]) & w.secure()
    level = level + 0.05 * resting + 0.03 * w.employed * (1 - w.hours * w.auto_hours)
    if s.commons:
        level = level + 0.03 * np.minimum(1.0, w.shared_work / 0.2)
    w.capacity = np.clip(w.capacity + s.capacity_speed * (level - w.capacity), 0, 1)
