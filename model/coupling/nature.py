"""Living nature: what we take from it, how it recovers, and who keeps to the rules. (v0.10)

Every region has two kinds of nature, one that recovers in years and one that takes decades.
How alive it is goes from 0 (worn out) to 1 (untouched). It regrows fastest when it is half
alive. If more is taken than grows back, there is less left to grow from.
"""
import numpy as np

from . import leaves, trust

KINDS = ["waters and pastures", "forests and soils"]
USERS = 10                               # farmers, fishers, foresters: ten per region
TODAY = 2.0                              # goods used per person and month, when this begins
BORDER_STOPS = 0.43                      # with a charge at the border 6% moves abroad instead of
#                                          14% (carbon; Branger and Quirion 2014)
RAW_COSTS = 2.0                          # ... which costs at most twice what it costs here today
PERMITS_AT_MOST = 4.0                    # nature never costs more than five times the work it takes
MOST_PRODUCTIVE = 0.5                    # how alive nature is when it regrows fastest


def start(w):
    s = w.s
    w.goods_cost, w.nature_gap = 1.0, 0.0
    w.dearer_here, w.elsewhere, w.raw_abroad = 1.0, 0.0, 0.0       # see `made_abroad`
    w.forgone = np.zeros(w.n)                # what the rules keep each user from taking
    w.permit_price = 0.0                     # see `permits`
    w.used = w.use_wanted = w.used_usual = w.may_use = 0.0
    w.goods_here = w.goods_used = 0.0
    w.cut = np.zeros(w.n)                    # what people could pay for, but there was no room for
    w.nature_income = np.zeros(w.n)          # rewards for sparing nature, and shares of charges
    w.nature_cost = w.charge_paid = 0.0
    if not s.nature:
        return
    r = np.random.default_rng(200_000 + w.seed)
    w.random_nature = r
    w.nature_past = []                       # what surveys have found, once a year
    w.quota = None
    shape = (len(KINDS), w.n_regions)
    w.nature_began = w.month
    w.alive = np.clip(r.normal(s.nature_now, 0.10, shape), 0.10, 0.95)
    w.alive_at_start = w.alive.mean(axis=1)
    w.alive_usual = float(w.alive.mean())    # what people are used to: see wellbeing.health
    w.speed = np.array([s.nature_quick, s.nature_slow])[:, None] / 12
    # at its best, nature gives `nature_room` times what is taken from it today
    today = w.made_lately / w.n if s.nature_whole and w.made_lately > 0 else TODAY
    if s.nature_whole and w.made_lately > 0:
        w.used_usual = w.used = w.goods_used = w.made_lately - w.exports + w.imports
    w.most_growth = s.nature_room * today * w.region_size / len(KINDS)
    w.nature_size = 4 * w.most_growth / w.speed
    w.weather = np.ones(shape)
    w.misjudged = np.exp(r.normal(0, s.misjudge, shape))     # nobody knows exactly
    w.taken = np.zeros(shape)
    w.nature_per_good = 1.0
    w.got = 1.0                          # share of what people wanted from nature that they got
    _users(w, r)
    leaves.start(w)


def _users(w, r):
    """Those who take directly from nature. Some cooperate if others do, some never do."""
    mean, spread = 0.34, 0.21            # among 679 forest users in Ethiopia (Rustagi 2010)
    size = mean * (1 - mean) / spread ** 2 - 1
    shape = (w.n_regions, USERS)
    w.cooperators = r.beta(mean * size, (1 - mean) * size, w.n_regions)
    kind = r.random(shape)
    if_others_do = kind < w.cooperators[:, None]
    free_riders = kind > 1 - 0.17 * (1 - w.cooperators[:, None])         # 11% of all
    w.follows_others = np.where(if_others_do, 1.0, np.where(free_riders, 0.0, 0.5))
    w.temptation = r.uniform(-0.1, 1.0, shape)        # below zero: always keeps to the rules
    order = r.random(w.n)                             # which of the region's people are they?
    first = np.lexsort((order, w.region))
    begin = np.searchsorted(w.region[first], np.arange(w.n_regions))
    w.users = first[begin[:, None] + np.arange(USERS)]
    w.keeps_rules = r.random(shape) < 0.5
    w.tempted = np.zeros(shape, bool)                 # would like more than the rules allow


def month(w):
    """Weather and regrowth, and what a worn nature does to the cost of goods."""
    s = w.s
    if not s.nature:
        return
    if (w.month - w.nature_began) % 12 == 1:
        w.weather = np.exp(w.random_nature.normal(0, s.weather, w.alive.shape))
    w.alive = np.clip(w.alive + regrowth(w) - w.taken / w.nature_size, 0.01, 1.0)
    # the less that is left, the more work it takes to get the same amount
    where = np.average(w.alive, axis=1, weights=w.alive)
    harder = w.alive_at_start / np.maximum(where, 0.05)
    if s.nature_whole and s.buys_raw:        # nobody works harder for it than to buy it abroad
        harder = np.minimum(harder, RAW_COSTS)
    more_work = np.mean(harder) - 1
    if w.raw_abroad > 0:                     # but not to get what comes from abroad
        more_work *= w.taken.sum() / (w.taken.sum() + w.raw_abroad)
    w.goods_cost = max(0.5, 1 + s.nature_work * more_work + s.swap_work * (1 - w.got))
    w.auto_prices *= w.goods_cost
    w.dearer_here = w.goods_cost
    permits(w)
    if leaves.paid(w) > 0:                   # who uses nature pays, and passes the cost on
        passed_on = 1 + leaves.paid(w) * s.nature_work * w.nature_per_good
        w.auto_prices *= passed_on
        if not abroad_too(w):                     # ... which those who make goods abroad do not pay
            w.dearer_here *= passed_on


def abroad_too(w):
    """Does what is bought abroad count, too?"""
    return w.s.border or w.s.use_limit > 0


def permits(w):
    """A limit on what people here use of nature, wherever it was taken. Whoever sells goods needs
    permits for what they took. When too few are left they get dearer, and goods are made with
    less. (v0.25)"""
    s = w.s
    if s.use_limit <= 0:
        w.permit_price = w.may_use = 0.0
        return
    years = (w.month - w.nature_began) / 12
    w.may_use = w.used_usual * (1 - (1 - s.use_limit) * min(s.use_part, years / s.use_years))
    if w.use_wanted > 0:
        dearer = (w.use_wanted / w.may_use) ** (1 / (6 * s.charge_response))
        at_most = min(s.nature_need ** (-1 / s.charge_response), 1 + PERMITS_AT_MOST)
        price = float(np.clip((1 + leaves.rate(w)) * dearer, 1.0, at_most)) - 1
        w.permit_price = max(0.0, price - s.nature_charge)


def room(w, essentials, extras, others):
    """If goods cannot be made with less, there have to be fewer goods. Basic needs come first.
    What part of the other goods that they can pay for does each person get, and what part of the
    machines and materials?"""
    w.cut = np.zeros(w.n)
    all_wanted = float(essentials.sum() + extras.sum()) + others
    if w.s.use_limit <= 0 or w.may_use <= 0:
        return np.ones(w.n), 1.0
    each = w.used / max(w.goods_used, 1e-9)              # nature for each good, last month
    w.use_wanted = each * all_wanted
    enough = w.may_use / each - float(essentials.sum())
    rest = all_wanted - float(essentials.sum())
    part = float(np.clip(enough / max(rest, 1e-9), 0, 1))
    if part == 1.0:
        return np.ones(w.n), 1.0
    if not w.s.use_rations:                  # all give up as large a part of the rest
        return np.full(w.n, part), part
    # rations: nobody gets more than a certain amount, the same for all
    low, high = 0.0, float((essentials + extras).max())
    for _ in range(40):
        ration = (low + high) / 2
        gets = np.minimum(extras, np.maximum(0, ration - essentials))
        low, high = (ration, high) if gets.sum() < part * extras.sum() else (low, ration)
    return np.divide(gets, extras, out=np.ones(w.n), where=extras > 0), part


def thriftier(w, goods):
    """How much less nature do goods take because it costs more to use? With a limit on use, those
    who sell abroad get their permits back, so for them nothing changes."""
    less = leaves.use_after_charge(w)
    if w.s.use_limit <= 0:
        return less
    sold = min(1.0, w.exports / max(goods, 1e-9))
    return sold * (1 + w.s.nature_charge) ** -w.s.charge_response + (1 - sold) * less


def near_home(w):
    """How alive is nature where each person lives?"""
    return w.alive.mean(axis=0)[w.region]


def joy(w):
    """A living nature near home, and the energy and the time to be in it. (0 to 1)"""
    time = np.where(w.employed, 0.15 + 0.85 * (1 - w.hours * w.auto_hours), 1.0)
    time = np.maximum(0, np.where(w.in_jg, 0.36, time) - w.care_load)
    return near_home(w) * np.minimum(1, w.capacity / 0.6) * (0.5 + 0.5 * time)


def made_abroad(w):
    """What is bought abroad takes from nature there, as much as the same goods took here from the
    start. If they pay the same charge at the border, they are made with less, too."""
    years = (w.month - w.nature_began) / 12
    each = (1 - w.s.thrift) ** years * (leaves.use_after_charge(w) if abroad_too(w) else 1.0)
    w.elsewhere = w.imports * each + w.raw_abroad
    # what people here use, wherever it was taken: not what is sold to others
    here = (float(w.taken.sum()) + w.raw_abroad) / max(w.goods_here, 1e-9)
    sold = here * (1 + w.s.nature_charge) ** -w.s.charge_response / w.less_each \
        if w.s.use_limit > 0 else here
    w.used = float(w.taken.sum()) + w.elsewhere - w.exports * sold
    w.goods_used = max(w.goods_here + w.imports - w.exports, 1e-9)
    # if we sell less abroad, others make those goods themselves: what the whole world takes
    w.taken_in_all = float(w.taken.sum()) + w.elsewhere - w.exports * (1 - w.s.thrift) ** years


def regrowth(w):
    """Slow when little is left, and when nature is already full. Below a tipping point it is
    weaker still."""
    weakened = np.minimum(1, w.alive / w.s.nature_tips) if w.s.nature_tips > 0 else 1.0
    years = (w.month - w.nature_began) / 12
    at_most = 1 - w.s.nature_shrinks * min(1, years / 20)    # a warmer climate, for instance
    grows = w.speed * w.alive * (at_most - w.alive) * weakened * w.weather
    if w.s.restore_budget > 0:               # paid work with planting, clearing and wetting
        grows = grows * (1 + w.s.restore_gain * w.s.restore_budget / 0.01)
    return grows


def take(w, goods):
    """People want this many goods. Returns how many there is enough nature for: if there is
    less, they make do with other materials, but only up to a point."""
    s = w.s
    w.goods_here = goods
    years = (w.month - w.nature_began) / 12
    usual = goods * (1 - s.thrift) ** years
    w.less_each = thriftier(w, goods)
    wanted = usual * w.less_each
    asked = wanted * w.alive / w.alive.sum()              # more is taken where more is left
    within_reach = s.nature_reach * MOST_PRODUCTIVE * w.speed * w.alive * w.nature_size
    each = np.repeat(np.minimum(asked, within_reach)[:, :, None] / USERS, USERS, axis=2)
    each = before = each * w.appetite
    if s.nature_rule != "none" or s.leaves != "none":
        fair = _limit(w)[:, :, None] / USERS
        if s.leaves == "deeds":              # agreements ask for more than a fair share does
            fair = fair * s.signers_take
        w.tempted = (each > fair).any(axis=0)
        if s.limits_part < 1:                # new limits go only a part of the way at first
            fair = np.where(each > fair, each - s.limits_part * (each - fair), fair)
        _keep_or_break(w)
        each = np.where(w.keeps_rules, np.minimum(each, fair), each)
        if s.quota_filled > 0:               # "use it or lose it"
            at_most = np.minimum(fair, within_reach[:, :, None] / USERS)
            each = np.where(w.keeps_rules, np.maximum(each, s.quota_filled * at_most), each)
        if s.leakage > 0:
            each = leaves.others_take_it(w, before, each)
        leaves.settle(w, before, fair, each)
    w.taken = each.sum(axis=2)
    if s.nature_rule != "none":
        less = np.maximum(0, before - each).sum(axis=0) * leaves.unit_worth(w)
        w.forgone = np.bincount(w.users.ravel(), less.ravel(), minlength=w.n)
    else:
        w.forgone = np.zeros(w.n)
    got = min(1.0, float(w.taken.sum()) / max(usual, 1e-12))
    if s.nature_whole and s.buys_raw:        # part of what is not taken here is bought abroad:
        moves = s.nature_leaks * (BORDER_STOPS if abroad_too(w) else 1.0) * (1 - got)
        moves = max(moves, s.nature_need - got)      # at least what goods cannot be made without
        w.raw_abroad = moves * usual
        got += moves
    pays = float(w.taken.sum()) + (w.raw_abroad if abroad_too(w) else 0.0)
    leaves.charge(w, pays)
    w.nature_per_good = pays / max(goods, 1e-12)
    w.got += (got - w.got) / 6                           # changing how things are made takes time
    return goods * min(1.0, got / s.nature_need)


def _limit(w):
    """What the rules allow: what nature gives at its best, and much less while it recovers.
    With gentle limits people may always take 70% of what grows back."""
    if w.s.limits_by == "quota":
        return _quota(w)
    seems = np.clip(w.alive * w.misjudged, 0, 1)
    allowed = _advice(w, seems)
    if w.s.gentle_limits:
        allowed = np.maximum(allowed, 0.7 * regrowth(w) * w.misjudged)
    return allowed * w.nature_size


def _advice(w, seems):
    """How much can be taken, if nature is as alive as it seems."""
    return MOST_PRODUCTIVE * w.speed * np.minimum(1, seems / MOST_PRODUCTIVE) * seems


def _quota(w):
    """A fixed amount for a year, from a survey that may be old, rosy or only an average."""
    s = w.s
    if w.quota is None or (w.month - w.nature_began) % 12 == 0:
        w.nature_past.append(w.alive.copy())
        then = w.nature_past[max(0, len(w.nature_past) - 1 - s.limits_delay)]
        seems = then * w.misjudged
        if s.limits_average:
            seems = np.repeat(seems.mean(axis=1, keepdims=True), w.n_regions, axis=1)
        seems = np.clip(seems + s.rosy * (1 - seems) * seems / 0.25, 0, 1)
        w.quota = _advice(w, seems) * w.nature_size * (1 + s.above_advice)
    return w.quota


def _keep_or_break(w):
    """Do users keep to the limits? It depends on what others do, on whether anyone would
    notice, on whether they can afford to, and on any reward (then also without limits)."""
    s = w.s
    reward = leaves.pull(w)
    others = w.keeps_rules.mean(axis=1, keepdims=True)
    officials = s.official_watch if s.nature_rule in ("officials", "both") else 0.0
    neighbours = s.neighbour_watch * others if s.nature_rule in ("neighbours", "both") else 0.0
    noticed = 1 - (1 - officials) * (1 - neighbours)
    in_need = ~w.was_secure[w.users]
    moved = w.follows_others * others + noticed if s.nature_rule != "none" else 0.0
    keeps = moved + reward + trust.willing(w) > w.temptation * w.appetite + s.need_breaks * in_need
    thinks_again = w.random_nature.random(w.keeps_rules.shape) < 1 / 6
    w.keeps_rules = np.where(thinks_again, keeps | ~w.tempted, w.keeps_rules)
