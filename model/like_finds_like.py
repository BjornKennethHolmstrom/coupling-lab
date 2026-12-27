"""Who has a partner that can help? (v0.21.1)

    python3 like_finds_like.py                 all of it (about 20 minutes on 2 cores)
    python3 like_finds_like.py --quick         a rough look
    python3 like_finds_like.py --keep-numbers  no new search for numbers that fit
    python3 like_finds_like.py --redraw        tables and figure from saved results

In v0.21 people found each other by age only. In reality those who earn much often live with each
other, and so do those who earn little. Those who are badly placed at work also separate more
often. Here we compare the two ways with the same people and the same luck, and ask what a partner
means for the third who are worst placed at work, and for the third who are best placed.
"""
import argparse
import copy
import csv
import os

import numpy as np

import check
import living_together
import measure_coupling as measure
import unpaid_care
from calibrate import ALIKE, REPAIRED, TRIALS, fits, look_at, repeat_trials
from care_currency import draw_numbers
from coupling import shocks, together
from coupling.world import World
from fingerprints import PEOPLE, WARM_UP, in_trouble
from living_together import HOME, build, follow
from sick_pay import LEAVE
from unpaid_care import EVIDENCE, in_parallel, look_at_care, run_for

SOCIETIES = {k: living_together.SOCIETIES[k] for k in (
    "Swedish-like", "Swedish-like, each person", "hardly any safety net",
    "hardly any, each person", "job guarantee", "full basic income", "basic income by need")}
BY_AGE = dict.fromkeys(ALIKE, 0.0)                            # as in v0.21
WAYS = ["by age", "alike"]
THIRDS = ["worst placed", "middle", "best placed"]
SETBACKS = ["job loss", "illness"]
MONEY = living_together.MONEY
PARTNERS = ["works, low pay", "works, better pay", "is out of work"]     # when the setback comes
RANGES = {"partners_alike": (0.3, 0.5), "same_luck": (0.4, 0.9), "weak_part": (0.1, 0.4)}
FITTING = "alike_numbers.csv"
KEPT = living_together.KEPT + ALIKE
COUNT = 96
SAVED = "v0211_scores.npz"


# ---- does it still look like Sweden? ------------------------------------------------------------
def try_numbers(job):
    numbers, seed = job
    if not all(fits(look_at_care(numbers, seed, **LEAVE, **HOME), EVIDENCE).values()):
        return False
    more = {**unpaid_care.SWEDISH, **LEAVE, **HOME}
    return (all(fits(look_at({**numbers, **REPAIRED}, seed, **more)).values())
            and all(fits(repeat_trials({**numbers, **REPAIRED}, seed, **more), TRIALS).values()))


def search(jobs, draws=2):
    r = np.random.default_rng(330)
    base = living_together.fitting(10 ** 6)
    work = [({**numbers, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for _ in range(draws) for i, numbers in enumerate(base)]
    good = in_parallel(try_numbers, work, jobs, 4)
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(KEPT)
        for (numbers, _), ok in zip(work, good):
            if ok:
                out.writerow([f"{numbers[k]:.5g}" for k in KEPT])
    print(f"{sum(good)} of {len(work)} combinations still fit")


def fitting(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    rows = [rows[i] for i in np.unique(np.linspace(0, len(rows) - 1, most).astype(int))]
    return [{k: float(r[k]) for k in KEPT} for r in rows]


# ---- how alike are they? ------------------------------------------------------------------------
def couples(w):
    """How alike partners are in pay (by rank), how much more often one is out of work when the
    other is (odds), and how many of the couples have both among the worst placed third"""
    a = np.nonzero(np.arange(w.n) < w.mate)[0]
    b = w.mate[a]
    pay = together.by_rank(w.wage)
    out = together.unwillingly_jobless(w)
    count = np.histogram2d(out[a], out[b], bins=2, range=[[0, 1], [0, 1]])[0]
    low = w.position < 1 / 3
    return np.corrcoef(pay[a], pay[b])[0, 1], count, (low[a] & low[b]).mean()


# ---- the setbacks --------------------------------------------------------------------------------
def one(job):
    """One society, one combination of numbers, and one way to find a partner."""
    name, way, numbers, seed = job
    numbers = {**numbers, **(BY_AGE if way == "by age" else {})}
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), WARM_UP)
    fine = w.employed & ~w.on_leave & ~in_trouble(w).any(axis=1) & (w.kin_need == 0)
    lot = np.random.default_rng(320_000 + seed).random(PEOPLE)
    hit = fine & (lot < 0.15)
    hit &= ~(hit[w.mate] & ~w.alone & (lot > lot[w.mate]))        # never both in a couple
    mate, alone = w.mate.copy(), w.alone.copy()
    third = np.minimum(2, (3 * w.position).astype(int))
    groups = [hit & ~alone & (third == k) for k in range(3)]
    like, count, both_low = couples(w)
    calm, money0, _, _ = follow(copy.deepcopy(w), mate)
    low_pay = together.by_rank(w.wage)[mate] < 1 / 3
    works = w.employed[mate]
    partners = [hit & ~alone & x for x in (works & low_pay, works & ~low_pay, ~works)]
    size = (len(SETBACKS), 3)
    found = {"own": np.empty(size), "partner": np.empty(size), "split": np.empty(size),
             "money": np.empty((*size, len(MONEY))),
             # sums, by the partner's work and the place of the one who is hit: how many people,
             # their own months, the partner's months, and what the partner pays
             "by partner": np.zeros((*size, 3, 4))}
    for k, shock in enumerate(SETBACKS):
        x = copy.deepcopy(w)
        shocks.hit(x, shock, hit)
        seen, money, _, _ = follow(x, mate)
        for g, who in enumerate(groups):
            found["own"][k, g] = measure.extra(seen, calm, who).sum()
            found["partner"][k, g] = measure.extra(seen, calm, who[mate] & ~alone).sum()
            found["money"][k, g] = (money - money0)[who].mean(axis=0)
        more = (seen.astype(float) - calm).sum(axis=(1, 2))
        paid = (money - money0)[:, MONEY.index("from partner")]
        for i, those in enumerate(partners):
            for g in range(3):
                who = those & (third == g)
                found["by partner"][k, i, g] = (who.sum(), more[who].sum(),
                                                more[mate[who]].sum(), paid[who].sum())
    found["together"] = np.array([(~alone)[third == g].mean() for g in range(3)])
    found["short"] = np.array([[calm[(alone == a) & (third == g), :, 1].mean()
                                for g in range(3)] for a in (True, False)])
    found["like"], found["count"], found["both low"] = np.array(like), count, np.array(both_low)
    found["errors"] = np.array([w.books_error, w.goods_error])
    together.everyone_alone(w)               # the same people, but living alone from now on
    calm = follow(copy.deepcopy(w), mate)[0]
    for k, shock in enumerate(SETBACKS):
        x = copy.deepcopy(w)
        shocks.hit(x, shock, hit)
        seen = follow(x, mate)[0]
        for g, who in enumerate(groups):
            found["split"][k, g] = measure.extra(seen, calm, who).sum()
    return found


def run_all(a):
    if not a.keep_numbers:
        search(a.jobs)
    sets = fitting(8 if a.quick else COUNT)
    sets = [{**new, **numbers} for numbers, new in zip(sets, draw_numbers(len(sets)))]
    found = in_parallel(one, [(name, way, numbers, i) for i, numbers in enumerate(sets)
                              for name in SOCIETIES for way in WAYS], a.jobs, 2)
    np.savez_compressed(SAVED, **{
        k: np.array([x[k] for x in found]).reshape(len(sets), len(SOCIETIES), len(WAYS),
                                                   *found[0][k].shape) for k in found[0]})


# ---- tables --------------------------------------------------------------------------------------
class Results:
    """Averages over combinations, and how much they could differ with other combinations."""
    def __init__(self, z, draws=1000):
        usable = np.all([np.isfinite(z[k]).reshape(len(z[k]), -1).all(axis=1) for k in z], axis=0)
        self.z, self.names = {k: z[k][usable] for k in z}, list(SOCIETIES)
        self.count, self.left_out = int(usable.sum()), int((~usable).sum())
        self.lots = np.random.default_rng(1).integers(0, self.count, (draws, self.count))

    def mean(self, what, name, way, lot=slice(None)):
        return self.z[what][lot, self.names.index(name), WAYS.index(way)].mean(axis=0)

    def between(self, function):
        many = np.array([function(lot) for lot in self.lots])
        return np.array([function(slice(None)), *np.nanpercentile(many, [5, 95], axis=0)])

    def by_partner(self, name, way, lot=slice(None)):
        """For each kind of partner and each third: months of one's own, months for the partner,
        and what the partner pays. Averages over people, and not over combinations."""
        sums = self.mean("by partner", name, way, lot)[0]
        return sums[..., 1:] / np.maximum(sums[..., :1], 1e-12)

    def easier(self, name, way, lot=slice(None)):
        return self.mean("own", name, way, lot) / self.mean("split", name, way, lot) - 1


def cells(x, form):
    low, high = f"{form}, {form}".split(", ")
    return "".join(f"{f'{form} [{low}, {high}]'.format(*c):>25}" for c in x.T)


def report(z, checks, out=print):
    r = Results(z)
    head = f"  {'':<26}{'partners found':>16}" + "".join(f"{t:>25}" for t in THIRDS)

    def rows(function, form):
        for name in r.names:
            for way in WAYS:
                out(f"  {name if way == WAYS[0] else '':<26}{way:>16}"
                    + cells(r.between(lambda lot: function(name, way, lot)), form))
    out("Coupling model v0.21.1: who has a partner that can help?\n"
        f"{r.count} combinations of numbers that fit Sweden when partners are alike; {PEOPLE} "
        f"people\n({r.left_out} more left out, where somewhere too few could be hit).\n"
        "Simulated. Averages, with the middle 90% in brackets when the combinations are drawn "
        "anew.\nPeople who are doing well and live with a partner meet a setback. Five years. The "
        "thirds are by the\nplace at work of the one who is hit: half pay, half how easily they "
        "find a job.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = r.z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")
    out("\nHOW ALIKE ARE PARTNERS in the Swedish-like society?")
    for way in WAYS:
        n = r.z["count"][:, 0, WAYS.index(way)].sum(axis=0)
        out(f"  {way:<10}pay, rank correlation {r.mean('like', r.names[0], way):.2f}   both out of "
            f"work, odds ratio {n[0, 0] * n[1, 1] / n[0, 1] / n[1, 0]:.1f}   both among the worst "
            f"placed third {r.mean('both low', r.names[0], way):.1%} of couples")
    out("\nHOW MANY LIVE WITH A PARTNER?\n" + head)
    rows(lambda name, way, lot: 100 * r.mean("together", name, way, lot), "{:.0f}")
    for a, who in enumerate(("LIVE ALONE", "LIVE WITH A PARTNER")):
        out(f"\nSHORT OF MONEY in an ordinary month, % of those who {who}\n{head}")
        rows(lambda name, way, lot: 100 * r.mean("short", name, way, lot)[a], "{:.1f}")
    out("\nAFTER JOB LOSS, for the worst placed: does it matter what the partner earns, or whether "
        f"the\npartner has work when it happens?\n  {'':<26}{'partners found':>16}{'partner':>20}"
        + "".join(f"{t:>25}" for t in ("own months", "partner's months", "partner pays"))
        + f"{'people':>9}")
    for name in r.names:
        for way in WAYS:
            found = r.between(lambda lot: r.by_partner(name, way, lot)[:, 0])
            many = r.z["by partner"][:, r.names.index(name), WAYS.index(way), 0, :, 0, 0]
            for i, partner in enumerate(PARTNERS):
                out(f"  {name if way == WAYS[0] and i == 0 else '':<26}{way if i == 0 else '':>16}"
                    f"{partner:>20}" + cells(found[:, i], "{:.1f}") + f"{many[:, i].sum():>9.0f}")
    for k, shock in enumerate(SETBACKS):
        for what, title in (("own", "months of trouble of their own"),
                            ("split", "the same people, if they had lived alone"),
                            ("partner", "months of trouble for the partner")):
            out(f"\nAFTER {shock.upper()}: {title}\n{head}")
            rows(lambda name, way, lot: r.mean(what, name, way, lot)[k], "{:.1f}")
        out(f"\nAFTER {shock.upper()}: own trouble with a partner, compared with alone\n{head}")
        rows(lambda name, way, lot: 100 * r.easier(name, way, lot)[k], "{:+.0f}%")
        for m in (1, 2, 0, 3, 4):
            out(f"\nAFTER {shock.upper()}: {MONEY[m]}, months of basic need in five years\n{head}")
            rows(lambda name, way, lot: r.mean("money", name, way, lot)[k, :, m], "{:.1f}")


def draw(z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left", "axes.labelsize": 8,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    r, x = Results(z, 2), np.arange(3)
    grey, red, pale, blue = "#b8b4ae", "#c2410c", "#f0b48a", "#1d4e79"
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.0))
    names = [t.replace(" ", "\n") for t in THIRDS]

    ax = axes[0, 0]
    for at, name in ((0, "Swedish-like"), (3.6, "hardly any safety net")):
        found = r.by_partner(name, "alike")[:, 0]
        ax.bar(at + x, found[:, 0], 0.6, color=red, label="their own" if at == 0 else None)
        ax.bar(at + x, found[:, 1], 0.6, bottom=found[:, 0], color=pale,
               label="the partner's" if at == 0 else None)
        ax.text(at + 1, -0.28, name, ha="center", fontsize=8,
                transform=ax.get_xaxis_transform())
    ax.set(xticks=[*x, *(x + 3.6)], ylabel="extra months of trouble",
           xticklabels=["low\npay", "better\npay", "no\nwork"] * 2)
    ax.legend(frameon=False, loc="upper left", fontsize=7.5)
    ax.set_title("a  The worst placed lose a job. What matters\nis whether the partner has work")

    for ax, letter, name in ((axes[0, 1], "b", "hardly any safety net"),
                             (axes[1, 0], "c", "Swedish-like")):
        apart, own, theirs = (r.mean(k, name, "alike")[0] for k in ("split", "own", "partner"))
        ax.bar(x - 0.18, apart, 0.34, color=grey, label="if they had lived alone")
        ax.bar(x + 0.18, own, 0.34, color=red, label="with a partner: their own")
        ax.bar(x + 0.18, np.maximum(0, theirs), 0.34, bottom=own, color=pale,
               label="... and the partner's")
        ax.set(xticks=x, xticklabels=names, ylabel="extra months of trouble", ylim=(0, 42))
        ax.set_title(f"{letter}  {name[0].upper() + name[1:]}: after a lost job")
    axes[0, 1].legend(frameon=False, loc="upper right", fontsize=7.5)

    ax = axes[1, 1]
    for at, name in ((0, "Swedish-like"), (3.6, "hardly any safety net")):
        money = r.mean("money", name, "alike")[0]
        ax.bar(at + x - 0.18, money[:, 1], 0.34, color=blue, label="support" if at == 0 else None)
        ax.bar(at + x + 0.18, money[:, 2], 0.34, color=pale,
               label="the partner" if at == 0 else None)
        ax.text(at + 1, -0.2, name, ha="center", fontsize=8,
                transform=ax.get_xaxis_transform())
    ax.set(xticks=[*x, *(x + 3.6)], xticklabels=["worst", "middle", "best"] * 2,
           ylabel="months of basic need in five years", ylim=(0, 9.8))
    ax.legend(frameon=False, loc="upper left", fontsize=7.5)
    ax.set_title("d  Who pays after a lost job?")
    fig.tight_layout(w_pad=2, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--keep-numbers", action="store_true")
    parser.add_argument("--redraw", action="store_true")
    parser.add_argument("--jobs", type=int, default=2)
    a = parser.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v0211_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v0211_alike.png")
