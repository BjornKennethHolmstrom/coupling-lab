"""What happens when institutions see late? (v0.11)

    python3 seeing_late.py            all of it (about 35 min on 2 cores)
    python3 seeing_late.py --quick    a rough look
    python3 seeing_late.py --redraw   tables and figure from saved results

Those who decide never see the present, only what has been measured, counted and reported. We
look at two of them. Officials who set limits on what may be taken from nature, with surveys
that are old, only an average, or too hopeful. And a government that opens public jobs in a
long recession, after figures that are months or years old.

The predictions were written down before anything was run: see PREDICTIONS_v011.md.
"""
import argparse
import copy
import os

import numpy as np

import check
import paper_four_again
from calibrate import NATURE
from coupling import nature, shocks
from coupling.people import SEEKING
from coupling.world import World
from living_nature import fitting as nature_societies
from sick_pay import build, fitting as societies
from unpaid_care import in_parallel, run_for
from who_decides import RUNNING, middle

# ---- limits on nature ---------------------------------------------------------------------------
OLD = {"nature_rule": "officials", "limits_by": "quota", "limits_delay": 1,
       "limits_average": True}
HOPEFUL = {**OLD, "rosy": 0.05, "above_advice": 0.2}      # as much as in studies, see the log
LIMITS = {
    "no limits": {},
    "what is there now": {"nature_rule": "officials"},                       # as in v0.10
    "last year's survey": {**OLD, "limits_average": False},
    "... only an average": OLD,
    "... ten years old": {**OLD, "limits_delay": 10},
    "... hopeful, and set too high": HOPEFUL,
    "... and all of it is taken": {**HOPEFUL, "quota_filled": 1.0},
    "everything goes wrong": {**HOPEFUL, "limits_delay": 10, "rosy": 0.15, "above_advice": 0.4,
                              "quota_filled": 1.0},
    "neighbours, what is there now": {"nature_rule": "neighbours"},
    "neighbours, the same old average": {**OLD, "nature_rule": "neighbours"},
}
CLIMATE = {"as today": 0.0, "nature shrinks": 0.2}        # by a fifth in twenty years (Paper IV)
YEARS = 50
SEEN = ["waters", "forests", "places worn out", "goods", "secure", "in work", "tempted",
        "break the rules"]


def fifty_years(w, limits, shrinks):
    """One row per year, one column per name in SEEN."""
    w.s = w.s.with_changes(nature=True, nature_shrinks=shrinks, **limits)
    nature.start(w)
    years = np.zeros((YEARS, len(SEEN)))
    for year in range(YEARS):
        for _ in range(12):
            w.one_month()
            years[year] += [*w.alive.mean(axis=1), (w.alive < 0.2).mean(), w.output / w.n,
                            w.secure().mean(), w.employed.mean(), w.tempted.mean(),
                            (w.tempted & ~w.keeps_rules).mean()]
    return years / 12, max(w.books_error, w.goods_error)


def _nature(job):
    numbers, seed = job
    w = run_for(World(build(numbers), 1000, seed), 132)
    return zip(*(fifty_years(copy.deepcopy(w), limits, shrinks)
                 for shrinks in CLIMATE.values() for limits in LIMITS.values()))


# ---- public jobs in a long recession ------------------------------------------------------------
JOBS = {"jg_running": RUNNING}
DELAYS = [3, 12, 24, 36]                                   # months
REACTS = [0.25, 0.5, 1.0, 2.0]        # new jobs, each half year, for each person above the usual


def government(delay, reacts, **more):
    return {**JOBS, "public_jobs": "government", "gov_delay": delay, "gov_reacts": reacts, **more}


RIGHT = {**JOBS, "public_jobs": "automatic"}
SLOWLY = {**RIGHT, "right_closes": 36}
LESS = {"public_lock": 0.5}
ANSWERS = {
    "no recession": {},
    "nobody acts": {},
    "a right": RIGHT,
    "a right that closes slowly": SLOWLY,
    **{(d, g): government(d, g) for d in DELAYS for g in REACTS},
    "waits, then acts strongly": government(12, 2.0, gov_waits=0.05),
    # the same, if people in public jobs look half as much for ordinary ones
    "a right, search less": {**RIGHT, **LESS},
    "closes slowly, search less": {**SLOWLY, **LESS},
    "12 months late, 0.5, search less": government(12, 0.5, **LESS),
    "24 months late, 2, search less": government(24, 2.0, **LESS),
}
QUARTERS = 48                                              # twelve years
NOTED = ["in work", "public jobs", "secure", "unwell", "tax", "goods", "without any job"]


def recession(w, name):
    """One row per quarter, one column per name in NOTED."""
    w.s = w.s.with_changes(**ANSWERS[name])
    if name != "no recession":
        shocks.hit(w, "long recession", None)
    rows = np.zeros((QUARTERS, len(NOTED)))
    for quarter in range(QUARTERS):
        for _ in range(3):
            w.one_month()
            jobless = ~w.employed & ~w.in_jg & (w.path == SEEKING) & ~w.unwell
            rows[quarter] += [w.employed.mean(), w.in_jg.mean(), w.secure().mean(),
                              w.unwell.mean(), w.tax, w.output / w.n, jobless.mean()]
    return rows / 3, max(w.books_error, w.goods_error)


def _recession(job):
    numbers, seed = job              # count the unemployed in the same way before and after
    w = run_for(World(build(numbers, jg_for_unwell=False), 2000, seed), 132)
    return zip(*(recession(copy.deepcopy(w), name) for name in ANSWERS))


# ---- why did the late ones do better? Looked into afterwards ------------------------------------
OUT_FOR = [(0, 6), (6, 18), (18, 36), (36, 999)]           # months without a job


def look_closer(job):
    """How many are insecure, by how long they have been out of work, two and five years into a
    recession; and what a right to a job for everyone would do."""
    numbers, seed = job
    before = run_for(World(build(numbers, jg_for_unwell=False), 2000, seed), 132)
    w, counts = copy.deepcopy(before), []
    shocks.hit(w, "long recession", None)
    for month in range(1, 61):
        w.one_month()
        if month in (24, 60):
            jobless = ~w.employed & (w.path == SEEKING) & ~w.unwell
            for low, high in OUT_FOR:
                there = jobless & (w.jobless_months > low) & (w.jobless_months <= high)
                counts += [there.sum(), (there & ~w.secure()).sum()]
    before.s = before.s.with_changes(job_guarantee=True, **JOBS)
    shocks.hit(before, "long recession", None)
    secure = jobs = 0.0
    for _ in range(3 * QUARTERS):
        before.one_month()
        secure += before.secure().mean() / (3 * QUARTERS)
        jobs += 100 * before.in_jg.mean() / 12
    return counts + [secure, jobs]


SAVED = "v011_scores.npz"


def run_all(a):
    """Limits: only where we take more than nature can give. Recession: all societies."""
    most = 24 if a.quick else a.combinations
    places = [(x, i) for i, x in enumerate(nature_societies(most)) if x["nature_room"] < 1]
    years, wrong_1 = (np.array([list(x) for x in y])
                      for y in zip(*in_parallel(_nature, places, a.jobs)))
    crises = [(x, i) for i, x in enumerate(societies(most))]
    quarters, wrong_2 = (np.array([list(x) for x in y])
                         for y in zip(*in_parallel(_recession, crises, a.jobs)))
    closer = np.array(in_parallel(look_closer, crises[:60], a.jobs))
    years = years.reshape(len(places), len(CLIMATE), len(LIMITS), YEARS, len(SEEN))
    np.savez_compressed(
        SAVED, closer=closer, years=years.astype(np.float32), quarters=quarters.astype(np.float32),
        errors=[wrong_1.max(), wrong_2.max()], numbers=[[x[k] for k in NATURE] for x, _ in places])


# ---- tables and figure --------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.years, self.quarters = z["years"], z["quarters"]
        self.quick_nature = z["numbers"][:, NATURE.index("nature_quick")]

    def nature(self, climate, limits, what, first=YEARS - 10, last=YEARS):
        """Average over some years, one value per combination."""
        return self.years[:, list(CLIMATE).index(climate), list(LIMITS).index(limits),
                          first:last, SEEN.index(what)].mean(axis=1)

    def alive(self, climate, limits, *when):
        return (self.nature(climate, limits, "waters", *when)
                + self.nature(climate, limits, "forests", *when)) / 2

    def crisis(self, answer, what):
        """Quarter by quarter, one row per combination."""
        return self.quarters[:, list(ANSWERS).index(answer), :, NOTED.index(what)]

    def spared(self, answer, what="secure"):
        """How much of the harm the recession does is prevented, over twelve years?"""
        sign = 1 if what == "secure" else -1
        harm = (self.crisis("no recession", what) - self.crisis("nobody acts", what)) * sign
        helped = (self.crisis(answer, what) - self.crisis("nobody acts", what)) * sign
        return helped.mean(axis=1) / np.median(harm.mean(axis=1))

    def job_years(self, answer):
        """Years of public work per 100 people, over the twelve years."""
        return 100 * self.crisis(answer, "public jobs").mean(axis=1) * QUARTERS / 4

    def too_late(self, answer):
        """Share of the public work that comes after ordinary jobs have returned."""
        jobs = self.crisis(answer, "public jobs")
        normal = self.crisis("no recession", "in work") - self.crisis("nobody acts", "in work")
        over = np.median(normal, axis=0) < 0.02
        return jobs[:, over].sum(axis=1) / np.maximum(jobs.sum(axis=1), 1e-9)

    def waves(self, answer):
        """1 when public jobs rise once and fall once; more when they swing up and down."""
        jobs = np.pad(self.crisis(answer, "public jobs"), ((0, 0), (1, 1)))
        return np.abs(np.diff(jobs, axis=1)).sum(axis=1) / np.maximum(2 * jobs.max(axis=1), 1e-9)


def named(answer):
    return answer if isinstance(answer, str) else \
        f"{answer[0]:>2} months late, reacts {answer[1]:g}"


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.11: institutions that see late\n"
        f"Limits on nature: {len(r.years)} combinations where we take more than nature gives, "
        f"{YEARS} years.\nRecession: {len(r.quarters)} combinations that fit Sweden, "
        f"{QUARTERS // 4} years. Simulated. Medians, middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    out(f"  in these societies: books and goods balance to {z['errors'].max():.0e}")
    for climate in CLIMATE:
        out(f"\nLIMITS ON NATURE, {climate}. The last ten of the fifty years")
        out(f"  {'':<36}{'nature alive':<18}{'worn down':<11}{'worse than':<12}{'goods':<8}secure")
        out(f"  {'':<36}{'%':<18}{'':<11}{'no limits':<12}")
        for limits in LIMITS:
            alive = r.alive(climate, limits)
            worse = (alive < r.alive(climate, "no limits") - 0.01).mean()
            out(f"  {limits:<36}{middle(alive, 100, '{:.0f}'):<18}{(alive < 0.3).mean():<11.0%}"
                f"{worse:<12.0%}{np.median(r.nature(climate, limits, 'goods')):<8.2f}"
                f"{100 * np.median(r.nature(climate, limits, 'secure')):.1f}")
    out("  worn down: share of combinations with nature less than 30% alive")

    out("\nA LONG RECESSION. How much of the harm do public jobs prevent, over twelve years?")
    out(f"  {'':<34}{'insecurity':<21}{'ill health':<21}{'job-years':<11}{'per 10':<9}"
        f"{'too late':<10}waves")
    for answer in list(ANSWERS)[2:]:
        years = np.median(r.job_years(answer))
        secure = np.median(r.spared(answer))
        by_ten = f"{1000 * secure / years:.1f}" if years > 0 else "-"
        out(f"  {named(answer):<34}{middle(r.spared(answer), 100, '{:+.0f}'):<21}"
            f"{middle(r.spared(answer, 'unwell'), 100, '{:+.0f}'):<21}{years:<11.0f}"
            f"{by_ten:<9}{np.median(r.too_late(answer)):<10.0%}"
            f"{np.median(r.waves(answer)):.1f}")
    out("  insecurity, ill health: % of the harm prevented; job-years: public work per 100 people;"
        "\n  per 10: % of insecurity prevented by ten job-years; too late: share of the work done "
        "when ordinary\n  jobs are back; waves: 1 = up once and down once")
    out("\n  Insecure people, of a hundred, that public jobs prevent, by period")
    for answer in ("no recession", "a right", "a right that closes slowly", (3, 0.5), (12, 0.5),
                   (24, 0.5), "waits, then acts strongly"):
        fewer = 100 * (r.crisis(answer, "secure") - r.crisis("nobody acts", "secure"))
        out(f"    {named(answer) if answer != 'no recession' else 'if there were no recession':<30}"
            + "".join(f"year {a // 4 + 1}-{b // 4}: {np.median(fewer[:, a:b].mean(axis=1)):.1f}   "
                      for a, b in ((0, 12), (12, 24), (24, 48))))
    out("\n  Why do late ones prevent more? Insecure, % of those out of work for so many months")
    counts = z["closer"][:, :-2].sum(axis=0).reshape(2, len(OUT_FOR), 2)
    for year, row in zip((2, 5), counts):
        out(f"    after {year} years:  " + "   ".join(
            f"{low}-{high}: {100 * bad / everyone:.0f}" if high < 999 else
            f"more than {low}: {100 * bad / everyone:.0f}"
            for (low, high), (everyone, bad) in zip(OUT_FOR, row)))
    some = slice(0, len(z["closer"]))
    harm = r.crisis("no recession", "secure") - r.crisis("nobody acts", "secure")
    gain = z["closer"][:, -2] - r.crisis("nobody acts", "secure")[some].mean(axis=1)
    share = 100 * np.median(gain) / np.median(harm[some].mean(axis=1))
    out(f"    a right for everyone without a job, always: prevents {share:.0f}% with "
        f"{np.median(z['closer'][:, -1]):.0f} job-years")
    for what in ("in work", "public jobs", "secure", "without any job", "tax"):
        out(f"\n  {what}, % in year 1, 2 ... 12")
        for answer in ("no recession", "nobody acts", "a right", "a right that closes slowly",
                       (3, 0.5), (12, 0.5), (24, 0.5), (24, 2.0), "waits, then acts strongly"):
            yearly = np.median(r.crisis(answer, what), axis=0).reshape(-1, 4).mean(axis=1)
            out(f"    {named(answer):<28}" + "".join(f"{100 * y:>6.1f}" for y in yearly))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, orange, grey = "#257de0", "#b93c07", "#c98500", "#6b6b6b"
    r = Results(z)
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.4))

    def bars(ax, names, values, colors, width=0.66, shift=0.0, label=None):
        where = np.arange(len(names)) + shift
        ax.barh(where, values, width, color=colors, label=label)
        for y, v in zip(where, values):
            ax.text(v + 1.5, y, f"{v:.0f}", va="center", fontsize=7)
        ax.set(yticks=range(len(names)), yticklabels=names, xlim=(0, 115),
               xticks=range(0, 101, 25))
    ax = axes[0, 0]
    shown = {"no limits": "No limits", "last year's survey": "Last year's\nsurvey",
             "... ten years old": "Ten years old", "... hopeful, and set too high":
             "Average, hopeful,\nset too high", "everything goes wrong": "Everything\ngoes wrong"}
    for shift, climate, color, text in ((-0.19, "as today", blue, "Nature as today"),
                                        (0.19, "nature shrinks", orange, "Nature slowly shrinks")):
        bars(ax, list(shown.values()), [100 * (r.alive(climate, x) < 0.3).mean() for x in shown],
             color, 0.36, shift, text)
    ax.invert_yaxis()
    ax.legend(frameon=False, fontsize=7, loc="lower center", bbox_to_anchor=(0.45, -0.38), ncol=2)
    ax.set(xlabel="% of the versions of the model")
    ax.set_title("a  Risk that nature is worn down")
    ax = axes[0, 1]
    same, late = {"share": paper_four_again.SAME}, {"delay": 12, "every": 12}
    cases = {"The state,\nas in the paper": ("state", {}, red),
             "... may take as much\nas the community": ("state", same, blue),
             "... and is\na year late": ("state", {**same, **late}, orange),
             "The community,\nas in the paper": ("community", {}, blue),
             "... may take as much\nas the state": ("community", {"share": 0.3}, red)}
    bars(ax, list(cases), [100 * paper_four_again.average(regime, **more)[1]
                           for regime, more, _ in cases.values()],
         [color for *_, color in cases.values()])
    ax.invert_yaxis()
    ax.set(xlabel="% of the months")
    ax.set_title("b  Collapse in Paper IV's own model")

    year = (np.arange(QUARTERS) + 0.5) / 4
    lines = {"no recession": ("No recession", grey, ":"), "nobody acts": ("Nobody acts", red, "-"),
             "a right": ("A right to a public job", blue, "-"),
             "a right that closes slowly": ("... that closes slowly", blue, "--"),
             (24, 0.5): ("Government, two years late", orange, "-")}
    for ax, what in ((axes[1, 0], "without any job"), (axes[1, 1], "secure")):
        for answer, (text, color, style) in lines.items():
            y = 100 * np.median(r.crisis(answer, what), axis=0)
            ax.plot(year, 100 - y if what == "secure" else y, color=color, ls=style, lw=1.7,
                    label=text)
        ax.set(xlabel="years after the recession began", ylabel="% of people", xlim=(0, 12),
               xticks=range(0, 13, 2))
    axes[1, 0].set(ylim=(0, 18))
    axes[1, 1].set(ylim=(0, 10.5))
    axes[1, 0].set_title("c  Without any job")
    axes[1, 1].set_title("d  Insecure")
    axes[1, 1].legend(frameon=False, fontsize=7, loc="lower left")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=200)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v011_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
        both()
        paper_four_again.report(both)
    draw(saved, "v011_seeing_late.png")
