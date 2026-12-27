"""Living together: one home, two purses that help each other, and a life with someone who worries
when things go wrong. (v0.21)

Until now everyone had a partner for life, or none. They shared care, but not money, home or worry.
Here people move in together, separate, and may find someone else. Whoever they had children with
is still the children's other parent (`w.partner`). The one they live with is `w.mate`, and those
who live alone have themselves as `mate`."""
import numpy as np

from . import care

# age in months of working life (20 years = 0): chance per year of moving in with someone, and of
# separating. Set so that about as many live with a partner as in Sweden.
UNTIL = (60, 240, care.LIFE + 1)                            # 25, 40 and 66 years
MOVE_IN, PART = (0.05, 0.04, 0.06), (0.13, 0.07, 0.018)
PARENTS_PART = 0.019                                        # with children at home, as in Sweden
AT_START = (0.17, 0.60, 0.69)                               # share who live with a partner
FIRST_HOME = 114                                            # at the latest, for coming parents


def by_age(w, values):
    return np.asarray(values)[np.searchsorted(UNTIL, w.life, side="right")]


def by_rank(x):
    """From 0 for the lowest to 1 for the highest."""
    ranks = np.empty(len(x))
    ranks[np.argsort(x, kind="stable")] = np.arange(len(x))
    return (ranks + 0.5) / len(x)


def place(w):
    """How well placed is everyone at work? Half of it is pay, half is how easily they find a job.
    If partners are alike, the same places are handed out in another way, so that those who may
    have children with each other get places that resemble each other (v0.21.1)."""
    s, n = w.s, w.n
    if s.live_together and max(s.partners_alike, s.same_luck) > 0:
        w.random_alike = np.random.default_rng(330_000 + w.seed)
        for trait, near in (("wage", s.partners_alike), ("job_luck", s.same_luck)):
            first, other = w.random_alike.normal(size=(2, (n + 1) // 2))
            other = near * first + np.sqrt(1 - near ** 2) * other
            order = np.argsort(np.stack([first, other], axis=1).ravel()[:n])
            handed_out = np.empty(n)
            handed_out[order] = np.sort(getattr(w, trait))
            setattr(w, trait, handed_out)
    w.pay_place, w.luck_place = by_rank(w.wage), by_rank(w.job_luck)
    w.position = by_rank(w.pay_place + w.luck_place)        # 0 = worst placed, 1 = best


def start(w):
    s, n = w.s, w.n
    w.mate, w.alone = w.partner, w.apart                    # as before v0.21
    w.need_scale = 1.0                                      # what one person needs
    w.asked_of = np.zeros(n)                                # what one's mate lacks
    w.mate_over = np.zeros(n)                               # what one's mate has beyond need
    w.separations = 0
    w.settled = False                                       # True: nobody meets or separates
    if not s.live_together:
        return
    w.random_together = np.random.default_rng(310_000 + w.seed)
    lot = w.random_together.random(n)[np.arange(n) // 2]
    here = np.arange(n)
    parents = w.parents & (w.life >= FIRST_HOME)
    share = np.where(parents, np.where(w.life < 240, 0.85, 0.70), by_age(w, AT_START) * 0.8)
    w.looking = np.zeros(n, bool)                           # would like to live with someone
    w.mate = np.where((lot < share) & (w.partner != here), w.partner, here)
    w.poor_home = w.poor_home[np.minimum(here, w.mate)]
    w.home_first = w.home_first | w.home_first[w.mate]
    note_who_lives_alone(w)


def note_who_lives_alone(w):
    s, here = w.s, np.arange(w.n)
    w.alone = w.mate == here
    w.apart = w.mate != w.partner                           # from the children's other parent
    # two who share a home need less each. The average person still needs what we always said
    w.need_scale = np.where(w.alone, 1.0, s.shared_costs) / average(s)


def average(s):
    """About 62% of those aged 20-65 live with a partner in the model."""
    return 1 - 0.62 * (1 - s.shared_costs)


def month(w):
    s = w.s
    if not s.live_together or w.settled:
        return
    n, here = w.n, np.arange(w.n)
    meets, parts, stays = w.random_together.random((3, n))
    first = here < w.mate                                   # one of the two in every couple
    trouble = unwillingly_jobless(w)
    trouble = trouble | trouble[w.mate]
    family = ~w.apart & w.parents & (w.life >= care.BIRTHS[0]) & (w.life < care.BIRTHS[1] + 216)
    risk = np.where(family, PARENTS_PART, by_age(w, PART)) / 12 \
        * (1 + s.trouble_parts * trouble)
    if s.weak_part > 0:                                     # as often as before on average
        risk = risk * np.exp(s.weak_part * (1 - w.position - w.position[w.mate]) * 1.7)
    new = w.life == 0                                       # 20 years old, and on one's own
    leave = ~w.alone & ((first & (parts < risk)) | new)
    leave |= leave[w.mate]
    separate(w, leave, stays)
    move_in(w, meets)
    one_home(w)
    note_who_lives_alone(w)


def everyone_alone(w):
    """The same people, each in a home of their own and for good. Used to see what a partner
    does."""
    w.mate, w.settled = np.arange(w.n), True
    note_who_lives_alone(w)


def separate(w, leave, lot):
    """One of them keeps the home. The other finds a new one, better or worse. Two households
    need more than one."""
    here = np.arange(w.n)
    other = w.mate
    moves = leave & ((lot < lot[other]) | ((lot == lot[other]) & (here < other)))
    w.separations += int(moves.sum())
    w.rent_debt[moves] = 0
    w.poor_home[moves] = lot[moves] < 0.5 * w.s.poor_home_other
    w.mate = np.where(leave, here, w.mate)


def move_in(w, lot):
    """Coming parents move in with each other. Others with someone of about the same age."""
    here = np.arange(w.n)
    single = w.mate == here
    w.looking = single & (w.looking | (lot < by_age(w, MOVE_IN) / 12))
    coming = w.parents & (w.life < care.BIRTHS[0]) & (w.partner != here)
    both = coming & single & single[w.partner]
    ready = both & (w.looking | w.looking[w.partner] | (w.life >= FIRST_HOME))
    join(w, here[ready & (here < w.partner)], w.partner[ready & (here < w.partner)])
    who = np.nonzero(w.looking & ~coming & (w.mate == here))[0]
    who = who[np.argsort(w.life[who], kind="stable")]
    if max(w.s.partners_alike, w.s.same_luck) > 0:
        find_alike(w, who)
        return
    a, b = who[:len(who) // 2 * 2:2], who[1::2]
    near = np.abs(w.life[a] - w.life[b]) < 120
    join(w, a[near], b[near])


def find_alike(w, who):
    """Everyone who is looking has an idea of whom they want: someone of about their own age,
    placed more or less like themselves. If nobody is close to that, they wait."""
    s, noise = w.s, w.random_alike.random((2, w.n))
    pay = s.partners_alike * w.pay_place + (1 - s.partners_alike) * noise[0]
    luck = s.same_luck * w.luck_place + (1 - s.same_luck) * noise[1]
    left = list(who)
    while len(left) > 1:
        a = left.pop(0)
        others = np.array(left)
        far = np.hypot(w.pay_place[others] - pay[a], w.luck_place[others] - luck[a]) \
            + (np.abs(w.life[others] - w.life[a]) >= 120)
        if far.min() < 0.3:
            b = int(others[np.argmin(far)])
            left.remove(b)
            join(w, np.array([a]), np.array([b]))


def join(w, a, b):
    """They keep the best of their two homes, and its unpaid rent."""
    if len(a) == 0:
        return
    w.mate[a], w.mate[b] = b, a
    w.looking[a] = w.looking[b] = False

    def bad(x):
        return 10 * w.homeless[x] + w.rent_debt[x] + 0.5 * w.poor_home[x]
    best = np.where(bad(a) <= bad(b), a, b)
    for home in (w.homeless, w.rent_debt, w.poor_home, w.housing, w.poor_home_months):
        kept = home[best].copy()
        home[a], home[b] = kept, kept


def unwillingly_jobless(w):
    return ~w.employed & ~w.in_jg & (w.path == 0)           # 0 = looking for work


# ---- what a household has in common --------------------------------------------------------------
def of_both(w, x):
    """The average of the two in a couple, and people's own for those who live alone."""
    return (x + x[w.mate]) / 2 if w.s.live_together else x


def purse(w):
    """The savings that count when someone asks for support."""
    return of_both(w, w.savings) if w.s.tested_together else w.savings


def one_home(w):
    """What happens to a home happens to both who live in it."""
    first = np.minimum(np.arange(w.n), w.mate)
    for name in ("evict", "rehouse", "move", "home", "mend"):
        setattr(w.luck, name, getattr(w.luck, name)[first])


def lacks(w, gap):
    """How much support is there a right to, if a couple is expected to live on what both have?
    `gap` is what each lacks, below zero for those who have more than enough."""
    w.mate_over = np.zeros(w.n)
    if not w.s.tested_together:
        return gap
    other = np.where(w.alone, 0.0, gap[w.mate])
    w.mate_over = np.maximum(0, -other)
    short, others_short = np.maximum(0, gap), np.maximum(0, other)
    together = np.maximum(0, gap + other)
    return np.where(short > 0, np.minimum(short, together * short / np.maximum(
        short + others_short, 1e-12)), gap)


def worry(w, own):
    """Part of what weighs on one of them weighs on the other, and so does the other's illness."""
    s = w.s
    if not s.live_together:
        return 0.0
    return ~w.alone * (s.worry_shared * own[w.mate] + s.stress_worry * w.unwell[w.mate])
