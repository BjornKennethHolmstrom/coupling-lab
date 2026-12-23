"""Following simulated societies and comparing them."""
import copy

import numpy as np

from . import shocks
from .settings import NEED
from .world import World

WARM_UP = 24            # months before we start measuring


def warmed_up(s, n=4000, seed=0):
    w = World(s, n, seed)
    for _ in range(WARM_UP):
        w.one_month()
    return w


def follow(w, months):
    """Run a society forward and note how it is doing each month."""
    notes = {name: [] for name in ("secure", "shortfall", "worst_off", "employed", "free_time",
                                   "output", "price", "tax", "support", "debt", "commons",
                                   "nature")}
    for _ in range(months):
        w.one_month()
        short = w.shortfall * (NEED - w.commons_given) / NEED       # share of all needs unmet
        busy = np.where(w.employed, w.hours * w.auto_hours, w.in_jg * w.s.jg_hours)
        for name, value in (
                ("secure", w.secure().mean()),                      # share of people
                ("shortfall", short.mean()),                        # share of need, average
                ("worst_off", np.sort(short)[-(w.n // 10):].mean()),    # ... worst-off tenth
                ("employed", w.employed.mean()), ("free_time", 1 - busy.mean()),
                ("output", w.output / w.n),                         # months of need per person
                ("price", w.price), ("tax", w.tax),
                ("support",                                         # share of output, with the
                 (w.support_cost + w.jg_cost) / max(w.output_value, 1e-9)),     # job guarantee
                ("debt", w.debt / max(12 * w.output_value, 1e-9)),  # in years of output
                ("commons", w.commons_given.mean() / NEED),         # share of need
                ("nature", w.alive.mean() if w.s.nature else np.nan)):      # how alive it is
            notes[name].append(float(value))
    return {name: np.array(values) for name, values in notes.items()}


def troubles(w):
    """How everyone is doing this month. One column per kind of trouble: not secure, ill or
    exhausted, not in work, too long days, (minus) income, and either of the first two."""
    return np.stack([~w.secure(), w.unwell, ~(w.employed | w.in_jg), w.overload > 0.05,
                     -w.income / w.price, ~w.secure() | w.unwell], axis=1).astype(float)


def public_money(w):
    """What support, guaranteed jobs and public care cost, in months of basic need."""
    return (w.support_cost + w.jg_cost + w.hearts_money_cost + w.services_cost) / w.price


def yearly_inflation(notes, last=12):
    p = notes["price"]
    return p[-1] / p[-1 - last] - 1


def average_inflation(prices):
    """Average yearly inflation over a list of monthly price levels."""
    return float((prices[-1] / prices[0]) ** (12 / (len(prices) - 1)) - 1)


def with_and_without(w, shock, months, share_hit=0.10, seed=0):
    """Run the same society twice, with and without a shock: the difference is its effect.

    Returns the people hit, and two lists (without, with) of monthly copies of what we need."""
    who = np.random.default_rng(10_000 + seed).random(w.n) < share_hit
    calm, shaken = copy.deepcopy(w), copy.deepcopy(w)
    shocks.hit(shaken, shock, who)
    history = []
    for world in (calm, shaken):
        months_seen = []
        for _ in range(months):
            world.one_month()
            months_seen.append({"deprived": world.deprived(), "secure": world.secure(),
                                "shortfall": world.shortfall * (NEED - world.commons_given),
                                "settled": world.employed | (world.path != 0)})
        history.append(months_seen)
    return who, history[0], history[1]
