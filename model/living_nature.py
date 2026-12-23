"""Which rules keep both people and nature well, over fifty years? (v0.10)

    python3 living_nature.py                 all of it (about 55 min on 2 cores)
    python3 living_nature.py --quick         a rough look
    python3 living_nature.py --keep-numbers  no new search for numbers that fit
    python3 living_nature.py --redraw        tables and figure from saved results

Until now, nature in the model was only a number for how much we use. Here it is alive: it can
be used up, and it can recover. We first let nature meet its users without a society around it,
and keep the numbers that agree with real fisheries and forests. Then four societies live with
it for fifty years, with and without limits on what may be taken.
"""
import argparse
import copy
import csv
import os
from types import SimpleNamespace

import numpy as np

import check
from calibrate import NATURE, fits
from care_currency import BASIC
from coupling import nature
from coupling.settings import Settings
from coupling.world import World
from run import rank_correlation
from sick_pay import SOCIETIES as SICK, build, fitting as society_numbers
from unpaid_care import in_parallel, run_for
from who_decides import JOBS, middle

FITTING = "nature_numbers.csv"
RANGES = {"nature_now": (0.35, 0.65), "nature_room": (0.6, 1.6), "nature_quick": (0.1, 0.5),
          "nature_slow": (0.02, 0.08), "nature_tips": (0.0, 0.4), "nature_reach": (1.2, 3.5),
          "nature_work": (0.02, 0.12), "nature_need": (0.4, 0.9), "swap_work": (0.0, 0.4),
          "thrift": (0.0, 0.02), "weather": (0.0, 0.4), "misjudge": (0.0, 0.4),
          "official_watch": (0.2, 0.9), "neighbour_watch": (0.1, 0.9), "need_breaks": (0.0, 1.0)}

# what the numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "fish left without strong rules": (0.50, 0.30, 0.70,
        "compared with well-managed waters (Hilborn et al. 2020)"),
    "... and how hard they are fished": (3.0, 2.0, 4.5, "times as hard (the same)"),
    "stocks in trouble by 2050": (0.88, 0.70, 1.0,
        "share too small to give much, if nothing changes; 53% were in 2016 (Costello et al. "
        "2016)"),
    "years to recover": (10, 4, 16, "for the median fish stock, with strong rules (the same)"),
    "forest loss avoided": (0.37, 0.20, 0.55,
        "where neighbours manage it, Nepal 2000-2012 (Oldekop et al. 2019)"),
    "... less so where many are poor": (None, 0.05, 1.0,
        "difference; the study gives the direction only, the limits are ours (the same)"),
}


# ---- nature and its users, without a society around them -----------------------------------------
def alone(numbers, seed, rule, pressure, now, years, poor=0.1, regions=60, **more):
    """`pressure`: how much people want, compared with what nature can give at its best."""
    people = 20 * regions
    s = Settings(nature=True, nature_rule=rule, **{
        **numbers, "thrift": 0.0, "nature_room": 1 / pressure, "nature_now": now, **more})
    w = SimpleNamespace(
        s=s, seed=seed, month=0, n=people, n_regions=regions, region=np.arange(people) // 20,
        region_size=np.full(regions, 20.0), auto_prices=1.0, price=1.0,
        output=nature.TODAY * people,
        was_secure=np.random.default_rng(seed).random(people) >= poor)
    nature.start(w)
    history = [w.alive]
    for _ in range(12 * years):
        w.month += 1
        nature.month(w)
        nature.take(w, nature.TODAY * people)
        history.append(w.alive)
    return w, np.array(history)


def look_at_nature(job):
    """The same questions as in the studies. Waters are kind 0 and forests kind 1."""
    numbers, seed = job
    strong = {"official_watch": 0.9}
    free, free_past = alone(numbers, seed, "none", 1.5, 0.55, 25)
    kept, kept_past = alone(numbers, seed, "officials", 1.5, 0.55, 25, **strong)

    def how_hard(w, past):
        return np.median(w.taken[0] / (past[-1][0] * w.nature_size[0]))
    seen = [free_past[-1][0].mean() / kept_past[-1][0].mean(),
            how_hard(free, free_past) / how_hard(kept, kept_past)]
    # today's fisheries: 0.39 alive (0.78 of the best level), fished 1.5 times too hard
    _, usual = alone(numbers, seed, "none", 1.17, 0.39, 34)
    seen.append((usual[-1][0] < 0.4).mean())
    _, reform = alone(numbers, seed, "officials", 1.17, 0.39, 34, **strong)
    low, well = reform[0][0] < 0.4, reform[:, 0] >= 0.4
    seen.append(np.median(np.where(well.any(0), well.argmax(0), 999)[low]) / 12)

    def loss(past):
        return (past[0][1] - past[-1][1]).mean()
    saved = {}
    for poor in (0.1, 0.3, 0.7):
        _, before = alone(numbers, seed, "none", 1.5, 0.55, 12, poor)
        w, past = alone(numbers, seed, "neighbours", 1.5, 0.55, 12, poor)
        saved[poor] = 1 - loss(past) / loss(before)
        if poor == 0.3:                                  # do groups that cooperate do better?
            slope = np.polyfit(w.cooperators, past[-1].mean(axis=0), 1)[0]
            better = slope * w.cooperators.mean() / past[-1].mean()
    return dict(zip(EVIDENCE, [*seen, saved[0.3], saved[0.1] - saved[0.7]])), better


def search(jobs, tries, want=200):
    r = np.random.default_rng(100)
    work = [({k: r.uniform(*limits) for k, limits in RANGES.items()}, i) for i in range(tries)]
    found = in_parallel(look_at_nature, work, jobs, 8)
    good = [i for i, (f, _) in enumerate(found) if all(fits(f, EVIDENCE).values())]
    print(f"{len(good)} of {tries} combinations fit fisheries and forests")
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(NATURE + ["= " + k for k in EVIDENCE] + ["= cooperation"])
        for i in good[:want]:
            out.writerow([f"{work[i][0][k]:.5g}" for k in NATURE]
                         + [f"{found[i][0][k]:.4f}" for k in EVIDENCE] + [f"{found[i][1]:.4f}"])


def nature_rows(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        return [{k: float(v) for k, v in row.items()} for row in list(csv.DictReader(f))[:most]]


def fitting(most):
    """A society that fits Sweden, paired with a nature that fits fisheries and forests."""
    nature_numbers = [{k: row[k] for k in NATURE} for row in nature_rows(most)]
    return [{**a, **b} for a, b in zip(society_numbers(most), nature_numbers)]


# ---- fifty years ---------------------------------------------------------------------------------
SOCIETIES = {
    "Swedish-like": {},
    "hardly any safety net": SICK["... and hardly any safety net"],
    "job guarantee": JOBS,
    "basic income": {**BASIC, "guarantee": 0.95},
}
LIMITS = {"no limits": "none", "officials": "officials", "neighbours": "neighbours",
          "both": "both", "both, 25 years late": "none", "late, but gently": "none"}
YEARS, LATE = 50, 25
PEOPLE = 1000
NOTES = ["waters", "forests", "worn out", "goods", "secure", "unwell", "in work", "tempted",
         "break the rules", "cost of goods"]


def fifty_years(w, limits):
    """One row per year, one column per name in NOTES."""
    w.s = w.s.with_changes(nature=True, nature_rule=LIMITS[limits])
    nature.start(w)
    years = np.zeros((YEARS, len(NOTES)))
    for year in range(YEARS):
        if "late" in limits and year == LATE:
            w.s = w.s.with_changes(nature_rule="both", gentle_limits="gently" in limits)
        for _ in range(12):
            w.one_month()
            years[year] += [*w.alive.mean(axis=1), (w.alive < 0.2).mean(), w.output / w.n,
                            w.secure().mean(), w.unwell.mean(), (w.employed | w.in_jg).mean(),
                            w.tempted.mean(), (w.tempted & ~w.keeps_rules).mean(), w.goods_cost]
    return years / 12, [w.books_error, w.goods_error]


def _one(job):
    """One society, one combination: eleven calm years, then fifty with each kind of limits."""
    name, numbers, seed = job
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), 132)
    return tuple(zip(*(fifty_years(copy.deepcopy(w), limits) for limits in LIMITS)))


SAVED = "v010_scores.npz"


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs, a.tries)
    sets = fitting(12 if a.quick else a.combinations)
    found = in_parallel(_one, [(name, numbers, i) for i, numbers in enumerate(sets)
                               for name in SOCIETIES], a.jobs, 1)
    years, errors = (np.array(x).reshape(len(sets), len(SOCIETIES), *np.shape(x[0]))
                     for x in zip(*found))
    np.savez_compressed(SAVED, years=years.astype(np.float32), errors=errors,
                        numbers=[[s[k] for k in NATURE] for s in sets])


# ---- tables and figure ---------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name. `room` is what nature can give at its best, compared
    with what is taken at the start."""
    def __init__(self, z):
        self.z = z
        self.room = z["numbers"][:, NATURE.index("nature_room")]

    def of(self, society, limits, what, first=YEARS - 10, last=YEARS):
        """Average over some years, one value per combination."""
        return self.year_by_year(society, limits, what)[:, first:last].mean(axis=1)

    def year_by_year(self, society, limits, what):
        return self.z["years"][:, list(SOCIETIES).index(society), list(LIMITS).index(limits), :,
                               NOTES.index(what)]

    def security_lost(self, society, limits):
        """Are ten people in a hundred fewer secure than if both had set limits at once?"""
        return (self.of(society, "both", "secure") - self.of(society, limits, "secure")) > 0.10

    def goods_lost(self, society, limits):
        """Are there more than ten percent less goods than in the first ten years?"""
        return self.of(society, limits, "goods") < 0.9 * self.of(society, limits, "goods", 0, 10)

    def broken(self, society, limits):
        """Of those who are tempted, how many take more than the rules allow?"""
        return self.of(society, limits, "break the rules", 0) \
            / np.maximum(self.of(society, limits, "tempted", 0), 1e-9)

    def nature(self, society, limits, *when):
        return (self.of(society, limits, "waters", *when)
                + self.of(society, limits, "forests", *when)) / 2


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.10: living nature, fifty years\n"
        f"{len(r.room)} combinations of numbers: societies that fit Sweden, paired with a nature "
        f"that fits real\nfisheries and forests; {PEOPLE} people. Simulated. Medians, with the "
        "middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = z["errors"].max(axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    out("\nDOES THIS NATURE RESEMBLE REAL ONES? Nature and its users alone")
    rows = nature_rows(len(r.room))
    for name, (found, low, high, source) in EVIDENCE.items():
        ours = middle(np.array([x["= " + name] for x in rows]), 1, "{:.2f}")
        out(f"  {name:<34}{ours:<24}found "
            f"{'-' if found is None else f'{found:g}'} (we accept {low:g} to {high:g})\n"
            f"  {'':<34}{source}")
    ours = middle(np.array([x["= cooperation"] for x in rows]), 1, "{:.2f}")
    out(f"  not fitted: 1% more people who cooperate if others do gives {ours}% more alive nature"
        "\n  after 12 years. Found among forest groups in Ethiopia: 0.27% more young trees "
        "(Rustagi et al. 2010)")

    tight, roomy = r.room < 1, r.room >= 1
    for title, among in (("NATURE GIVES LESS THAN WE TAKE", tight),
                         ("NATURE GIVES ENOUGH", roomy)):
        out(f"\n{title}: {among.sum()} combinations. The last ten of the fifty years")
        out(f"  {'':<25}{'nature alive':<16}{'worn down':<12}{'goods':<22}{'less goods':<12}"
            f"{'secure':<22}insecure")
        for society in SOCIETIES:
            out(f"  {society}")
            for limits in LIMITS if among is tight else ("no limits", "both"):
                def cell(what, *form):
                    return middle(r.of(society, limits, what)[among], *form)
                alive = middle(r.nature(society, limits)[among], 100, "{:.0f}")
                worn = (r.nature(society, limits)[among] < 0.3).mean()
                out(f"    {limits:<21}{alive:<18}{worn:<10.0%}{cell('goods', 1, '{:.2f}'):<24}"
                    f"{r.goods_lost(society, limits)[among].mean():<10.0%}"
                    f"{cell('secure', 100, '{:.1f}'):<24}"
                    f"{r.security_lost(society, limits)[among].mean():.0%}")
    out("  nature alive: average of waters and forests, %; goods: months of basic need, per person "
        "and month;\n  secure: % of people. Shares of the combinations: worn down = nature below "
        "30% alive; less goods = more\n  than 10% less than in the first ten years; insecure = 10 "
        "in 100 fewer are secure than with both from the start")

    out("\nHOW MUCH MORE WE TAKE THAN NATURE GIVES. Swedish-like, no limits, last ten years")
    for low, high in ((0.6, 0.8), (0.8, 1.0), (1.0, 1.3), (1.3, 1.6)):
        there = (r.room >= low) & (r.room < high)
        alive = r.nature("Swedish-like", "no limits")[there]
        out(f"  nature can give {low:.0%} to {high:.0%} of what we take: {there.sum():>3} "
            f"combinations, nature {middle(alive, 100, '{:.0f}')} alive, "
            f"worn down in {(alive < 0.3).mean():.0%}")

    out("\nWHAT DO LIMITS COST, AND WHEN DO THEY PAY? Swedish-like, goods compared with no limits")
    for title, among in (("less than we take", tight), ("enough", roomy)):
        for limits in list(LIMITS)[1:]:
            change = (r.year_by_year("Swedish-like", limits, "goods")[among]
                      / r.year_by_year("Swedish-like", "no limits", "goods")[among] - 1)
            out(f"  {title:<19}{limits:<25}" + "".join(
                f"{f'year {a + 1}-{a + 10}':>14} {np.median(change[:, a:a + 10].mean(1)):+.1%}"
                for a in range(0, YEARS, 10)))

    out("\nDOES THE SAFETY NET MATTER FOR NATURE? Nature alive in the last ten years, change from "
        "Swedish-like, points")
    for limits in ("no limits", "officials", "neighbours", "both"):
        for society in list(SOCIETIES)[1:]:
            gap = r.nature(society, limits) - r.nature("Swedish-like", limits)
            used = r.of(society, limits, "goods") / r.of("Swedish-like", limits, "goods") - 1
            out(f"  {limits:<14}{society:<25}{middle(gap[tight], 100, '{:+.1f}'):>24}   "
                f"goods {np.median(used[tight]):+.0%}")
    out("  Of those who would like to take more than the rules allow, how many do? All fifty years")
    for society in SOCIETIES:
        out(f"    {society:<25}" + "".join(
            f"{limits} {middle(r.broken(society, limits)[tight], 100, '{:.0f}')}%   "
            for limits in ("officials", "neighbours", "both")))

    out("\nWHICH NUMBERS MATTER MOST? Rank correlation with nature alive after fifty years")
    for limits in ("no limits", "neighbours", "both"):
        link = [rank_correlation(z["numbers"][:, i], r.nature("Swedish-like", limits))
                for i in range(len(NATURE))]
        top = np.argsort(-np.abs(link))[:5]
        out(f"  {limits:<14}" + ", ".join(f"{NATURE[i]} {link[i]:+.2f}" for i in top))


def draw(z, path):
    """The figure for the site: only combinations where nature gives less than we take."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, orange, grey = "#257de0", "#b93c07", "#c98500", "#6b6b6b"
    r = Results(z)
    tight, home = r.room < 1, "Swedish-like"
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.2))
    year = np.arange(1, YEARS + 1)

    def alive(limits):
        return 50 * (r.year_by_year(home, limits, "waters")
                     + r.year_by_year(home, limits, "forests"))[tight]

    def line(ax, y, text, color, style="-", shift=0.0):
        ax.plot(year, y, color=color, ls=style, lw=1.8)
        ax.text(YEARS + 1, y[-1] + shift, text, color=color, va="center", fontsize=7)
    ax = axes[0, 0]
    for limits, text, color in (("both", "Limits\nat once", blue), ("no limits", "No limits", red)):
        line(ax, np.median(alive(limits), axis=0), text, color)
        low, high = np.quantile(alive(limits), [0.25, 0.75], axis=0)
        ax.fill_between(year, low, high, color=color, alpha=0.13, lw=0)
    ax.set(ylabel="% (100 = untouched)", ylim=(0, 80))
    ax.set_title("a  How alive nature is")
    ax = axes[0, 1]
    for limits, text, color, style, shift in (
            ("no limits", "No limits", red, "-", 0),
            ("late, but gently", "25 years late", grey, ":", 0),
            ("neighbours", "Neighbours\nalone", orange, "--", 1.5),
            ("both", "Limits at once", blue, "-", -1.5)):
        line(ax, 100 * (alive(limits) < 30).mean(axis=0), text, color, style, shift)
    ax.set(ylabel="% of the versions of the model", ylim=(-1, 40))
    ax.set_title("b  Risk that nature is worn down")
    for ax in axes[0]:
        ax.set(xlabel="years", xlim=(0, YEARS), xticks=range(0, YEARS + 1, 10))

    ax = axes[1, 0]
    names = ["Swedish-\nstyle rules", "Hardly any\nsafety net", "Job\nguarantee", "Basic\nincome"]
    for shift, limits, text, color in ((-0.2, "no limits", "No limits", red),
                                       (0.2, "both", "Limits at once", blue)):
        for i, society in enumerate(SOCIETIES):
            value = 100 * np.median(r.nature(society, limits)[tight])
            ax.bar(i + shift, value, 0.36, color=color, label=text if i == 0 else None)
            ax.text(i + shift, value + 1, f"{value:.0f}", ha="center", va="bottom", fontsize=7)
    ax.set(xticks=range(4), xticklabels=names, ylabel="% (100 = untouched)", ylim=(0, 95))
    ax.legend(frameon=False, fontsize=7, loc="upper left", ncol=2)
    ax.set_title("c  Nature after 50 years, by society")
    ax = axes[1, 1]
    for i, (limits, color) in enumerate({"no limits": red, "both": blue,
                                         "both, 25 years late": grey,
                                         "late, but gently": grey}.items()):
        value = 100 * r.security_lost(home, limits)[tight].mean()
        ax.bar(i, value, 0.6, color=color)
        ax.text(i, value + 0.3, f"{value:.0f}", ha="center", va="bottom", fontsize=7)
    ax.tick_params(axis="x", labelsize=6.8)
    ax.set(xticks=range(4), ylabel="% of the versions of the model", ylim=(0, 19),
           yticks=range(0, 16, 5),
           xticklabels=["No\nlimits", "Limits\nat once", "Strict,\n25 years\nlate",
                        "Gentle,\n25 years\nlate"])
    ax.set_title("d  Risk that far fewer people are secure")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=3, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=200)
    p.add_argument("--tries", type=int, default=4200)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use nature_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v010_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v010_nature.png")
