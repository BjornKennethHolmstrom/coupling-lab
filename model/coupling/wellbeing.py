"""Health and capacity: where money and housing problems turn into life problems, and back."""
import numpy as np

from . import care, nature, together
from . import people as p
from .changeover import apply, by_rules


def start(w):
    n = w.n
    w.health, w.capacity = w.best_health.copy(), w.best_capacity.copy()
    w.has_care = np.ones(n, bool)
    w.caring = np.zeros(n)                   # burden of supporting relatives


@by_rules
def must_seek(w):
    """People who have to look for work to get support, though hardly any of it fits them."""
    s = w.s
    asked = s.must_search and (s.benefit > 0 or bool(s.insurance))
    free = (w.unwell & s.exempt_unwell & (w.not_ill_enough == 0)) | w.exempt
    return asked & w.misfit & ~w.employed & ~w.in_jg & (w.path == p.SEEKING) & ~free


def health(w):
    """Stress wears health down; health care speeds up recovery."""
    s = w.s
    w.has_care = np.zeros(w.n, bool)
    apply(w, "health")
    w.bad_job_strain = np.where(w.employed, w.hours * w.auto_hours
                                * np.clip(0.45 - w.job_fit, 0, None), 0.0)
    unwillingly_jobless = ~w.employed & ~w.in_jg & ((w.path == p.SEEKING) | ~w.secure())
    stress = (s.stress_shortfall * np.minimum(w.shortfall, 1)
              + s.stress_housing * (1 - w.housing) + s.stress_sanction * (w.sanctioned > 0)
              + s.stress_jobless * unwillingly_jobless + s.stress_caring * w.caring
              + s.stress_bad_job * w.bad_job_strain
              + s.stress_misfit * must_seek(w) + s.stress_poor_home * w.in_poor_home()
              + s.stress_judged * (w.judged_months > 0) + care.strain(w)
              + s.stress_debt * w.enforced)
    stress = stress + together.worry(
        w, s.stress_jobless * unwillingly_jobless + s.stress_sanction * (w.sanctioned > 0))
    healing = np.where(w.has_care, s.heal_with_care, s.heal_without)
    if s.nature and s.nature_heals > 0:      # compared with how nature was when this began
        better = s.nature_heals * (nature.near_home(w) - w.alive_usual)
        healing, stress = healing * at_least(1 + better), stress * at_least(1 - better)
    healing = healing * (1 - s.illness_lock * w.locked) * (1 - s.ill_at_work * w.works_ill)
    harm = s.stress_harm * stress
    if s.health_wears_slower:            # otherwise lasting stress takes health all the way to zero
        harm = harm * w.health
    w.health = np.clip(w.health + healing * (w.best_health - w.health) - harm, 0, 1)


def at_least(x, least=0.1):
    return np.maximum(least, x)


def capacity(w):
    """The energy to cope: lowered by poor health, shortfall, insecure housing, bad sleep and
    strain; restored by rest, free time and meaningful shared work."""
    s = w.s
    level = (w.best_capacity * ((1 - s.health_capacity) + s.health_capacity * w.health)
             * (1 - s.shortfall_capacity * np.minimum(w.shortfall, 1))
             * ((1 - s.housing_capacity) + s.housing_capacity * w.housing)
             * (1 - s.tired_poor_home * w.in_poor_home())
             - 0.6 * w.caring - 0.6 * w.bad_job_strain)
    resting = ~w.employed & np.isin(w.path, [p.RESTING, p.ON_OWN_PATH]) & w.secure()
    level = level + 0.05 * resting + 0.03 * w.employed * (1 - w.hours * w.auto_hours)
    if s.commons:
        level = level + 0.03 * np.minimum(1.0, w.shared_work / 0.2)
    w.capacity = np.clip(w.capacity + s.capacity_speed * (level - w.capacity), 0, 1)
