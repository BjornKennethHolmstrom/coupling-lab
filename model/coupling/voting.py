"""Elections: does a change go on, does it stop where it is, or is it undone? (v0.18)

Every fourth year people answer two questions. Shall we keep what we have? If so, shall we take
more steps? People differ in what they think of the idea itself. Beyond that they look at what the
change gives them and takes from them, as far as they can see it; at how the last year has been;
and at whether others have become more secure. They get used to what comes every month. And those
who lose much can campaign against it.

That is one idea of how people vote. Below it are four rival ones, to see which of our conclusions
stand whichever is true (v0.19)."""
import math
from statistics import NormalDist

import numpy as np

from . import leaves, nature, ownership

PURSE = 4.5         # a promise worth 8% of the income moved 14 of 100 votes (Elinder et al. 2015)
MOST = 0.8          # but few votes are only for sale: at most about 29 of 100
HABIT = 0.0276      # a year. Alaska's dividend: 29 of 100 would rather pay tax than lose it in
#                     1984, and 64 of 100 in 2017
LAST_YEAR = 2.5     # 1% more to buy than the year before: 1 more vote of 100
OTHERS = 2.5        # 1 of 100 more people with secure basics: 1 more vote of 100
CHANCE = 0.075      # all that nobody can foresee: about 3 votes of 100 up or down
GETS_USED = 2.5     # years. Most of the change in what people think of a new rule comes early
VOTE = 2.5          # near the middle, 0.025 on the scale of what people think is 1 vote of 100

ENOUGH = 0.5        # (rivals) how differently people think about how much there should be
LEARNS = 0.25       # what one goes through in a year moves what one thinks of the idea ...
TALKS = 0.20        # ... and so do one's family and friends ...
FORGETS = 0.10      # ... but everyone is also drawn back to what they thought from the start
CAMPS = 0.40        # part of the voters who always follow the side for the change, or against it
RULING = 0.0225     # votes that it costs to govern for one term (Nannestad and Paldam 1999)

REASONS = ["last year", "others", "campaign", "chance", "habit", "own purse"]


class Voters:
    """Remembers what people have noticed, and counts their votes."""
    comes_back = False                       # once undone, it stays undone

    def __init__(self, w, begins=0.50, money=0.05, habit=True, losses=1.0, dividend=True,
                 prices=True, seed=0):
        self.idea = NormalDist().inv_cdf(begins)     # how many like the idea, money aside
        self.money = money                   # votes that a full campaign against it can move
        self.habit, self.losses, self.dividend, self.prices = habit, losses, dividend, prices
        self.chance = np.random.default_rng(260_000 + seed)
        self.tax, self.profit_tax = w.tax, w.s.profit_tax
        self.secure_before, self.used, self.last = w.secure().mean(), 0.0, None
        self.new_year(w)

    def new_year(self, w):
        self.net, self.income, self.gets = np.zeros(w.n), np.zeros(w.n), np.zeros(w.n)
        self.goods, self.safe = np.zeros(w.n), 0.0

    def month(self, w):
        """What did the change give and take this month, as far as one can see?"""
        s = w.s
        pay = (w.wage * w.auto_wages * w.wage_level * w.hours
               + w.in_jg * s.jg_wage * w.price_indexed * s.jg_hours)
        high = np.maximum(0, pay - s.top_from * w.wage.mean() * w.wage_level)
        gets = w.basic + np.zeros(w.n)       # with a fund that pays, this is all that people see
        if self.dividend and not s.fund_pays:
            gets += w.for_all
        gets = gets + w.land_share_out       # if a tax on land is shared out alike
        # a tax on land is felt at once, as cheaper homes; not only when it is paid
        felt = s.land_tax
        if self.prices:
            felt = max(felt, ownership.land_tax(w, max(0.01, s.home_yield + 0.5 * w.rate_gap_long)))
        land = felt * s.place_rent * w.rent_level * w.price * (
            w.owns_home * w.plot + w.lets * w.plot_let)
        if s.land_tax > 0 and (s.land_spares or s.land_cap > 0 or s.land_free > 0):
            land = self.kinder(w)
        few = max(1 - w.all_own - w.workers_own, 0.05)
        profits = w.profits * ((1 - self.profit_tax) / (1 - s.profit_tax) / few - 1)
        if s.nature:
            spared = self.nature(w)
            if self.only_nature:             # what else is there came long before
                gets, high, land, profits = np.zeros(w.n), 0.0, 0.0, 0.0
            gets = gets + self.back * w.shared_back
        self.net += gets - (w.tax - self.tax) * pay - s.top_tax * high - land - profits
        if s.nature:
            self.net += spared
        self.gets += gets
        self.income += np.maximum(w.earnings + w.support + w.other_income, w.price)
        self.goods += w.goods_each
        self.safe += w.secure().mean() / 12

    back = 0.5                               # how much people notice of a charge that they get back
    users = 1.0                              # how much users of nature mind what they may not take
    sees, looks_back = 0.0, None             # do people notice how nature is? (see `looks`)
    only_nature = False                      # is protection of nature all that they vote on?
    rule_habit = 0.0                         # votes that come when people get used to a rule ...
    rule_used = 0.0                          # ... and how far they have come (0 to 1)
    loves = 0.0                              # 10% less joy in nature: 4 x `loves` fewer votes

    minds_less = 0.5                         # goods that nobody may buy, though the money is kept
    minds_price = 0.5                        # what a cheaper home means to those who are spared
    minds_bill = 1.0                         # ... and the tax to those who bought knowing of it

    def kinder(self, w):
        """What owners feel if the tax spares them until they sell, or is capped. They do not pay
        it, or not all of it, but their home is worth less the day that they sell. And if the first
        part of each place is free, both are less for homes in cheap places. (v0.24)"""
        s = w.s
        free, part = ownership.spared(w)
        place = s.place_rent * w.rent_level * w.price
        home, cheaper = place * ownership.taxable(w), 0.0
        if self.prices:
            cheaper = ownership.land_tax(w, max(0.01, s.home_yield + 0.5 * w.rate_gap_long))
        full = max(s.land_tax, cheaper)      # what other owners feel
        less = np.maximum(w.land_bill, self.minds_price * cheaper * home)
        home = np.where(free | (w.land_capped & (s.land_cap > 0)), less,
                        self.minds_bill * full * home)
        lets = part * self.minds_price * cheaper + (1 - part) * full
        return w.owns_home * home + w.lets * w.plot_let * place * lets

    def nature(self, w):
        """The charge makes everything dearer. Users of nature mind what they are not allowed to
        take, and know what they are paid to spare. (v0.22)"""
        s = w.s
        charge = w.goods_each * w.price * leaves.paid(w) * s.nature_work * w.nature_per_good
        return w.leaves_due - charge - self.users * w.forgone - self.minds_less * w.cut

    def looks(self, w):
        """Once a year. The more worn nature is compared with some years ago (or with how it was
        from the start), the more people want to protect it."""
        self.alive = getattr(self, "alive", []) + [float(w.alive.mean())]
        self.liked = getattr(self, "liked", self.idea)
        then = 0 if self.looks_back is None else max(0, len(self.alive) - 1 - self.looks_back)
        self.idea = self.liked + VOTE * self.sees * (self.alive[then] - self.alive[-1])

    def lives_with_it(self, w, level):
        """Once a year. People get used to a rule in a few years, whatever it gives them. And those
        who are often in a living nature want to protect it more than others do. (v0.23)"""
        self.rule_used += ((level > 0) - self.rule_used) / GETS_USED
        if self.loves > 0:
            joy = nature.joy(w)
            self.joy_before = getattr(self, "joy_before", joy.mean())
            self.idea = self.idea + self.loves * (joy / self.joy_before - 1)

    def year_ends(self, w):
        """Call it after twelve months. Keeps the year, and starts a new one."""
        self.share = at_home(w, self.net) / at_home(w, self.income)
        self.growth = 0.0 if self.last is None else self.goods.mean() / self.last.mean() - 1
        self.last, self.secure = self.goods, self.safe
        gets = float((self.gets > 0.01 * self.income).mean())
        self.used = self.used + HABIT * gets if gets > 0 else 0.0
        self.new_year(w)

    def purse(self, x):
        x = np.where(x < 0, self.losses * x, x)
        return MOST * np.tanh(PURSE * x / MOST)

    def election(self, w, step, knows=None):
        """`step`: the next four years, compared with what has been done so far. `knows`: the
        voters of the twin where nothing changed, if people here can see how they fare. Returns
        the part who want to keep what there is, the part who want more, and each person's yes."""
        x, parts = self.reasons(w, knows)
        common, purse = self.idea + sum(parts[:-1]), self.purse(x)
        self.why = [*parts, float(purse.mean())]     # to look at afterwards: see REASONS
        keep = yes(common + purse + parts[-1])
        more = yes(common + self.purse(x * min(step, 1.0)))
        return float(keep.mean()), float(more.mean()), keep

    def reasons(self, w, knows=None):
        """What the change gives each person (part of the income), and what all have in common."""
        x, growth, before = self.share, self.growth, self.secure_before
        if knows:
            x = at_home(w, self.last) / at_home(w, knows.last) - 1
            growth, before = growth - knows.growth, knows.secure
        rich = np.argsort(np.argsort(at_home(w, ownership.net_wealth(w)))) >= 0.9 * w.n
        hurt = float(np.clip(-self.share[rich].mean() / 0.10, 0, 1))
        used = max(min(self.used, 1.0), VOTE * self.rule_habit * self.rule_used)
        return x, [LAST_YEAR * growth, OTHERS * (self.secure - before),
                   -VOTE * self.money * hurt, CHANCE * self.chance.normal(),
                   used if self.habit else 0.0]


class NotTheirOwn(Voters):
    """Rival 1: people do not vote with their own purse, but for how society as a whole is doing."""
    def purse(self, x):
        return np.zeros(len(x))


class Enough(Voters):
    """Rival 2: everyone has an idea of how much there should be, and votes for what comes closest
    to it. The more there is, the fewer want more (as with a thermostat). Nobody defends what they
    have out of habit. Half of all would rather have the whole change than nothing."""
    def __init__(self, w, seed=0, **how):
        super().__init__(w, seed=seed, **{**how, "habit": False})

    def election(self, w, step, knows=None):
        x, parts = self.reasons(w, knows)
        common = self.idea + sum(parts)
        self.why = [*parts, float(self.purse(x).mean())]
        adds = min(step * self.level, 1 - self.level)            # in the four years to come
        keep = yes(common + self.purse(x) + (0.5 - self.level / 2) / ENOUGH)
        more = yes(common + self.purse(x * min(step, 1.0))
                   + (0.5 - self.level - adds / 2) / ENOUGH)
        return float(keep.mean()), float(more.mean()), keep


class Talkers(Voters):
    """Rival 3: people change their minds about the idea itself. What they go through moves them a
    little every year, and so do their family and three friends. Those who like it want more."""
    def __init__(self, w, seed=0, **how):
        super().__init__(w, seed=seed, **{**how, "habit": False})
        r = np.random.default_rng(270_000 + seed)
        start = r.normal(0, 1, w.n)
        self.start = self.idea + start - start.mean()            # what they thought at first
        self.thinks = self.start.copy()
        friends = r.integers(0, w.n, (3, w.n))
        family = [np.arange(w.n) // 4 * 4 + (np.arange(w.n) + k) % 4 for k in (1, 2, 3)]
        self.near = np.array([*family, *friends]) % w.n

    def year_ends(self, w):
        super().year_ends(w)
        self.thinks = (self.thinks + LEARNS * self.purse(self.share)
                       + TALKS * (self.thinks[self.near].mean(axis=0) - self.thinks)
                       + FORGETS * (self.start - self.thinks))

    def election(self, w, step, knows=None):
        x, parts = self.reasons(w, knows)
        self.why = [*parts, float(self.thinks.mean())]
        if knows:                            # they have learnt what it gives them all things told
            self.thinks = self.thinks + TERM * LEARNS * (self.purse(x) - self.purse(self.share))
        # those who talk come to think more alike, but 1 vote of 100 should still be 1 vote
        keep = (self.thinks / self.thinks.std() + sum(parts) > 0).astype(float)
        return float(keep.mean()), float(keep.mean()), keep


class Camps(Voters):
    """Rival 4: most people follow their side. Two camps of equal size, one for the change and one
    against it, and only those in between look at what it gives them. To govern costs votes. When
    the camp against it wins it stops the change, and undoes it unless most people gain by it.
    When the camp for it is back, so is the change."""
    comes_back = True

    def __init__(self, w, seed=0, **how):
        super().__init__(w, seed=seed, **how)
        self.rules, self.terms = 1, 0        # 1: the camp for the change governs; -1: the other

    def election(self, w, step, knows=None):
        x, parts = self.reasons(w, knows)
        self.terms += 1
        self.why = [*parts, float(self.purse(x).mean())]
        habit = parts[-1] if self.rules > 0 else 0.0             # nobody campaigns to undo a habit
        between = yes(self.idea + parts[0] + parts[1] + habit + self.purse(x))
        luck = (parts[2] + parts[3]) / VOTE                      # all voters: campaign and chance
        wins = (CAMPS + (1 - 2 * CAMPS) * float(between.mean()) + luck
                - self.rules * RULING * self.terms)
        self.gains = float((x > 0).mean())
        return wins, wins, between

    def decides(self, keep, more):
        side = 1 if keep >= 0.5 else -1
        self.terms = self.terms if side == self.rules else 0
        self.rules = side
        if side > 0:
            return 1
        return 0 if self.gains > 0.5 and self.level > 0 else -1


TERM = 4            # years between elections
KINDS = {"habit": Voters, "not their own purse": NotTheirOwn, "enough": Enough,
         "talk": Talkers, "camps": Camps}


def yes(x):
    """How likely is a yes? Half and half at 0; 84 of 100 at 1."""
    return np.array([0.5 * (1 + math.erf(v / math.sqrt(2))) for v in x])


def at_home(w, x):
    """Couples share."""
    return np.where(w.alone, x, (x + x[w.mate]) / 2)
