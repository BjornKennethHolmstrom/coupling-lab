"""Growing up: children who are people, and what they take with them into adult life. (v0.12)

Two things follow a child. Some of it comes with the parents whatever happens to the family:
genes, habits, contacts, what they know. The rest is what the family lives through while the child
grows up. A month is harder the more the household lacks of what it needs and the less safe its
home is, and a little harder if the parents are ill or exhausted, or if the home is noisy, damp or
crowded. 0 = nothing of this, 1 = as hard as it gets.
At 20 the child takes over the place of someone who leaves working life."""
import numpy as np

from . import care, ownership, wants

ADULT = 240                             # months of childhood
PRIME = (168, 360)                      # parents aged 34 to 50, when their income is noted
YOUNG = (144, 180)                      # adults aged 32 to 34, when theirs is


def start(w):
    s, n = w.s, w.n
    pairs = (n + 1) // 2
    w.pair = np.arange(n) // 2
    w.random_childhood = np.random.default_rng(270_000 + w.seed)
    w.kids = np.zeros(n)                     # children at home, per adult (half of them each)
    w.child_need = np.zeros(n)               # ... and what they need, as a share of a grown-up's
    w.hard_now = np.zeros(pairs)             # how hard this month is for the family's children
    w.hard = np.zeros((pairs, 2))            # hard months so far, for the first and second child
    w.seen = np.zeros((pairs, 2))            # months that we have followed
    w.waiting = []                           # grown up, and waiting for a place
    w.last_grown = []                        # those who grew up most recently
    w.childhood = np.full(n, np.nan)         # share of hard months in each adult's childhood
    w.parents_were = np.full(n, np.nan)      # ... and in their parents' childhood, on average
    w.parents_place = np.full(n, -1)         # where the parents live, as long as they work
    w.parents_income, w.parents_pay = np.full(n, np.nan), np.full(n, np.nan)
    w.generation = np.zeros(n, int)
    w.moves_in = np.zeros(pairs, int)        # when the couple took over their place
    w.income_seen = np.zeros(n)
    w.prime_income, w.prime_months = np.zeros(pairs), np.zeros(pairs)
    w.young_income, w.young_months = np.zeros(n), np.zeros(n)
    w.insecure_months = np.zeros(n)          # since they were 20
    # where people stand among all others, apart from what childhood did to them
    w.standing = (np.log(np.maximum(w.wage / s.productivity - 1, 1e-9))
                  - np.log(s.wage_extra)) / s.wage_spread
    w.lives = []                             # one row per adult seen at 32-34, see `note_income`
    if s.generations:
        count(w)


def ages(w):
    """The two children's ages in months, one row per couple; negative before they are born."""
    life = w.life[::2]
    return np.stack([np.where(w.parents[::2], life - born, -1) for born in care.BIRTHS], axis=1)


def count(w):
    """Children cost money: half for each parent, whether they live together or not."""
    age = ages(w)
    at_home = ((age >= 0) & (age < ADULT)).sum(axis=1)
    w.kids = np.repeat(at_home / 2, 2)[:w.n]
    w.child_need = w.s.child_cost * w.kids


def month(w):
    """Before this month's needs are known: who grows up, and who leaves working life?"""
    s = w.s
    if not s.generations:
        return
    note_income(w)
    grow(w)
    count(w)


def grow(w):
    """Children live through what the family lived through last month. At 20 they are grown."""
    age = ages(w)
    child = (age >= 0) & (age < ADULT)
    early = np.where(age < 72, w.s.early_years, 1.0)         # do the first six years count more?
    w.hard += child * early * w.hard_now[:, None]
    w.seen += child * early
    for place, which in zip(*np.nonzero(age == ADULT)):
        a, b = 2 * place, 2 * place + 1
        followed = w.seen[place, which]
        if followed < 0.9 * ADULT:                           # born before we began
            continue
        came_from = [x for x in (w.childhood[a], w.childhood[b]) if np.isfinite(x)]
        grown = {"hard": w.hard[place, which] / followed,
                 "standing": (w.standing[a] + w.standing[b]) / np.sqrt(2),
                 "parents": np.mean(came_from) if came_from else np.nan,
                 "place": place, "stays": w.moves_in[place],
                 "income": w.prime_income[place] / max(w.prime_months[place], 1),
                 "pay": (w.wage[a] + w.wage[b]) / 2,
                 "generation": max(w.generation[a], w.generation[b]) + 1}
        w.waiting.append(grown)
        w.last_grown = (w.last_grown + [grown])[-200:]


def new_lives(w, leaves):
    """Someone who is 66 leaves, and someone who is 20 takes over the place."""
    s, r = w.s, w.random_childhood
    who = np.nonzero(leaves)[0]
    if len(who) == 0:
        return
    ownership.leave(w, leaves)
    inherit(w, leaves)
    places = np.unique(who // 2)
    w.hard[places], w.seen[places] = 0, 0
    w.prime_income[places], w.prime_months[places] = 0, 0
    w.moves_in[places] = w.month
    for i in who:
        noise, pick = r.normal(), r.random()                 # equally many draws whatever happens
        healthy, able = r.beta(12, 2, 2)
        if w.waiting:
            child = w.waiting.pop(0)
        elif w.last_grown:                                   # from elsewhere, with a childhood
            child = {**w.last_grown[int(pick * len(w.last_grown))], "place": -1}  # like others'
        else:
            child = {"hard": np.nan, "standing": r.normal(), "parents": np.nan, "place": -1,
                     "income": np.nan, "pay": np.nan, "generation": 0, "stays": 0}
        follows = s.follows_parents
        w.standing[i] = follows * child["standing"] + np.sqrt(1 - follows ** 2) * noise
        w.childhood[i], w.parents_were[i] = child["hard"], child["parents"]
        # the parents may have left working life while the child waited
        still_there = child["place"] >= 0 and w.moves_in[child["place"]] == child["stays"]
        w.parents_place[i] = child["place"] if still_there else -1
        w.parents_income[i], w.parents_pay[i] = child["income"], child["pay"]
        w.generation[i] = child["generation"]
        hard = 0.0 if np.isnan(child["hard"]) else child["hard"]
        left = hard ** s.first_hurts_most * (1 - s.preschool_helps * s.preschool)
        w.wage[i] = (1 + np.exp(np.log(s.wage_extra) + s.wage_spread * w.standing[i])) \
            * s.productivity * (1 - s.childhood_pay * left)
        w.best_health[i] = np.clip(healthy, 0.45, 1) * (1 - s.childhood_health * left)
        w.best_capacity[i] = np.clip(able, 0.45, 1) * (1 - s.childhood_health * left)
    w.health[who], w.capacity[who] = w.best_health[who], w.best_capacity[who]
    for old in (w.rent_debt, w.jobless_months, w.sanctioned, w.barred_months, w.months_worked,
                w.insurance_used, w.insurance_length, w.last_pay, w.grace_left, w.path_months,
                w.poor_home_months, w.young_income, w.young_months, w.insecure_months, w.path):
        old[who] = 0                                         # path 0 = looking for work
    w.homeless[who], w.housing[who] = False, 1.0
    w.trained[who] = False
    wants.new_lives(w, who)


def inherit(w, leaves):
    """What people have saved goes to their children, or is shared by all who turn 20."""
    left = np.where(leaves, w.savings, 0.0)
    if left.sum() <= 0:
        return
    w.savings = np.where(leaves, 0.0, w.savings)
    for place in np.unique(np.nonzero(leaves)[0] // 2):
        heirs = (w.parents_place == place) & ~leaves
        estate = left[2 * place:2 * place + 2].sum()
        w.parents_place[heirs] = -1
        if w.s.inheritance == "children" and heirs.any():
            w.savings[heirs] += estate / heirs.sum()
        else:                                # shared by all, or nobody is left to inherit
            young = leaves if w.s.inheritance != "children" else (w.life < 120)
            w.savings[young] += estate / young.sum()


def after_month(w):
    """How was this month for the families, all things taken together?"""
    s = w.s
    if not s.generations:
        return
    w.insecure_months += ~w.secure()
    parts = 1 + s.hard_no_home + s.hard_parents_ill + s.hard_poor_home       # all at once = 1
    bad = (np.minimum(1, w.shortfall / s.hard_when_short) + s.hard_no_home * (1 - w.housing)
           + s.hard_parents_ill * w.unwell + s.hard_poor_home * w.in_poor_home()) / parts
    w.hard_now = np.bincount(w.pair, bad, minlength=len(w.hard_now)) / 2


def note_income(w):
    """Incomes of parents at 34-50 and of adults at 32-34, compared with the average that month,
    as in studies of how much follows from parents to children."""
    income = w.income_seen
    middle = (w.life >= PRIME[0]) & (w.life < PRIME[1])
    w.prime_income += np.bincount(w.pair, income * middle, minlength=len(w.prime_income))
    w.prime_months += middle[::2]
    young = (w.life >= YOUNG[0]) & (w.life < YOUNG[1])
    w.young_income += income * young
    w.young_months += young
    for i in np.nonzero((w.life == YOUNG[1]) & np.isfinite(w.childhood)
                        & (w.young_months > 0))[0]:
        w.lives.append((w.month, w.generation[i], w.parents_income[i],
                        w.young_income[i] / w.young_months[i], w.childhood[i],
                        w.parents_were[i], w.insecure_months[i] / YOUNG[1],
                        w.parents_pay[i], w.wage[i]))


def couples_share(w):
    """Those who live together cover each other's needs, first from income, then from savings."""
    have = w.earnings + w.support + w.other_income + w.from_kin - w.to_kin
    gap = np.maximum(0, w.need_cost - have) * ~w.alone
    over = np.maximum(0, have - w.need_cost) * ~w.alone
    own = np.minimum(gap, w.savings)                         # one's own savings first
    asked = gap - own
    w.asked_of = asked[w.mate] * w.s.live_together            # makes the other want to earn more
    from_income = np.minimum(asked, over[w.mate])
    from_savings = np.minimum(asked - from_income, w.savings[w.mate])
    w.from_kin = w.from_kin + from_income + from_savings
    w.to_kin = w.to_kin + from_income[w.mate]
    w.savings = w.savings - from_savings[w.mate]
    w.gifts_from_savings += float(from_savings.sum())
