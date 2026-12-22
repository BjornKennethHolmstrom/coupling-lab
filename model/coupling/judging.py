"""Being judged: who decides whether a plan of one's own counts, or whether one is ill enough."""
import numpy as np

from . import people as p


def start(w):
    s, n = w.s, w.n
    r = np.random.default_rng(90_000 + w.seed)
    w.hours_if_free = np.ones(n)
    w.easy_to_show = r.random(n)             # a course is easy to show, silence or care is not
    w.well_known = r.random(n) < 0.8         # has people nearby who know what they do
    w.giving = r.random(n)                   # how much of a calling is of use to others
    w.random_judging = np.random.default_rng(100_000 + w.seed)
    w.judged_months = np.zeros(n, int)       # still weighed down by being judged
    w.wait_months = np.zeros(n, int)         # before they may try again after a refusal
    w.next_review = np.zeros(n, int)
    w.sick_months = np.zeros(n, int)
    w.not_ill_enough = np.zeros(n, int)      # months left without sick pay after a refusal
    w.exempt = np.zeros(n, bool)             # released from all requirements (used in a trial)
    w.decisions = w.refusals = 0
    w.given = np.zeros(n)                    # time given to others on a path of one's own
    w.services_wanted = w.services_cost = 0.0
    if s.other_ways_count and s.who_decides != "nobody":
        w.may_plan = np.zeros(n, bool)       # everyone has to ask first


def month(w):
    w.judged_months = np.maximum(0, w.judged_months - 1)
    w.decisions = 0
    if w.s.other_ways_count and w.s.who_decides != "nobody":
        judge_plans(w)
    if w.s.sick_reviews:
        judge_illness(w)
    # deciding takes staff and time, and so does running guaranteed jobs
    w.services_wanted = w.s.judge_cost * w.decisions


def judge_plans(w):
    """Those who want to follow a plan of their own apply, and have it reviewed now and then."""
    s = w.s
    w.wait_months = np.maximum(0, w.wait_months - 1)
    w.next_review = np.maximum(0, w.next_review - 1)
    # one may ask before leaving a job, but only those who would leave it do
    out = ~w.employed & ~w.in_jg
    wants = ((w.hours_if_free == 0) | (out & w.calling)) & ~w.on_sick_pay
    asked = wants & np.where(w.may_plan, w.next_review == 0, w.wait_months == 0)
    luck = s.judge_noise * w.random_judging.normal(size=w.n)
    # an official sees what can be shown; people nearby also know what is meant in earnest
    seen = w.easy_to_show
    if s.who_decides == "peers":
        seen = np.where(w.well_known, 0.5 + 0.4 * np.where(w.calling, 1, -1), seen - 0.2)
    yes = asked & (seen + luck > s.strictness)
    decide(w, asked, asked & ~yes)
    w.may_plan = (w.may_plan & ~asked & (w.next_review > 0)) | yes
    w.next_review[yes] = s.review_every
    w.wait_months[asked & ~yes] = 12


def judge_illness(w):
    """People on sick pay are reviewed, and some are told that they are not ill enough."""
    s = w.s
    w.not_ill_enough = np.maximum(0, w.not_ill_enough - 1)
    w.sick_months = np.where(w.on_sick_pay, w.sick_months + 1, 0)
    asked = w.on_sick_pay & (w.sick_months % s.sick_reviews == 0)
    no = asked & (w.random_judging.random(w.n) < s.sick_refused)
    decide(w, asked, no)
    w.not_ill_enough[no] = 6


def decide(w, asked, refused):
    """Waiting for a decision weighs on people for two months, a refusal for four."""
    w.decisions += int(asked.sum())
    w.refusals += int(refused.sum())
    w.judged_months[asked] = 2
    w.judged_months[refused] = 4


def give(w):
    """People with a calling use some of their free time for something that others benefit from:
    care, culture, things made or shared. Less if they are insecure or made to look for work."""
    s = w.s
    free = np.where(w.employed, 1 - w.hours * w.auto_hours, np.where(w.in_jg, 1 - s.jg_hours, 1))
    forced = ~w.secure() | (~w.employed & (w.path == p.SEEKING))
    w.given = (2 * s.gives_on_path * w.giving * w.calling * free
               * np.where(forced, 0.3, 1.0) * w.capacity)
