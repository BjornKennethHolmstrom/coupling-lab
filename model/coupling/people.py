"""Who the simulated people are, and how they choose what to do with their time."""
import numpy as np

from . import care, ownership, together, wants
from .changeover import by_rules
from .settings import NEED, RENT

# How people without a job, but with secure basics, tend to respond
RESPONSES = ["search less", "search better", "wait for a good job", "retrain",
             "start something", "rest", "follow own path"]
SEARCH_LESS, SEARCH_BETTER, PICKY, RETRAIN, ENTERPRISING, REST, OWN_PATH = range(7)
CHARACTERS = {      # share of people of each kind, in the order above
    "pessimistic": [0.55, 0.05, 0.15, 0.05, 0.02, 0.10, 0.08],
    "plural":      [0.15, 0.20, 0.15, 0.10, 0.10, 0.15, 0.15],
    "optimistic":  [0.05, 0.30, 0.15, 0.15, 0.15, 0.10, 0.10],
}
# What someone out of paid work is doing right now
SEEKING, RESTING, ON_OWN_PATH, TRAINING, EXPLORING = range(5)

HOURS = np.array([0.0, 0.3, 0.6, 1.0])      # the working times people can choose between


def create(w):
    """Give each person their traits. They are drawn once and explain why people differ."""
    s, n = w.s, w.n
    r = w.random_people
    w.wage = (1.0 + r.lognormal(np.log(s.wage_extra), s.wage_spread, n)) * s.productivity
    w.best_health = np.clip(r.beta(12, 2, n), 0.45, 1.0)
    w.best_capacity = np.clip(r.beta(12, 2, n), 0.45, 1.0)
    w.save_rate = r.uniform(s.save_min, s.save_min + s.save_span, n)
    w.savings = r.exponential(1.0, n) * s.start_savings * w.price
    # the lines below which someone counts as deprived differ a little between people:
    # shortfall (above), housing, health, capacity (below)
    w.line = np.stack([s.secure_line + r.normal(0, 0.02, n), 0.50 + r.normal(0, 0.03, n),
                       0.60 + r.normal(0, 0.03, n), 0.50 + r.normal(0, 0.03, n)], axis=1)
    w.random_events.random(n)                 # unused: keeps the random numbers as in v0.6

    r = w.random_character
    w.liked_hours = r.choice([1.0, 0.6, 0.3], p=[0.60, 0.25, 0.15], size=n)
    w.talent_fit = r.beta(4, 3, n)            # how well jobs tend to suit them
    w.form_trouble = r.beta(2, 5, n)          # how hard they find paperwork
    w.response = r.choice(len(RESPONSES), p=CHARACTERS[s.character], size=n)
    w.job_fit = np.clip(w.talent_fit + r.normal(0, 0.15, n), 0, 1)
    w.consume_drive = r.choice([0.2, 1.0, 3.0], p=[0.34, 0.33, 0.33], size=n) \
        * s.love_of_consuming
    w.work_drive = r.choice([0.0, 0.5, 1.5], p=[0.3, 0.4, 0.3], size=n) * s.love_of_work
    r.random((2, n))                          # unused, as above
    w.gives_time = r.choice([0.0, 0.2, 0.5], p=[0.35, 0.40, 0.25], size=n) * s.generosity

    r = w.random_v08
    w.insured = r.random(n) < s.insured_share
    spread = s.job_luck_spread                # education, contacts, age, discrimination, ...
    w.job_luck = np.exp(spread * r.normal(size=n) - spread ** 2 / 2)
    # some have a calling outside paid work; for some, few jobs would ever fit
    draw = np.random.default_rng(110_000 + w.seed).random(n)
    has, share = w.response == OWN_PATH, CHARACTERS[s.character][OWN_PATH]
    if s.calling_share > share:              # ... more or fewer than usual
        w.response[~has & (draw < (s.calling_share - share) / (1 - share))] = OWN_PATH
    elif s.calling_share > 0:
        w.response[has & (draw >= s.calling_share / share)] = SEARCH_BETTER
    w.calling = w.response == OWN_PATH
    w.misfit = w.calling | (w.talent_fit < 0.35)


@by_rules
def income_at(w, hours):
    """What each person would have to live on if they worked these hours."""
    s = w.s
    pay = w.wage * w.auto_wages * w.wage_level * hours
    net = pay * (1 - w.tax)
    if s.top_tax > 0:
        net = net - min(s.top_tax, max(0.0, 0.9 - w.tax)) * np.maximum(
            0, pay - s.top_from * float(w.wage.mean()) * w.wage_level)
    if s.generations:                        # comes whatever one does
        net = net + s.child_benefit * w.kids * w.price_indexed
    net = ownership.kept(w, net)             # some of the pay goes to old debts
    support = np.zeros(w.n)
    if s.guarantee > 0:
        support += np.maximum(0, s.guarantee * w.need_alike - s.withdrawal * net) - w.fund_part
    if s.income_floor > 0:
        support += np.maximum(0, s.income_floor * w.need_indexed - net)
    if s.housing_provided:
        support += RENT * w.price
    if s.housing_allowance:
        support += np.minimum(RENT * w.price, np.maximum(0, w.need_cost - net - support))
    if s.kin_pay > 0:                        # paid time off to care for a relative
        full = np.minimum(w.wage * w.wage_level * (1 - w.tax), s.insurance_cap * w.price)
        support += s.kin_pay * full * care.kin_time_off(w, hours)
    if s.care_bonus > 0:
        support += s.care_bonus * w.price_indexed * (w.care_load + w.given)
    if hours == 0 and s.last_resort > 0:
        support += s.last_resort * w.need_indexed * (together.purse(w) < 0.5 * w.price)
    # a benefit that requires job search is lost by choosing not to work; one that doesn't, isn't
    if s.benefit > 0 and (s.benefit_in_work if hours > 0
                          else not s.must_search or s.other_ways_count):
        has = net + w.fund_part + support if s.guarantee_first else net
        support += (np.maximum(0, s.benefit * w.need_indexed - has - w.mate_over)
                    * (together.purse(w) < s.savings_limit * w.price)
                    * (w.may_plan if hours == 0 and s.must_search else 1))
    trial = w.trial_pay * w.need_indexed
    support = trial + (support if w.trial_on_top else np.maximum(0, support - trial))
    return net + support + w.other_income


def choose_hours(w):
    """How much would each person like to work? If money does not matter for that (a rival idea,
    v0.19), they answer as if the taxes and the support were still those of `w.decide_as`."""
    if not w.decide_as:
        return weigh_hours(w)
    now, (w.s, w.tax) = (w.s, w.tax), w.decide_as
    weigh_hours(w)
    w.s, w.tax = now


def weigh_hours(w):
    """Everyone weighs consumption and meaning against their time, and avoids shortfall.

    Sets w.hours_wanted (best working time if in work), w.wants_work (better than not working)
    and w.hours_if_free (what they would choose if shortfall were no worry)."""
    s = w.s
    income = np.stack([income_at(w, h) for h in HOURS], axis=1)
    enough = (0.95 * w.need_cost + w.asked_of)[:, None]
    surplus = np.maximum(0, income - enough) / w.price
    shortfall = np.maximum(0, enough - income) / w.price
    above = surplus
    if w.enough is not None:                 # goods beyond what is enough are not worth working for
        surplus = np.minimum(above, wants.worth_working_for(w)[:, None])
    meaning = np.minimum(HOURS[None, :], w.liked_hours[:, None])
    time_cost = s.time_cost * (1 + s.calling_pull * w.calling)[:, None]
    free_value = (w.consume_drive[:, None] * surplus + w.work_drive[:, None] * meaning
                  - time_cost * HOURS[None, :] * w.auto_hours)
    if s.other_ways_count:              # a plan of one's own takes a day or two a week, which is
        free_value[:, 0] -= 0.3 * s.time_cost * (w.may_plan & ~w.calling)    # no burden to some
    if s.care_needs:                    # what would they have chosen without anyone to care for?
        w.hours_without_care = HOURS[1 + np.argmax(
            (free_value - s.fear_of_shortfall * shortfall)[:, 1:], axis=1)]
        free_value = free_value - s.squeeze * np.stack(
            [care.squeezed(w, h * w.auto_hours) for h in HOURS], axis=1)
    value = free_value - s.fear_of_shortfall * shortfall
    best = 1 + np.argmax(value[:, 1:], axis=1)
    w.hours_wanted = HOURS[best]
    w.wants_work = value[np.arange(w.n), best] > value[:, 0]
    w.hours_if_free = HOURS[np.argmax(free_value, axis=1)]
    w.beyond_wanted = above[np.arange(w.n), best]            # what those hours give
    if w.enough is not None:
        likes = np.where(w.work_drive > time_cost[:, 0], w.liked_hours, 0.0)
        w.hours_wanted, w.hours_if_free = (
            wants.trim(w, x, HOURS, above, likes) for x in (w.hours_wanted, w.hours_if_free))


def finish_paths(w):
    """Some have finished resting, training or following their own path, and look for work."""
    out = ~w.employed
    w.path_months = np.maximum(0, w.path_months - 1)
    ended = out & (w.path != SEEKING) & (w.path_months == 0)
    trained = ended & (w.path == TRAINING)
    w.talent_fit[trained] = np.minimum(1, w.talent_fit[trained] + 0.15)
    w.wage[trained] *= 1.10
    w.path[ended] = SEEKING


def choose_paths(w):
    """People out of paid work search, rest, retrain or follow their own path."""
    s = w.s
    out = ~w.employed

    def take(who, path, months):
        w.path[who], w.path_months[who] = path, months

    take(out & (w.path == SEEKING) & ~w.wants_work, ON_OWN_PATH, 6)
    # need overrides preference: without security, people have to search
    # (stepping out to explore is a commitment and continues)
    forced = out & ~w.was_secure & np.isin(w.path, [RESTING, ON_OWN_PATH, TRAINING])
    if s.other_ways_count:              # an accepted plan is not dropped for a late payment
        forced &= ~(w.may_plan & np.isin(w.path, [ON_OWN_PATH, TRAINING]))
    w.path[forced] = SEEKING
    free = out & (w.path == SEEKING) & w.was_secure
    rest = free & (w.response == REST) & (w.capacity < w.best_capacity - 0.1)
    own = free & (w.response == OWN_PATH) & (w.luck.response < 0.3)
    train = free & (w.response == RETRAIN) & ~w.trained & (w.jobless_months >= 1)
    take(rest, RESTING, 3)
    take(own, ON_OWN_PATH, 6)
    take(train, TRAINING, 6)
    w.trained |= train


@by_rules
def safe_without_job(w):
    """Would this person manage after quitting? (a guarantee, or three months of savings)"""
    s = w.s
    promised = (s.income_floor + (RENT if s.housing_allowance else 0.0) + s.guarantee
                + (RENT if s.housing_provided else 0.0))
    if s.benefit > 0 and (not s.must_search or s.other_ways_count):
        promised = promised + (s.benefit * (together.purse(w) < s.savings_limit * w.price)
                               * (w.may_plan if s.must_search else 1))
    promised = promised + w.trial_pay
    return (promised >= 0.9 * NEED) | (w.savings >= 3 * w.price)
