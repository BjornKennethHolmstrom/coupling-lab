"""Who carries a setback at home? (v0.21)

    python3 living_together.py                 all of it (about 45 minutes on 2 cores)
    python3 living_together.py --quick         a rough look
    python3 living_together.py --keep-numbers  no new search for numbers that fit
    python3 living_together.py --redraw        tables and figure from saved results

People move in with each other, share a home and costs, pay for each other when one cannot, worry
about each other, and sometimes separate. Setbacks hit people who are doing well, some who live
alone and some who live with a partner who is not hit. In twin worlds without the setback we see
what it does to them, to the partner and to others.
"""
import argparse
import copy
import csv
import os

import numpy as np

import check
import fingerprints
import measure_coupling as measure
import sick_pay
import unpaid_care
from calibrate import REPAIRED, TOGETHER, TRIALS, fits, look_at, repeat_trials
from care_currency import draw_numbers
from coupling import shocks, together
from coupling.measure import public_money
from coupling.world import World
from fingerprints import AREAS, MONTHS, PEOPLE, STARTS, WARM_UP, cells, in_trouble
from sick_pay import LEAVE
from unpaid_care import EVIDENCE, in_parallel, look_at_care, run_for

HOME = {"live_together": True, "tested_together": True}
APART = {"tested_together": False}
WEAK = fingerprints.SOCIETIES["hardly any safety net"]
BASE = fingerprints.SOCIETIES["full basic income"]
SOCIETIES = {
    **fingerprints.SOCIETIES,
    "Swedish-like, each person": APART,                       # support that looks at each person
    "hardly any, each person": {**WEAK, **APART},
    "basic income by need": {**BASE, "guarantee_by_need": True},
    "without shared money": {"share_money": False, **APART},  # one tie at a time cut, to see
    "without shared worry": {"worry_shared": 0.0},            # what each of them does
    "without breaking up over it": {"trouble_parts": 0.0},
}
MAIN = list(fingerprints.SOCIETIES)
WHO = ["alone", "together", "partner"]                        # hit, hit, and the partner of the hit
MONEY = ["own pay", "own support", "from partner", "partner's pay", "partner's support"]
RANGES = {"shared_costs": (0.70, 0.82), "worry_shared": (0.2, 0.5), "trouble_parts": (1.0, 6.0)}
FITTING = "together_numbers.csv"
KEPT = sick_pay.KEPT + TOGETHER
COUNT = 96
SAVED = "v021_scores.npz"


# ---- does it still look like Sweden when people live together? ----------------------------------
def try_numbers(job):
    numbers, seed = job
    if not all(fits(look_at_care(numbers, seed, **LEAVE, **HOME), EVIDENCE).values()):
        return False
    more = {**unpaid_care.SWEDISH, **LEAVE, **HOME}
    return (all(fits(look_at({**numbers, **REPAIRED}, seed, **more)).values())
            and all(fits(repeat_trials({**numbers, **REPAIRED}, seed, **more), TRIALS).values()))


def search(jobs, draws=2):
    r = np.random.default_rng(310)
    work = [({**numbers, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for _ in range(draws) for i, numbers in enumerate(sick_pay.fitting(10 ** 6))]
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


def build(numbers, **more):
    return sick_pay.build(numbers, **{**HOME, **more})


# ---- the setbacks --------------------------------------------------------------------------------
def follow(w, mate):
    """Five years: trouble by area, money that comes in, who has separated, and public money."""
    seen = np.empty((w.n, MONTHS, len(AREAS)), bool)
    money, public = 0, 0
    parted = np.zeros(w.n, bool)
    for month in range(MONTHS):
        w.one_month()
        seen[:, month] = in_trouble(w)
        own = np.stack([w.earnings, w.support, w.from_kin - w.to_kin], axis=1) / w.price
        money = money + np.column_stack([own, own[mate, :2]])
        public += public_money(w)
        parted |= w.mate != mate
    return seen, money, parted, public


def one(job):
    """One society, one combination of numbers."""
    name, numbers, seed = job
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), WARM_UP)
    fine = w.employed & ~w.on_leave & ~in_trouble(w).any(axis=1) & (w.kin_need == 0)
    lot = np.random.default_rng(320_000 + seed).random(PEOPLE)
    hit = fine & (lot < 0.15)
    hit &= ~(hit[w.mate] & ~w.alone & (lot > lot[w.mate]))        # never both in a couple
    mate, lives_alone = w.mate.copy(), w.alone.copy()
    groups = {"alone": hit & w.alone, "together": hit & ~w.alone}
    groups["partner"] = groups["together"][mate] & ~w.alone
    others = ~hit & ~groups["partner"]
    first = w.first & groups["together"]                         # does more of the care at home
    size = [hit.sum(), groups["together"].sum(), (~w.alone).mean()]
    areas = len(AREAS)
    calm, money0, parted0, public0 = follow(copy.deepcopy(w), mate)
    found = {"table": np.full((len(WHO), areas, areas), np.nan), "others": np.empty(areas),
             "monthly": np.empty((len(WHO), areas, MONTHS)), "roles": np.empty((2, areas)),
             "money": np.empty((areas, len(MONEY))), "public": np.empty(areas),
             "parted": np.empty((2, areas)), "split": np.zeros((areas, areas))}
    for k, shock in enumerate(STARTS.values()):
        x = copy.deepcopy(w)
        shocks.hit(x, shock, hit)
        seen, money, parted, public = follow(x, mate)
        more = seen.astype(float) - calm
        for g, who in enumerate(groups.values()):
            found["table"][g, :, k] = measure.extra(seen, calm, who)
            found["monthly"][g, k] = more[who].mean(axis=0).sum(axis=1)
        found["others"][k] = more[others].sum() / hit.sum()
        total = more.sum(axis=(1, 2))
        for g, who in enumerate((first, groups["together"] & ~w.first)):
            found["roles"][g, k] = total[mate[who]].mean()       # what the partner carries
        found["money"][k] = (money - money0)[groups["together"]].mean(axis=0)
        found["public"][k] = (public - public0) / hit.sum()
        found["parted"][:, k] = parted0[groups["together"]].mean(), \
            parted[groups["together"]].mean()
    if name in MAIN:                         # the same people, but living alone from now on
        together.everyone_alone(w)
        calm_alone = follow(copy.deepcopy(w), mate)[0]
        for k, shock in enumerate(STARTS.values()):
            x = copy.deepcopy(w)
            shocks.hit(x, shock, hit)
            found["split"][:, k] = measure.extra(follow(x, mate)[0], calm_alone,
                                                 groups["together"])
    found["usual"] = np.stack([calm[lives_alone].mean(axis=(0, 1)),
                               calm[~lives_alone].mean(axis=(0, 1))])
    found["size"] = np.array(size)
    found["errors"] = np.array([w.books_error, w.goods_error])
    return found


def run_all(a):
    if not a.keep_numbers:
        search(a.jobs)
    sets = fitting(8 if a.quick else COUNT)
    sets = [{**new, **numbers} for numbers, new in zip(sets, draw_numbers(len(sets)))]
    found = in_parallel(one, [(name, numbers, i) for i, numbers in enumerate(sets)
                              for name in SOCIETIES], a.jobs, 2)
    np.savez_compressed(SAVED, **{
        k: np.array([x[k] for x in found]).reshape(len(sets), len(SOCIETIES), *found[0][k].shape)
        for k in found[0]})


# ---- tables --------------------------------------------------------------------------------------
class Results:
    """Averages over combinations, and how much they could differ with other combinations."""
    def __init__(self, z, draws=1000):
        usable = np.isfinite(z["table"]).all(axis=(1, 2, 3, 4)) \
            & np.isfinite(z["roles"]).all(axis=(1, 2, 3))
        self.z = {k: z[k][usable] for k in z}
        self.names = list(SOCIETIES)
        self.count, self.left_out = int(usable.sum()), int((~usable).sum())
        self.lots = np.random.default_rng(1).integers(0, self.count, (draws, self.count))

    def mean(self, what, name, lot=slice(None)):
        return self.z[what][lot, self.names.index(name)].mean(axis=0)

    def between(self, function):
        many = np.array([function(lot) for lot in self.lots])
        return np.array([function(slice(None)), *np.nanpercentile(many, [5, 95], axis=0)])

    def total(self, name, who, lot=slice(None)):
        """Extra months of trouble after each of the five setbacks"""
        return self.mean("table", name, lot)[WHO.index(who)].sum(axis=0)

    def coupling(self, name, who):
        return measure.Coupling(self.mean("table", name)[WHO.index(who)], AREAS)

    def part(self, name, lot=slice(None)):
        """How much of the couple's extra trouble the partner carries"""
        own, partner = (self.total(name, who, lot) for who in ("together", "partner"))
        return partner / (own + partner)

    def easier(self, name, lot=slice(None)):
        """The own trouble of someone with a partner, compared with the same person living alone"""
        return self.total(name, "together", lot) / self.mean("split", name, lot).sum(axis=0) - 1

    def surer(self, name, who, k, than):
        """In how many combinations is the trouble less than in another society?"""
        x = self.z["table"][:, :, WHO.index(who)].sum(axis=2)[:, :, k]
        return (x[:, self.names.index(name)] < x[:, self.names.index(than)]).mean()


def report(z, checks, out=print):
    r = Results(z)
    head = f"  {'':<28}" + "".join(f"{k + ' (' + STARTS[k] + ')':>24}" for k in AREAS)
    size = r.z["size"][:, 0]
    out("Coupling model v0.21: who carries a setback at home?\n"
        f"{r.count} combinations of numbers that fit Sweden also when people live together; "
        f"{PEOPLE} people\n({r.left_out} more left out, where somewhere too few could be hit).\n"
        "Simulated. Averages, with the middle 90% in brackets when the combinations are drawn "
        "anew.\nPeople who are doing well meet one setback each: about "
        f"{size.mean(axis=0)[0]:.0f} people in each run, {size.mean(axis=0)[1]:.0f} of them with "
        f"a\npartner. Extra months of trouble during {MONTHS} months.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = r.z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    out("\nHOW MANY ARE IN TROUBLE WITHOUT ANY SETBACK FROM US: living alone / with a partner")
    out(f"  {'':<28}" + "".join(f"{k:>16}" for k in AREAS))
    for name in r.names:
        a, b = r.mean("usual", name)
        out(f"  {name:<28}" + "".join(f"{f'{x:.1%} / {y:.1%}':>16}" for x, y in zip(a, b)))

    for who, title in zip(WHO, ("SOMEONE WHO LIVES ALONE: extra months of trouble",
                                "SOMEONE WITH A PARTNER: extra months of their own",
                                "THE PARTNER: extra months")):
        out(f"\n{title}\n{head}")
        for name in r.names:
            out(f"  {name:<28}" + cells(r.between(lambda lot: r.total(name, who, lot)),
                                        "{:.1f}"))
    out(f"\nTHE PARTNER'S PART of what the couple carries\n{head}")
    for name in r.names:
        out(f"  {name:<28}" + cells(r.between(lambda lot: r.part(name, lot)), "{:.0%}"))
    out("\nTHE SAME PEOPLE, if they had lived alone from the month of the setback: extra months\n"
        + head)
    for name in MAIN:
        out(f"  {name:<28}" + cells(r.between(lambda lot: r.mean("split", name, lot).sum(axis=0)),
                                    "{:.1f}"))
    out(f"\nIS IT EASIER WITH A PARTNER? Own trouble with one, compared with those numbers\n{head}")
    for name in MAIN:
        out(f"  {name:<28}" + cells(r.between(lambda lot: r.easier(name, lot)), "{:+.0%}"))
    out(f"\nOTHERS: extra months for all who are not in the couple, for each person hit\n{head}")
    for name in r.names:
        out(f"  {name:<28}" + cells(r.between(lambda lot: r.mean("others", name, lot)),
                                    "{:.1f}"))

    out("\nTHE PARTNER, by whether he or she does more or less of the care at home\n" + head)
    for name in r.names[:len(MAIN)]:
        less, more = r.mean("roles", name)               # the one who was hit does more / less
        out(f"  {name:<28}" + "".join(f"{f'{x:.1f} / {y:.1f}':>24}" for x, y in zip(more, less)))

    out("\nTHE FIRST TROUBLE, HOW FAR IT SPREADS, AND LOOPS (alone / with a partner)\n" + head)
    for name in r.names:
        a, b = r.coupling(name, "alone"), r.coupling(name, "together")
        out(f"  {name:<28}" + "".join(
            f"{f'{x:.1f} x {1 + p:.2f} / {y:.1f} x {1 + q:.2f}'.replace('nan', '–'):>24}"
            for x, p, y, q in zip(a.own, a.spread, b.own, b.spread))
            + f"   loops {a.loops:.2f} / {b.loops:.2f}")

    out("\nWHERE THE PARTNER'S TROUBLE IS, after each setback")
    for name in r.names:
        table = r.mean("table", name)[2]
        out(f"\n  {name}\n  {'begins in:':<14}" + "".join(f"{k:>10}" for k in AREAS))
        for k, line in zip(AREAS, table):
            out(f"  {'partner ' + k:<14}" + "".join(f"{x:>10.2f}" for x in line))

    out("\nWHO PAYS after a lost job? Months of basic need in five years, for each person hit with "
        "a partner\n  " + f"{'':<28}" + "".join(f"{k:>19}" for k in MONEY)
        + f"{'public, all costs':>19}")
    for name in r.names:
        out(f"  {name:<28}" + "".join(
            f"{x:>19.2f}" for x in [*r.mean("money", name)[0], r.mean("public", name)[0]]))

    out("\nHAVE THEY SEPARATED WITHIN FIVE YEARS? With the setback, and how much more often\n"
        + head)
    for name in r.names:
        calm, hit = r.mean("parted", name)
        out(f"  {name:<28}" + "".join(f"{f'{y:.1%} ({y - x:+.1%})':>24}"
                                      for x, y in zip(calm, hit)))

    out("\nHOW SURE ARE THE DIFFERENCES? Share of combinations with less trouble for the partner")
    for name, than in (("Swedish-like, each person", MAIN[0]),
                       ("hardly any, each person", "hardly any safety net"),
                       ("without shared worry", MAIN[0]), ("without shared money", MAIN[0]),
                       ("without breaking up over it", MAIN[0]),
                       ("job guarantee", MAIN[0]), ("full basic income", MAIN[0]),
                       ("no sick pay", MAIN[0]), ("hardly any safety net", MAIN[0])):
        out(f"  {name + ' < ' + than:<52}" + "".join(
            f"{r.surer(name, 'partner', k, than):>8.0%}" for k in range(len(AREAS)))
            + "   (own: " + " ".join(
            f"{r.surer(name, 'together', k, than):.0%}" for k in range(len(AREAS))) + ")")


def draw(z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left", "axes.labelsize": 8,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    r = Results(z, 2)
    alone, own, partner, state = "#b8b4ae", "#c2410c", "#f0b48a", "#1d4e79"
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.4))
    rows = np.arange(len(AREAS))
    names = ["lost job", "large bill", "lost home", "illness", "relative\nneeds care"]
    for ax, letter, name in zip(axes[0], "ab", ("Swedish-like", "hardly any safety net")):
        apart = r.mean("split", name).sum(axis=0)
        mine, theirs = r.total(name, "together"), np.maximum(0, r.total(name, "partner"))
        ax.barh(rows - 0.2, apart, 0.36, color=alone, label="if they had lived alone")
        ax.barh(rows + 0.2, mine, 0.36, color=own, label="with a partner: their own")
        ax.barh(rows + 0.2, theirs, 0.36, left=mine, color=partner, label="... and the partner's")
        ax.set(yticks=rows, yticklabels=names, xlim=(0, 78), xlabel="extra months of trouble")
        ax.invert_yaxis()
        ax.set_title(f"{letter}  {name[0].upper() + name[1:]}: what a setback\nbrings to the "
                     "same people, alone or as two")
    axes[0, 0].legend(frameon=False, loc="upper right", fontsize=7.5)

    ax = axes[1, 0]
    shown = {"Swedish-like": "Swedish-like", "Swedish-like, each person":
             "... if support looks\nat each person",
             "hardly any safety net": "hardly any safety net",
             "hardly any, each person": "... if support looks\nat each person",
             "full basic income": "full basic income"}
    rows = np.array([0, 1, 2.4, 3.4, 4.8])
    money = np.array([r.mean("money", name)[0] for name in shown])
    ax.barh(rows - 0.18, money[:, 1], 0.34, color=state, label="support")
    ax.barh(rows + 0.18, np.maximum(0, money[:, 2]), 0.34, color=partner, label="the partner")
    ax.set(yticks=rows, yticklabels=shown.values(), xlabel="months of basic need in five years")
    ax.invert_yaxis()
    ax.legend(frameon=False, loc="lower right", fontsize=7.5)
    ax.set_title("c  Who pays when someone with a\npartner loses a job?")

    ax = axes[1, 1]
    shown = {"Swedish-like": "Swedish-like", "full basic income": "basic income,\nthe same for all",
             "basic income by need": "basic income,\nmore if alone"}
    k = AREAS.index("money")
    for x, name in enumerate(shown):
        a, b = 100 * r.mean("usual", name)[:, k]
        ax.bar(x - 0.18, a, 0.34, color=alone, label="lives alone" if x == 0 else None)
        ax.bar(x + 0.18, b, 0.34, color=own, label="lives with a partner" if x == 0 else None)
        for at, value in ((x - 0.18, a), (x + 0.18, b)):
            ax.text(at, value + 0.08, f"{value:.1f}", ha="center", fontsize=7.5)
    ax.set(xticks=range(len(shown)), xticklabels=shown.values(), ylabel="% of the time",
           ylim=(0, 5.6))
    ax.legend(frameon=False, loc="upper right", fontsize=7.5)
    ax.set_title("d  Short of money in an ordinary month")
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
    with open("v021_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v021_together.png")
