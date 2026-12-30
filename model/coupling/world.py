"""The simulated society. Read `one_month` first: it is the whole model in one page."""
from types import SimpleNamespace

import numpy as np

from . import abroad, automation, care, changeover, childhood, commons, companies, goods, \
    government, hearts, homes, judging, leaves, money, nature, ownership, people, shocks, \
    sickness, together, trust, wants, wellbeing, work
from .rules import rules_for

FAMILY_SIZE, FAMILIES_PER_REGION = 4, 25


class World:
    """`n` people living under the settings `s`. Every array has one value per person,
    unless its comment says otherwise."""

    def __init__(self, s, n=4000, seed=0, price_at_start=1.0):
        self.s, self.n, self.month, self.seed = s, n, 0, seed
        self.price_at_start = price_at_start
        # three separate streams of chance, so that two worlds with the same seed have the
        # same people and the same luck, even if their rules differ
        self.random_people = np.random.default_rng(seed)
        self.random_events = np.random.default_rng(30_000 + seed)
        self.random_character = np.random.default_rng(40_000 + seed)
        self.random_v08 = np.random.default_rng(50_000 + seed)     # new in v0.8
        self.random_v082 = np.random.default_rng(80_000 + seed)
        accepted = np.random.default_rng(70_000 + seed).random(n) < s.plans_accepted
        self.may_plan = accepted & s.other_ways_count   # may follow a plan instead of searching

        self.family = np.arange(n) // FAMILY_SIZE
        self.region = self.family // FAMILIES_PER_REGION
        self.n_families = int(self.family.max()) + 1
        self.n_regions = int(self.region.max()) + 1
        self.region_size = np.bincount(self.region, minlength=self.n_regions).astype(float)

        money.start(self)
        people.create(self)
        together.place(self)
        self.owner = self.wage >= np.quantile(self.wage, 0.9)     # the best-paid tenth own firms
        goods.start(self)
        commons.start(self)
        homes.start(self)
        wellbeing.start(self)
        judging.start(self)
        care.start(self)
        together.start(self)
        hearts.start(self)
        sickness.start(self)
        nature.start(self)
        government.start(self)
        trust.start(self)
        changeover.start(self)
        work.start(self)
        shocks.start(self)
        childhood.start(self)
        companies.start(self)
        abroad.start(self)
        ownership.start(self)
        wants.start(self)
        self.rules = rules_for(s)
        # everyone starts in work, with a home and good health
        self.employed = np.ones(n, bool)
        self.hours = np.ones(n)
        self.in_jg = np.zeros(n, bool)
        self.jg_essentials = 0.0
        self.path = np.full(n, people.SEEKING)          # what people without a job are doing
        self.path_months = np.zeros(n, int)             # ... and for how many more months
        self.trained = np.zeros(n, bool)
        self.jobless_months = np.zeros(n, int)
        self.sanctioned = np.zeros(n, int)              # months of withdrawn benefit left
        self.barred_months = np.zeros(n, int)
        self.money_gap = np.zeros(n)
        self.months_worked = np.full(n, 12)             # recent months in work, 12 at most
        self.worked_last_month = np.ones(n, bool)
        self.last_pay = np.zeros(n)
        self.insurance_used = np.zeros(n, int)          # months of insurance used ...
        self.insurance_length = np.zeros(n)             # ... out of these
        self.unwell = np.zeros(n, bool)                 # ill or exhausted
        self.grace_left = np.zeros(n, int)
        self.on_sick_pay = np.zeros(n, bool)
        self.locked = np.zeros(n, bool)                 # would lose support by getting well
        self.trial_pay = np.zeros(n)                    # money without conditions, share of need
        self.trial_on_top = False                       # ... on top of other support, or part of it
        self.decide_as = None                           # see people.choose_hours

    def one_month(self):
        self.draw_luck()
        shocks.pass_month(self)
        self.was_secure = self.secure()
        self.month += 1

        automation.update(self)             # productivity, and who gets the gain
        nature.month(self)                  # nature regrows; the less is left, the dearer goods
        if self.s.commons:
            commons.provide(self)           # what people get for free
        childhood.month(self)               # children grow up, and take over from the old
        together.month(self)                # people move in with each other, and separate
        money.update_need(self)             # what the rest costs

        judging.month(self)                 # whose plan counts, who is ill enough?
        care.month(self)                    # who needs care, and who gives it?
        hearts.month(self)                  # help from outside the family, paid in Hearts
        leaves.restore(self)                # paid work to restore nature
        people.finish_paths(self)           # training or a break may come to an end
        people.choose_hours(self)           # how much each person would like to work
        people.choose_paths(self)           # search, rest, retrain or follow one's own path
        work.month(self)                    # jobs are lost, found and created
        care.after_work(self)               # parental leave, and what care does to a career
        sickness.after_work(self)           # those who are ill stay at home, if they can
        self.meet_requirements()            # do job-seekers satisfy the authorities?

        money.pay_people(self)              # wages, taxes, support, profits, interest
        money.balance_budgets(self)         # needs are paid from income, then savings
        goods.share_out(self)               # is there enough? who gets it?
        money.balance_books(self)
        money.update_prices(self)
        work.follow_demand(self)
        money.update_tax(self)

        homes.month(self)                   # rent, eviction, a new home, a better or worse one
        companies.month(self)               # shares are bought and sold
        ownership.month(self)               # homes are bought and sold
        abroad.month(self)                  # the krona, and money that leaves
        wellbeing.health(self)              # stress and recovery
        wellbeing.capacity(self)            # the energy to cope
        if self.s.commons:
            commons.work(self)              # shared resources are maintained and built
        judging.give(self)                  # what people on a path of their own give others
        trust.month(self)                   # do people trust those who run the rules?
        wants.month(self)                   # is what they have enough?
        childhood.after_month(self)         # what was this month like for the children?

    def draw_luck(self):
        """All of this month's chance events, drawn at once and always equally many."""
        a, b, n = self.random_people, self.random_events, self.n
        self.luck = SimpleNamespace(
            leave=a.random(n), find=a.random(n), comply=a.random(n), rehouse=a.random(n),
            start_own=b.random(n), tie=b.random(n), paperwork=b.random(n),
            response=b.random(n), offer=b.random(n), quit=b.random(n), layoff=b.random(n),
            evict=self.random_v08.random(n),
            **dict(zip(("move", "home", "mend"), self.random_v082.random((3, n)))))

    def meet_requirements(self):
        """Proving that one searches takes energy and patience with paperwork."""
        self.sanctioned = np.maximum(0, self.sanctioned - 1)
        self.unwell = (self.health < self.line[:, 2]) | (self.capacity < self.line[:, 3])
        self.grace_left = np.where(self.unwell, self.s.grace_months,
                                   np.maximum(0, self.grace_left - 1))
        self.complied = satisfied(self)

    # ----- how people are doing --------------------------------------------------------------
    def secure(self):
        """Basic needs met, a home, and no unpaid rent."""
        return (self.shortfall <= self.line[:, 0]) & ~self.homeless & (self.rent_debt == 0)

    def in_poor_home(self):
        """Has a home, but a noisy, damp or crowded one."""
        return self.poor_home & ~self.homeless

    def deprived(self):
        """Four columns: short of essentials, insecure housing, poor health, exhausted."""
        return np.stack([self.shortfall > self.line[:, 0], self.housing < self.line[:, 1],
                         self.health < self.line[:, 2], self.capacity < self.line[:, 3]], axis=1)

    def out_of_work_as(self):
        """People without a job: the ill, the seekers, and those on a path of their own.
        The third group counts only if they are well and have their basic needs met."""
        out = ~self.employed & ~self.in_jg
        own = out & ~self.unwell & (self.path != people.SEEKING) & self.secure()
        ill = out & self.unwell
        return ill, out & ~ill & ~own, own

    def living_as_chosen(self):
        """In work: the hours one would choose, in a job that fits. Out of work: by choice."""
        in_work = (np.abs(self.hours - self.hours_if_free) < 1e-9) & (self.job_fit >= 0.4)
        out = (self.path != people.SEEKING) & self.secure()
        return np.where(self.employed, in_work, out)


@changeover.by_rules
def satisfied(w):
    """Does each person do what the authorities ask of those who look for work?"""
    chance = 1 / (1 + np.exp(-12 * (w.capacity - 0.5)))
    chance = chance * (1 - w.form_trouble * 0.6)
    chance = 1 - w.s.search_demands * (1 - chance)
    complied = w.luck.comply < np.where(w.path == people.SEEKING, chance, 0.0)
    if w.s.exempt_unwell:
        complied |= (w.unwell | (w.grace_left > 0)) & (w.not_ill_enough == 0)
    complied |= w.exempt
    if w.s.other_ways_count:
        complied |= w.may_plan & np.isin(w.path, [people.ON_OWN_PATH, people.TRAINING])
    return complied
