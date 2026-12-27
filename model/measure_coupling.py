"""How strongly are the areas of people's lives coupled? A measure for any data. (v0.20)

This file knows nothing about our model. It needs only numpy, and numbers that say who is in trouble
in which area, and when.

    python3 measure_coupling.py mydata.csv      a table with the columns person, time and one
                                                column for each area (1 = in trouble, 0 = not)

The idea. Something goes wrong in one area of life, say work. How much trouble does it bring there,
and how much in other areas? Count the months:

    spread        months of trouble in other areas for each month in the area where it began
    half-time     after how many months half of all the extra trouble is over
    carried       the part of the extra trouble that falls on others than those it happened to
    loops         how much trouble gives rise to new trouble. Below 1 it dies out by itself, and at
                  1 it would go on for ever. It is counted like the reproduction number of a disease
    piling up     two setbacks at once, compared with the sum of each alone. 1 = nothing extra

The best source is an experiment: the same people with and without the setback. Without one, there
are `from_events` (what follows when something new goes wrong, compared with others in the same
situation) and `from_survey` (who is in trouble from one interview to the next). They cannot tell
what causes what, so see results/v0.20 for how far they miss when we know the answer.
"""
import csv
import sys

import numpy as np

LEAST = 0.3         # with fewer months than this where it began, "for each month" says nothing


# ---- from an experiment -------------------------------------------------------------------------
def extra(with_it, without, hit):
    """Extra trouble in each area for each person hit. Both are people x months x areas."""
    return (with_it.astype(float) - without)[hit].sum(axis=1).mean(axis=0)


def half_time(with_it, without, hit):
    """After how many months is half of the extra trouble over?"""
    monthly = (with_it.astype(float) - without)[hit].sum(axis=(0, 2))
    return half_of(monthly)


def half_of(monthly):
    total = np.cumsum(monthly)
    if total[-1] <= 0:
        return np.nan
    k = int(np.argmax(total >= total[-1] / 2))
    before = total[k - 1] if k else 0.0
    return k + (total[-1] / 2 - before) / (total[k] - before)


def carried_by_others(with_it, without, hit):
    more = (with_it.astype(float) - without).sum(axis=(1, 2))
    return more[~hit].sum() / more.sum()


# ---- the coupling between areas -----------------------------------------------------------------
class Coupling:
    """`table[to, start]`: extra trouble in each area (rows) when something goes wrong in one of
    them (columns)."""
    def __init__(self, table, areas=None):
        self.table = np.asarray(table, float)
        self.areas = areas or [str(k) for k in range(len(self.table))]
        self.own = np.diag(self.table).copy()                    # trouble where it began
        starts = self.own > LEAST
        self.per_month = np.where(starts, self.table / np.where(starts, self.own, 1), 0.0)
        np.fill_diagonal(self.per_month, 1.0)
        # What we see has gone round and round: months = direct + direct x direct + ... The
        # inverse takes that apart. How long trouble lasts by itself is counted as its own.
        back = np.linalg.inv(self.per_month)
        self.longer = np.diag(back).copy()                       # by going round, x times longer
        self.direct = np.eye(len(self.table)) - back / self.longer[:, None]

    @property
    def spread(self):
        """Months of trouble elsewhere for each month where it began. One number per start."""
        return np.where(self.own > LEAST, self.per_month.sum(axis=0) - 1, np.nan)

    @property
    def total(self):
        """All extra trouble for each setback: trouble where it began x (1 + spread)"""
        return self.table.sum(axis=0)

    @property
    def loops(self):
        return float(max(abs(np.linalg.eigvals(self.direct))))

    def without(self, area):
        """What would the table be if nothing could go wrong in one of the areas?"""
        k = self.areas.index(area)
        direct = self.direct.copy()
        direct[k], direct[:, k] = 0, 0
        table = np.linalg.inv(np.eye(len(direct)) - direct) * (self.own / self.longer)
        table[k] = 0
        return table


def from_direct(direct, own):
    """The other way round: what one would see, if one knew how strongly each area presses on each
    other. Used to test the measure."""
    whole = np.linalg.inv(np.eye(len(direct)) - direct)
    return whole / np.diag(whole) * own


# ---- without an experiment ----------------------------------------------------------------------
def from_survey(trouble):
    """People x interviews x areas. Trouble at one interview is explained by all kinds of trouble
    at the one before."""
    people, times, areas = trouble.shape
    before = trouble[:, :-1].reshape(-1, areas).astype(float)
    after = trouble[:, 1:].reshape(-1, areas).astype(float)
    x = np.column_stack([np.ones(len(before)), before])
    b = np.linalg.lstsq(x, after, rcond=None)[0][1:].T           # rows: to, columns: from
    return np.linalg.inv(np.eye(areas) - b)


def from_events(trouble, months, step=3):
    """People x months x areas. Those for whom something new goes wrong in one area are compared,
    for some time afterwards, with those for whom it does not, and who were in the same trouble in
    all areas the month before."""
    people, times, areas = trouble.shape
    y = trouble.astype(float)
    ahead = np.cumsum(np.concatenate([np.zeros((people, 1, areas)), y], axis=1), axis=1)
    table = np.full((areas, areas), np.nan)
    whens = range(1, times - months + 1, step)
    for start in range(areas):
        rows, sums = [], []
        for t in whens:
            fine = y[:, t - 1, start] == 0
            others = np.delete(y[fine, t - 1], start, axis=1)
            rows.append(np.column_stack([y[fine, t, start], np.ones(fine.sum()), others]))
            sums.append((ahead[:, t + months] - ahead[:, t])[fine])
        x, z = np.concatenate(rows), np.concatenate(sums)
        if x[:, 0].sum() >= 20:                                  # enough to say anything
            table[:, start] = np.linalg.lstsq(x, z, rcond=None)[0][0]
    return table


def read(path):
    """A file with the columns person, time and one for each area. People who are not there at
    every time are left out."""
    with open(path, newline="") as f:
        lines = list(csv.DictReader(f))
    areas = [k for k in lines[0] if k not in ("person", "time")]
    times = sorted({float(x["time"]) for x in lines})
    place = {t: k for k, t in enumerate(times)}
    found = {}
    for x in lines:
        found.setdefault(x["person"], {})[place[float(x["time"])]] = [float(x[k]) for k in areas]
    whole = [[p[k] for k in range(len(times))] for p in found.values() if len(p) == len(times)]
    return np.array(whole), areas, len(found) - len(whole)


def show(c, out=print):
    """A dash: too little trouble where it began to say anything."""
    out(f"  {'begins in:':<14}" + "".join(f"{k:>10}" for k in c.areas))
    def line(name, numbers):
        out(f"  {name:<14}" + "".join(
            f"{'–' if few else f'{x:.2f}':>10}" for x, few in zip(numbers, np.isnan(c.spread))))
    for k, name in enumerate(c.areas):
        line("to " + name, c.per_month[k])
    line("spread", c.spread)
    out(f"  loops: {c.loops:.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    trouble, names, left_out = read(sys.argv[1])
    print(f"{len(trouble)} people at {trouble.shape[1]} times ({left_out} left out, since they are "
          "not there every time)\n\nTimes in trouble in each area, for each time in the area where "
          "it began.\nThis is what goes together from one time to the next, not proof of what "
          "causes what.")
    show(Coupling(from_survey(trouble), names))
