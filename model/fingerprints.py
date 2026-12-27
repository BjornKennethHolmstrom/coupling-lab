"""The coupling fingerprint of ten societies. (v0.20)

    python3 fingerprints.py            all of it (about 25 minutes on 2 cores)
    python3 fingerprints.py --quick    a rough look
    python3 fingerprints.py --redraw   tables and figure from saved results

The atlas shows what setbacks do under nine sets of rules. Here we count it in one common measure,
which can be used on other data as well: measure_coupling.py. A tenth society, with hardly any
safety net, shows how it looks when most is coupled.

The same people, who are doing well, meet one setback at a time, each beginning in its own area of
life: work, money, home, health and time. Each happens in a twin world where all else is alike. We
follow them for five years.
"""
import argparse
import copy
import json

import numpy as np

import check
import measure_coupling as measure
import sick_pay
from atlas import SOCIETIES as ATLAS
from care_currency import draw_numbers
from coupling import shocks
from coupling.world import World
from sick_pay import build, fitting
from unpaid_care import in_parallel, run_for

SOCIETIES = {**ATLAS, "hardly any safety net": sick_pay.SOCIETIES["... and hardly any safety net"]}
AREAS = ["work", "money", "home", "health", "time"]
STARTS = {"work": "job loss", "money": "bill", "home": "eviction", "health": "illness",
          "time": "care need"}
PAIRS = [("work", "health"), ("work", "money"), ("health", "time")]
# which area we keep out of it, and what the model remembers about it
HELD = {"home": ("homeless", "housing", "poor_home", "poor_home_months", "rent_debt"),
        "health": ("health", "capacity", "unwell")}
PEOPLE, MONTHS, WARM_UP = 2000, 60, 132
REGISTER = 24                    # how many months we follow people in the register
COUNT = 96
SAVED = "v020_scores.npz"


def in_trouble(w):
    """One column for each area of life: 1 for those in trouble this month."""
    return np.stack([~(w.employed | w.in_jg),                                    # no paid work
                     (w.shortfall > w.line[:, 0]) | (w.rent_debt > 0),           # not enough money
                     w.homeless,                                                 # no home
                     w.unwell,                                                   # ill or worn out
                     w.overload > 0.05], axis=1)                                 # too long days


def follow(w, note=None, hold=None, hit=None):
    """Five years. `note`: a list to fill with how everyone's home and health are, each month.
    `hold`: an area where those who were hit fare exactly as in such a list, whatever happens."""
    seen = np.empty((w.n, MONTHS, len(AREAS)), bool)
    for month in range(MONTHS):
        w.one_month()
        if hold:
            area, history = hold
            for name in HELD[area]:
                getattr(w, name)[hit] = history[month][name][hit]
        if note is not None:
            note.append({name: getattr(w, name).copy() for names in HELD.values()
                         for name in names})
        seen[:, month] = in_trouble(w)
    return seen


def one(job):
    """One society, one combination of numbers."""
    name, numbers, seed = job
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), WARM_UP)
    fine = w.employed & ~w.on_leave & ~in_trouble(w).any(axis=1) & (w.kin_need == 0)
    lot = np.random.default_rng(300_000 + seed).random(PEOPLE)
    hit = fine & (lot < 0.12)
    poor = w.savings < np.median(w.savings[fine])
    calm, history = copy.deepcopy(w), []
    without = follow(calm, history)
    areas = len(AREAS)
    found = {"table": np.empty((areas, areas)), "others": np.empty(areas),
             "monthly": np.empty((areas, areas, MONTHS)), "poor": np.empty((areas, areas)),
             "pairs": np.empty((len(PAIRS), areas)),
             "held": np.zeros((len(HELD), areas, areas))}
    for k, (start, shock) in enumerate(STARTS.items()):
        x = copy.deepcopy(w)
        shocks.hit(x, shock, hit)
        seen = follow(x)
        more = seen.astype(float) - without
        found["table"][:, k] = measure.extra(seen, without, hit)
        found["poor"][:, k] = measure.extra(seen, without, hit & poor)
        found["others"][k] = more[~hit].sum() / hit.sum()
        found["monthly"][:, k] = more[hit].mean(axis=0).T
        for h, area in enumerate(HELD):              # and if one area could be kept out of it?
            if area != start:
                x = copy.deepcopy(w)
                shocks.hit(x, shock, hit)
                found["held"][h, :, k] = measure.extra(follow(x, None, (area, history), hit),
                                                       without, hit)
    for k, pair in enumerate(PAIRS):
        x = copy.deepcopy(w)
        for start in pair:
            shocks.hit(x, STARTS[start], hit)
        found["pairs"][k] = measure.extra(follow(x), without, hit)
    # what would one see without an experiment? Interviews once a year, or a register each month
    found["survey"] = measure.from_survey(without[:, 5::12])
    found["events"] = measure.from_events(without, REGISTER)
    found["usual"] = without.mean(axis=(0, 1))
    found["errors"] = np.array([calm.books_error, calm.goods_error])
    return found


def run_all(a):
    sets = fitting(8 if a.quick else COUNT)
    sets = [{**numbers, **new} for numbers, new in zip(sets, draw_numbers(len(sets)))]
    found = in_parallel(one, [(name, numbers, i) for i, numbers in enumerate(sets)
                              for name in SOCIETIES], a.jobs, 2)
    np.savez_compressed(SAVED, **{
        k: np.array([x[k] for x in found]).reshape(len(sets), len(SOCIETIES), *found[0][k].shape)
        for k in found[0]})


class Results:
    """Averages over combinations, and how much they could differ with other combinations."""
    def __init__(self, z, draws=1000):
        # leave out combinations where, in some society, nobody was doing well enough to be hit
        usable = np.isfinite(z["table"]).all(axis=(1, 2, 3))
        self.z = {k: z[k][usable] for k in z}
        self.names, self.count, self.left_out = list(SOCIETIES), usable.sum(), (~usable).sum()
        self.lots = np.random.default_rng(1).integers(0, self.count, (draws, self.count))

    def mean(self, what, name, lot=slice(None)):
        x = self.z[what][lot, self.names.index(name)]
        ok = np.isfinite(x)                      # the register may have too few cases to tell
        with np.errstate(invalid="ignore"):
            return np.where(ok, x, 0).sum(axis=0) / ok.sum(axis=0)

    def coupling(self, name, what="table", lot=slice(None)):
        return measure.Coupling(np.nan_to_num(self.mean(what, name, lot)), AREAS)

    def early(self, name):
        """The right answer for as long as we follow people in the register"""
        return measure.Coupling(self.mean("monthly", name)[:, :, :REGISTER].sum(axis=2), AREAS)

    def seen(self, name, what):
        """Spread as seen without an experiment. Nothing where there are too few cases."""
        enough = np.isfinite(self.z[what][:, self.names.index(name)]).all(axis=1).any(axis=0)
        return np.where(enough, self.coupling(name, what).spread, np.nan)

    def between(self, function):
        """The number, and between what 90% lie when the combinations are drawn anew."""
        many = np.array([function(lot) for lot in self.lots])
        return np.array([function(slice(None)), *np.nanpercentile(many, [5, 95], axis=0)])

    def spread(self, name):
        return self.between(lambda lot: self.coupling(name, lot=lot).spread)

    def total(self, name):
        return self.between(lambda lot: self.coupling(name, lot=lot).total)

    def loops(self, name):
        return self.between(lambda lot: self.coupling(name, lot=lot).loops)

    def half(self, name):
        return self.between(lambda lot: np.array([
            measure.half_of(x) for x in self.mean("monthly", name, lot).sum(axis=0)]))

    def others(self, name):
        """Extra trouble for others, for each person hit"""
        return self.between(lambda lot: self.mean("others", name, lot))

    def together(self, name):
        """Two setbacks at once, compared with the sum of each alone"""
        def one_lot(lot):
            total = self.coupling(name, lot=lot).total
            alone = [total[AREAS.index(a)] + total[AREAS.index(b)] for a, b in PAIRS]
            return self.mean("pairs", name, lot).sum(axis=1) / alone
        return self.between(one_lot)

    def poor(self, name):
        """Trouble for those with little in the bank, compared with all who are hit"""
        return self.between(lambda lot: self.mean("poor", name, lot).sum(axis=0)
                            / self.coupling(name, lot=lot).total)

    def less(self, name, k):
        """In how many combinations is the trouble less than in the first society?"""
        total = self.z["table"].sum(axis=2)[:, :, k]
        return (total[:, self.names.index(name)] < total[:, 0]).mean()


def cells(x, form="{:.2f}"):
    """The number, with 90% of what it could be in brackets"""
    middle, low, high = np.atleast_2d(x.T).T
    pattern = f"{form} [{form}, {form}]"
    return "".join(f"{'–' if np.isnan(c[0]) else pattern.format(*c):>24}"
                   for c in zip(middle, low, high))


def order(a, b):
    """How alike do two lists put things in order? 1 = the same order, 0 = nothing in common"""
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = (np.argsort(np.argsort(x[ok])) for x in (a, b))
    return np.corrcoef(a, b)[0, 1]


def report(z, checks, out=print):
    r = Results(z)
    head = f"  {'':<25}" + "".join(f"{k + ' (' + STARTS[k] + ')':>24}" for k in AREAS)
    out("Coupling model v0.20: how strongly are the areas of life coupled in ten societies?\n"
        f"{r.count} combinations of numbers that fit Sweden, six trials and the care figures; "
        f"{PEOPLE} people\n({r.left_out} more left out, where somewhere nobody could be hit).\n"
        "Simulated. Averages, with the middle 90% in brackets when the "
        "combinations are drawn anew.\nThe same people, who are doing well, meet one setback each. "
        f"Extra months of trouble during {MONTHS} months.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    out("\nHOW MANY ARE IN TROUBLE WITHOUT ANY SETBACK FROM US")
    out(f"  {'':<25}" + "".join(f"{k:>10}" for k in AREAS))
    for name in r.names:
        out(f"  {name:<25}" + "".join(f"{x:>10.1%}" for x in r.mean("usual", name)))

    for title, get, form in (
            ("TOTAL: extra months of trouble for each person hit", r.total, "{:.1f}"),
            ("SPREAD: months elsewhere for each month in the area where it began", r.spread,
             "{:.2f}"),
            ("HALF-TIME: after how many months half of it is over", r.half, "{:.0f}"),
            ("OTHERS: extra months for people who were not hit, for each person hit", r.others,
             "{:.1f}"),
            ("LITTLE IN THE BANK: total for the poorer half, compared with all", r.poor, "{:.2f}")):
        out(f"\n{title}\n{head}")
        for name in r.names:
            out(f"  {name:<25}" + cells(get(name), form))

    out("\nTHE FIRST TROUBLE: months in the area where it began\n" + head)
    for name in r.names:
        out(f"  {name:<25}" + "".join(f"{x:>24.1f}" for x in r.coupling(name).own))

    out("\nHOW SURE ARE THE DIFFERENCES? Share of combinations with a smaller total than the "
        "Swedish-like\n" + head)
    for name in r.names[1:]:
        out(f"  {name:<25}" + "".join(f"{r.less(name, k):>24.0%}" for k in range(len(AREAS))))

    out("\nLOOPS: 0 = trouble gives no new trouble, 1 = it would go on for ever")
    for name in r.names:
        out(f"  {name:<25}" + cells(r.loops(name)))

    out("\nTWO AT ONCE, compared with the sum of each alone")
    out(f"  {'':<25}" + "".join(f"{' + '.join(STARTS[k] for k in pair):>24}" for pair in PAIRS))
    for name in r.names:
        out(f"  {name:<25}" + cells(r.together(name)))

    out("\nTHE WHOLE TABLES: months in each area (rows) for each month where it began (columns)")
    for name in r.names:
        out(f"\n  {name}")
        measure.show(r.coupling(name), out)

    out("\nIF ONE AREA COULD BE KEPT OUT OF IT: total, tried in the model / foretold by the table")
    out(head)
    for h, area in enumerate(HELD):
        out(f"  nothing more goes wrong with the {area}")
        for name in r.names:
            tried, told = r.mean("held", name)[h].sum(axis=0), r.coupling(name).without(area)
            out(f"  {name:<25}" + "".join(
                f"{'' if k == area else f'{a:.1f} / {b:.1f}':>24}"
                for k, a, b in zip(AREAS, tried, told.sum(axis=0))))

    for what, title, right in (
            ("survey", "INTERVIEWS ONCE A YEAR: spread as they show it (the right answer)",
             lambda name: r.coupling(name).spread),
            ("events", f"A REGISTER FOR EVERY MONTH, {REGISTER} months ahead: spread as it shows "
             "it (the right answer)", lambda name: r.early(name).spread)):
        out(f"\n{title}\n{head}")
        seen = np.array([r.seen(name, what) for name in r.names])
        truth = np.array([right(name) for name in r.names])
        for name, line, answers in zip(r.names, seen, truth):
            out(f"  {name:<25}" + "".join(
                f"{f'{x:.2f} ({y:.2f})'.replace('nan', '–'):>24}"
                for x, y in zip(line, answers)))
        out(f"  {'off by, on average':<25}" + "".join(
            f"{x:>24.2f}" for x in np.nanmean(np.abs(seen - truth), axis=0)))
        out(f"  {'same order (1 = yes)':<25}" + "".join(
            f"{order(a, b):>24.2f}" for a, b in zip(seen.T, truth.T)))


NAMES = {"Swedish-like": "Swedish-like", "hardly any safety net": "hardly any\nsafety net",
         "job guarantee": "job guarantee", "full basic income": "full basic income",
         "no sick pay": "no sick pay", "own word is enough": "own word\nis enough"}


def draw(z, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left", "axes.labelsize": 8,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    shades = LinearSegmentedColormap.from_list("red", ["#fdf6f2", "#e08a4f", "#8a2a05"])
    r = Results(z, 2)
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.8))
    for ax, letter, name in zip(axes[0], "ab", ("Swedish-like", "hardly any safety net")):
        table = r.coupling(name).per_month.copy()
        np.fill_diagonal(table, np.nan)
        ax.imshow(np.clip(table, 0, None), cmap=shades, vmin=0, vmax=1, aspect="auto")
        for (i, j), x in np.ndenumerate(table):
            if i != j:
                ax.text(j, i, f"{abs(x):.2f}" if abs(x) < 0.005 else f"{x:.2f}".replace("-", "−"),
                        ha="center", va="center", color="white" if x > 0.62 else "#222222")
        ax.set(xticks=range(5), yticks=range(5), xticklabels=AREAS, yticklabels=AREAS,
               xlabel="where it began")
        ax.tick_params(length=0)
        ax.spines[:].set_visible(False)
        ax.set_title(f"{letter}  {name[0].upper() + name[1:]}: months of trouble\n"
                     "in other areas, for each month where it began")
    axes[0, 0].set_ylabel("where it spreads to")

    ax = axes[1, 0]
    x = np.linspace(0.5, 11, 200)
    for total in (3, 6, 12, 24):
        ax.plot(x, total / x - 1, color="#cccccc", lw=0.8, zorder=0)
        at = {3: 2.42, 6: 3.2, 12: 5.0, 24: 10.3}[total]
        ax.text(at, total / at - 1, f"{total} in all", color="#6b6b6b", fontsize=7, ha="center",
                va="center", bbox={"fc": "white", "ec": "none", "pad": 1})
    beside = {"Swedish-like": (-6, 0, "right"), "hardly any safety net": (-6, 6, "right"),
              "job guarantee": (6, 5, "left"), "full basic income": (-6, 2, "right"),
              "no sick pay": (7, 2, "left"), "own word is enough": (7, 0, "left")}
    for name in sorted(r.names, key=lambda n: n in NAMES):
        c = r.coupling(name)
        ax.plot(c.own[0], c.spread[0], "o", ms=5, color="#c2410c" if name in NAMES else "#d6b8a8")
        if name in NAMES:
            dx, dy, ha = beside[name]
            ax.annotate(NAMES[name], (c.own[0], c.spread[0]), (dx, dy),
                        textcoords="offset points", ha=ha, va="center", fontsize=7.5)
    ax.set(xlim=(0, 11.2), ylim=(-0.12, 1.85), xlabel="months without paid work",
           ylabel="months elsewhere for each of them")
    ax.set_title("c  Two ways to protect someone who loses a job:\nmake it shorter, or stop it "
                 "from spreading")

    ax = axes[1, 1]
    ax.plot([-0.1, 2.2], [-0.1, 2.2], color="#cccccc", lw=0.8, zorder=0)
    kinds = (("survey", "interviews once a year", lambda n: r.coupling(n), "o", "#7c9cbf"),
             ("events", "a register for every month", lambda n: r.early(n), "D", "#1d4e79"))
    for what, label, right, mark, color in kinds:
        ax.plot([right(n).spread[0] for n in r.names], [r.seen(n, what)[0] for n in r.names], mark,
                ms=5, color=color, label=label)
    ax.set(xlim=(-0.1, 2.2), ylim=(-0.1, 2.2), xlabel="right answer (the same people twice)",
           ylabel="as seen from data on one society")
    ax.legend(frameon=False, loc="upper left", fontsize=7.5, handletextpad=0.2)
    ax.set_title("d  Can it be seen without an experiment?\nSpread after a lost job in ten "
                 "societies")
    fig.tight_layout(w_pad=2, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


def for_the_site(z, path):
    """The fingerprint of each society, for the atlas on the website"""
    r = Results(z, 2)

    def tidy(x, digits):
        return [None if np.isnan(k) else round(float(k), digits) + 0.0 for k in x]
    found = {}
    for name in r.names:
        c = r.coupling(name)
        found[name] = {"months": [tidy(row, 1) for row in c.table], "total": tidy(c.total, 1),
                       "spread": tidy(c.spread, 2), "half": tidy(r.half(name)[0], 0),
                       "poor": tidy(r.poor(name)[0], 2), "loops": round(c.loops, 2)}
    with open(path, "w") as f:
        json.dump(found, f)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--redraw", action="store_true")
    parser.add_argument("--jobs", type=int, default=2)
    a = parser.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v020_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v020_fingerprints.png")
    for_the_site(saved, "v020_atlas.json")
