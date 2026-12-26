"""Elections: does a change go on, does it stop where it is, or is it undone? (v0.18)

Every fourth year people answer two questions. Shall we keep what we have? If so, shall we take
more steps? People differ in what they think of the idea itself. Beyond that they look at what the
change gives them and takes from them, as far as they can see it; at how the last year has been;
and at whether others have become more secure. They get used to what comes every month. And those
who lose much can campaign against it."""
import math
from statistics import NormalDist

import numpy as np

from . import ownership

PURSE = 4.5         # a promise worth 8% of the income moved 14 of 100 votes (Elinder et al. 2015)
MOST = 0.8          # but few votes are only for sale: at most about 29 of 100
HABIT = 0.0276      # a year. Alaska's dividend: 29 of 100 would rather pay tax than lose it in
#                     1984, and 64 of 100 in 2017
LAST_YEAR = 2.5     # 1% more to buy than the year before: 1 more vote of 100
OTHERS = 2.5        # 1 of 100 more people with secure basics: 1 more vote of 100
CHANCE = 0.075      # all that nobody can foresee: about 3 votes of 100 up or down
VOTE = 2.5          # near the middle, 0.025 on the scale of what people think is 1 vote of 100

REASONS = ["last year", "others", "campaign", "chance", "habit", "own purse"]


class Voters:
    """Remembers what people have noticed, and counts their votes."""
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
        # a tax on land is felt at once, as cheaper homes; not only when it is paid
        felt = s.land_tax
        if self.prices:
            felt = ownership.land_tax(w, max(0.01, s.home_yield + 0.5 * w.rate_gap_long))
        land = felt * s.place_rent * w.rent_level * w.price * (
            w.owns_home * w.plot + w.lets * w.plot_let)
        few = max(1 - w.all_own - w.workers_own, 0.05)
        profits = w.profits * ((1 - self.profit_tax) / (1 - s.profit_tax) / few - 1)
        self.net += gets - (w.tax - self.tax) * pay - s.top_tax * high - land - profits
        self.gets += gets
        self.income += np.maximum(w.earnings + w.support + w.other_income, w.price)
        self.goods += w.goods_each
        self.safe += w.secure().mean() / 12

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
        x, growth, before = self.share, self.growth, self.secure_before
        if knows:
            x = at_home(w, self.last) / at_home(w, knows.last) - 1
            growth, before = growth - knows.growth, knows.secure
        rich = np.argsort(np.argsort(at_home(w, ownership.net_wealth(w)))) >= 0.9 * w.n
        hurt = float(np.clip(-self.share[rich].mean() / 0.10, 0, 1))
        parts = [LAST_YEAR * growth, OTHERS * (self.secure - before), -VOTE * self.money * hurt,
                 CHANCE * self.chance.normal(), min(self.used, 1.0) if self.habit else 0.0]
        common, purse = self.idea + sum(parts[:-1]), self.purse(x)
        self.why = [*parts, float(purse.mean())]     # to look at afterwards: see REASONS
        keep = yes(common + purse + parts[-1])
        more = yes(common + self.purse(x * min(step, 1.0)))
        return float(keep.mean()), float(more.mean()), keep


def yes(x):
    """How likely is a yes? Half and half at 0; 84 of 100 at 1."""
    return np.array([0.5 * (1 + math.erf(v / math.sqrt(2))) for v in x])


def at_home(w, x):
    """Couples share."""
    return np.where(w.apart, x, (x + x[w.partner]) / 2)
