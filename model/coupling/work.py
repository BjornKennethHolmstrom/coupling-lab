"""Jobs: losing them, looking for them, and how many there are."""
import numpy as np

from . import companies
from . import people as p
from . import shocks, sickness, together
from .changeover import by_rules


def start(w):
    w.jobs_normal = w.region_size + w.s.vacancies * w.region_size
    w.jobs_wanted = w.jobs_normal.copy()             # jobs the economy can sustain, per region
    w.vacancies = w.s.vacancies * w.region_size
    w.usual_work = w.region_size.copy()              # people who usually have a job, per region
    w.own_jobs = np.zeros(w.n_regions)               # jobs people created themselves
    w.labour_demand = 1.0                            # grows when demand exceeds output


def leave_jobs(w):
    """Some lose their job (more often if ill, exhausted or homeless); some choose to quit."""
    s = w.s
    risk = (s.leave_base + s.leave_sick * np.clip(0.6 - w.health, 0, None)
            + s.leave_worn * np.clip(0.5 - w.capacity, 0, None) + s.leave_evicted * w.homeless
            + sickness.risk_of_losing_job(w))
    lost = w.employed & (w.luck.leave < risk)
    can_quit = np.isin(w.response, [p.PICKY, p.OWN_PATH, p.RETRAIN, p.REST])
    quits = (w.employed & ~lost & (w.job_fit < 0.3) & p.safe_without_job(w) & can_quit
             & (w.luck.quit < 0.05))
    quits |= w.employed & ~lost & ~w.wants_work & (w.luck.quit < 0.2)
    return lost | quits


@by_rules
def pushed(w):
    """Do requirements make people search harder?"""
    s = w.s
    if s.benefit <= 0 or not s.must_search:
        return np.ones(w.n)
    claiming = ((together.purse(w) < s.savings_limit * w.price)
                & (w.jobless_months >= s.benefit_wait))
    if s.insurance:
        claiming |= w.insured & (w.insurance_length > 0)
    return 1 + s.search_push * claiming


def find_jobs(w):
    """Job-seekers compete for the open jobs in their region."""
    s = w.s
    seeking = ~w.employed & (w.path == p.SEEKING)
    effort = np.where(w.was_secure & (w.response == p.SEARCH_LESS), 0.6, 1.0)
    effort = effort * np.where(w.was_secure & (w.response == p.SEARCH_BETTER), 1.3, 1.0)
    effort = effort * pushed(w)
    effort = effort * (1 - s.illness_lock * w.locked)        # trying a job may cost the support
    effort = effort * (1 - s.public_lock * w.in_jg)
    chance = np.clip(s.job_search * (w.capacity * w.health) * effort * w.job_luck, 0, 1)
    # when many compete for few jobs, everyone's chance falls
    searching = np.bincount(w.region, chance * seeking, minlength=w.n_regions)
    open_jobs = w.vacancies
    hires = np.where(open_jobs > 0, open_jobs * (1 - np.exp(
        -searching / np.maximum(open_jobs, 1e-12))), 0.0)
    crowding = np.divide(hires, searching, out=np.zeros_like(hires), where=searching > 0)
    chance = np.clip(chance * crowding[w.region], 0, 1)

    found = seeking & (w.luck.find < chance)
    offer_fit = np.clip(w.talent_fit + (w.luck.offer - 0.5) * 0.5, 0, 1)
    found &= ~(found & w.was_secure & (w.response == p.PICKY) & (offer_fit < 0.45))
    # never more hires than whole open jobs: ties are settled by lot
    hired = np.bincount(w.region, found, minlength=w.n_regions)
    room = np.floor(open_jobs + 1e-9).astype(int)
    for r in np.nonzero(hired > room)[0]:
        lucky = np.nonzero(found & (w.region == r))[0]
        keep = lucky[np.argsort(w.luck.tie[lucky])[:room[r]]]
        found[np.setdiff1d(lucky, keep)] = False
    return seeking, found, offer_fit


def start_own(w, seeking, found):
    """Secure, rested and enterprising people sometimes create their own work."""
    able = (seeking & ~found & (w.money_gap <= w.line[:, 0] * w.price) & ~w.homeless
            & (w.rent_debt == 0) & (w.capacity > 0.6))
    return able & (w.luck.start_own < np.where(w.response == p.ENTERPRISING, w.s.own_start, 0))


def month(w):
    """One month in the labour market."""
    left = leave_jobs(w)
    seeking, found, offer_fit = find_jobs(w)
    started = start_own(w, seeking, found)
    w.employed = (w.employed & ~left) | found | started
    w.job_fit = np.where(found, offer_fit, w.job_fit)
    w.job_fit = np.where(started, np.clip(w.talent_fit + 0.25, 0, 1), w.job_fit)
    w.path[w.employed] = p.SEEKING
    w.path_months[w.employed] = 0
    w.trained[found | started] = False
    adjust_jobs(w, left, found, started)
    w.jobless_months = np.where(w.employed, 0, w.jobless_months + 1)
    w.hours = np.where(w.employed, w.hours_wanted * (1 - w.shorter_hours[w.region]), 0.0)


def adjust_jobs(w, left, found, started):
    """The number of jobs slowly follows demand: surplus jobs go, missing jobs return."""
    s = w.s

    def per_region(who):
        return np.bincount(w.region, who, minlength=w.n_regions)
    w.vacancies = np.maximum(0, w.vacancies - per_region(found)) + per_region(left)
    w.own_jobs += per_region(started)
    normal = w.jobs_normal
    if s.sticky:                             # employers plan for as many as usually work for them
        w.usual_work += (per_region(w.employed) - w.usual_work) / 120
        normal = np.minimum(normal, w.usual_work * (1 + s.vacancies))
    w.jobs_wanted = np.minimum(normal * w.auto_demand * w.labour_demand,
                               shocks.most_jobs(w)) + w.own_jobs
    work_for = w.jobs_wanted
    w.jobs_wanted = work_for + companies.share_work(w, normal)
    working = per_region(w.employed)
    surplus = np.maximum(0, working - w.jobs_wanted)
    risk = np.divide(s.layoff_speed * surplus, working, out=np.zeros(w.n_regions),
                     where=working > 0)
    w.employed &= ~(w.employed & (w.luck.layoff < risk[w.region]))
    w.vacancies = np.minimum(w.vacancies, np.maximum(0, w.jobs_wanted - working))
    working = per_region(w.employed)
    companies.shorten(w, work_for, working)
    missing = np.maximum(0, w.jobs_wanted - working - w.vacancies)
    w.vacancies += s.job_recovery * missing


def follow_demand(w):
    """Employers hire more when demand exceeds output, and less when it falls short."""
    s = w.s
    gap = np.clip(w.excess_demand if w.nature_gap == 0 else -w.nature_gap, -0.2, 0.2)
    speed = s.jobs_follow if s.sticky else s.hiring_speed
    w.labour_demand = float(np.clip(w.labour_demand * (1 + speed * gap), 0.5, 1.5))
    if s.sticky:                             # in time new companies find use for idle people
        w.labour_demand += s.jobs_return * (1 - w.labour_demand)
