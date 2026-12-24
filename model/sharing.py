"""A share for everyone: mixed ownership, a base income that is filled up, and both. (v0.15)

    python3 sharing.py            all of it (about an hour on 2 cores)
    python3 sharing.py --quick    a rough look
    python3 sharing.py --redraw   tables and figure from saved results

In v0.14 companies owned by those who work there kept jobs in a slump but left out those without
one, and companies owned by all did the opposite. Here each company has both kinds of owners.

And a basic income has so far come on top of insurance and sick pay, or been so large that prices
ran away in some of the versions. Here a smaller one comes first, and other support only fills it
up. That is close to the first and third layers of the Adaptive Universal Basic Income (AUBI) in
the Global Governance Frameworks: a base for everyone, and more for those who need more. Last, what
everyone owns pays part of the base. Numbers and slumps are those of slumps.py, unchanged.
"""
import argparse
import os

import numpy as np

import check
import slumps
from coupling import shocks
from coupling.measure import public_money
from coupling.world import World
from slumps import ALL, BARE, BOTH, FULL, JOBS, PEOPLE, SLUMPS, SWEDISH, WORKERS
from unpaid_care import in_parallel, run_for
from who_decides import middle

ON_TOP = {**FULL, "guarantee": 0.60}                 # the smaller basic income of v0.14.1
FILLED = {**ON_TOP, "guarantee_first": True, "benefit": 0.95, "benefit_in_work": True,
          "savings_limit": 1.0, "benefit_paperwork": 0.3}
SEEKING = {"must_search": True, "exempt_unwell": True, "savings_limit": 0.2, "benefit_wait": 1,
           "benefit_paperwork": 0.6}                 # today's conditions for what fills it up
MIXED = {"company_owners": "mixed", "workers_part": 0.5, "all_part": 0.5}
THIRDS = {**MIXED, "workers_part": 1 / 3, "all_part": 1 / 3}
TOGETHER = {**FILLED, **MIXED, "fund_pays": True}
SOCIETIES = {
    "Swedish-like": {},
    "60% on top": ON_TOP,
    "60%, filled up": FILLED,
    "... if one looks for work": {**FILLED, **SEEKING},
    "... and care is paid": {**FILLED, "care_bonus": 0.5},
    "full basic income": FULL,
    "owned by workers": WORKERS,
    "owned by all": ALL,
    "mixed": MIXED,
    "mixed, workers decide": {**MIXED, "workers_say": "full"},
    "mixed, a few own a third": THIRDS,
    "together": TOGETHER,
    "together, all own all": {**FILLED, **ALL, "fund_pays": True},
    "job guarantee": JOBS,
    "together, job guarantee": {**TOGETHER, **JOBS},
    "hardly any safety net": BARE,
    "... but mixed": {**BARE, **MIXED},
    "... but 60%, filled up": {**BARE, **FILLED},
    "... but together": {**BARE, **TOGETHER},
}
RUNS = [(name, purse) for purse in BOTH for name in SOCIETIES]
SEEN = slumps.SEEN + ["asks for help", "public money"]
YEARS, LATE = 100, 50

FACING = [(name, purse) for purse in BOTH for name in (
    "Swedish-like", "60% on top", "60%, filled up", "owned by workers", "owned by all", "mixed",
    "mixed, workers decide", "together", "job guarantee", "together, job guarantee")]
MEETS = ["secure", "in work", "hours", "sold", "enforced", "public debt", "tax", "poor left"]
BEFORE, AFTER = 50, 10

SIZES = [0.2, 0.4, 0.6, 0.8, 0.95, 1.1]              # of the base, share of basic needs
KINDS = {"on top": ON_TOP, "filled up": FILLED, "filled up, shared": TOGETHER}
SWEEP_YEARS, SWEEP_LATE = 70, 30
SAVED = "v015_scores.npz"


def build(numbers, purse, name, **more):
    return slumps.build(numbers, purse, **{**SOCIETIES[name], **more})


def now(w):
    return slumps.now(w) + [w.on_benefit.mean(), public_money(w) / w.n]


def year(w):
    return np.nanmean([(w.one_month(), now(w))[1] for _ in range(12)], axis=0)


def one(job):
    """One society, one combination of numbers, 100 years. One row per year."""
    (name, purse), numbers, seed = job
    w = World(build(numbers, purse, name), PEOPLE, seed)
    return np.array([year(w) for _ in range(YEARS)]), [w.books_error, w.goods_error, w.money_error]


def slump(job):
    """A society in two kinds of slumps, each compared with a twin that was spared."""
    (name, purse), numbers, seed = job
    spared = run_for(World(build(numbers, purse, name), PEOPLE, seed), 12 * BEFORE)
    hit = []
    for size, months in SLUMPS.values():
        w = slumps.copy.deepcopy(spared)
        w.s = w.s.with_changes(slump_size=size * w.s.slump_size)
        shocks.hit(w, "slump", None)
        w.slump_months = w.slump_length = months
        hit.append(w)
    k = [SEEN.index(x) for x in MEETS]
    rows = []
    for _ in range(AFTER):
        usual = year(spared)[k]
        rows.append([year(w)[k] - usual for w in hit] + [usual])
    return np.array(rows)


def larger(job):
    """How large can the base be? Averages over the last years."""
    kind, size, numbers, seed = job
    w = World(slumps.build(numbers, SWEDISH, **{**KINDS[kind], "guarantee": size}), PEOPLE, seed)
    return np.nanmean([year(w) for _ in range(SWEEP_YEARS)][-SWEEP_LATE:], axis=0)


def run_all(a):
    sets, _ = slumps.fitting(2 if a.quick else a.combinations)
    lived = in_parallel(one, [(run, x, i) for i, x in enumerate(sets) for run in RUNS], a.jobs)
    years, errors = (np.array(x).reshape(len(sets), len(RUNS), *np.shape(x[0]))
                     for x in zip(*lived))
    met = np.array(in_parallel(slump, [(m, x, i) for i, x in enumerate(sets) for m in FACING],
                               a.jobs)).reshape(len(sets), len(FACING), AFTER, len(SLUMPS) + 1, -1)
    sweep = np.array(in_parallel(larger, [(kind, size, x, i) for i, x in enumerate(sets)
                                          for kind in KINDS for size in SIZES], a.jobs))
    np.savez_compressed(SAVED, years=years, errors=errors, met=met,
                        sweep=sweep.reshape(len(sets), len(KINDS), len(SIZES), -1))


def stands(secure, inflation):
    """The same line as before: more than 60 of 100 secure, and prices up less than 10% a year."""
    return (secure > 0.6) & (inflation < 0.1)


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.count = {k: z[k] for k in z.files}, len(z["years"])

    def of(self, name, what, purse=SWEDISH):
        x = self.z["years"][:, RUNS.index((name, purse)), YEARS - LATE:, SEEN.index(what)]
        return np.nanmean(x, axis=1)

    def holds(self, name, purse=SWEDISH):
        return stands(self.of(name, "secure", purse), self.of(name, "inflation", purse))

    def met(self, name, purse, size, what):
        """The change in a slump, per combination and year."""
        return self.z["met"][:, FACING.index((name, purse)), :, list(SLUMPS).index(size),
                             MEETS.index(what)]

    def lost(self, name, purse, size, what="in work", years=AFTER):
        """Years of work lost per 100 people."""
        return -100 * self.met(name, purse, size, what)[:, :years].sum(axis=1)

    def sizes(self, kind, what):
        """combinations x sizes"""
        return self.z["sweep"][:, list(KINDS).index(kind), :, SEEN.index(what)]


SHOWN = [("secure", "secure", 100, ".1f"), ("tenants secure", "tenants", 100, ".1f"),
         ("poor left", "poorest", 1, ".2f"), ("asks for help", "asks", 100, ".1f"),
         ("unwell", "unwell", 100, ".1f"), ("in work", "in work", 100, ".0f"),
         ("sold", "sold", 1, ".2f"), ("richest tenth", "top 10%", 100, ".0f"),
         ("enforced", "enforced", 100, ".1f"), ("tax", "tax", 100, ".0f"),
         ("public money", "public", 1, ".2f"), ("dear loans", "interest", 100, ".1f"),
         ("inflation", "prices", 100, ".1f"), ("profit each", "profit", 1, ".2f"),
         ("machines", "machines", 1, ".2f")]
PAIRS = [("60%, filled up", "Swedish-like"), ("60% on top", "Swedish-like"),
         ("60%, filled up", "60% on top"), ("... if one looks for work", "60%, filled up"),
         ("... and care is paid", "60%, filled up"), ("mixed", "Swedish-like"),
         ("mixed", "owned by workers"), ("mixed", "owned by all"),
         ("mixed, workers decide", "mixed"), ("mixed, a few own a third", "Swedish-like"),
         ("together", "Swedish-like"), ("together", "60%, filled up"), ("together", "mixed"),
         ("together, all own all", "together"), ("together, job guarantee", "together"),
         ("together, job guarantee", "job guarantee"),
         ("... but mixed", "hardly any safety net"),
         ("... but 60%, filled up", "hardly any safety net"),
         ("... but together", "... but 60%, filled up")]


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.15: a share for everyone\n"
        f"{r.count} combinations of numbers with homes, companies and slumps as in Sweden; "
        f"{PEOPLE} people.\nSimulated. Medians, with the middle 90% in brackets.\n\nCHECKS")
    for line in checks:
        out(line)
    books, goods, money = r.z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    for purse in BOTH:
        out(f"\n100 YEARS, {purse}; the last {LATE} years")
        out(f"  {'':<28}" + "".join(f"{head:>9}" for _, head, _, _ in SHOWN) + "  falls apart")
        for name in SOCIETIES:
            ok = r.holds(name, purse)
            cells = [format(np.median(r.of(name, k, purse)[ok]) * scale, form) if ok.any() else "-"
                     for k, _, scale, form in SHOWN]
            out(f"  {name:<28}" + "".join(f"{x:>9}" for x in cells)
                + f"{(~ok).sum():>8} of {r.count}")
    out("  poorest: what the poorest fifth of tenants have left after housing, months of need; "
        "asks: share who get\n  social assistance, or have their base filled up (not "
        "insurance or sick pay); tax: on work, only for what the model pays;\n  public: support, "
        "guaranteed jobs and care, months of need per person; interest above the usual;\n  profit "
        "per person a month, after tax. Only combinations where the society holds together")

    heads = ["secure", "poor left", "asks for help", "in work", "sold", "richest tenth",
             "enforced", "tax"]
    out("\nTHE DIFFERENCE IT MAKES, in the same combination, and in how many it is more")
    for purse in BOTH:
        out(f"  {purse:<52}" + "".join(f"{h:>30}" for h in heads))
        for name, base in PAIRS:
            ok = r.holds(name, purse) & r.holds(base, purse)
            cells = []
            for h in heads:
                gap = (r.of(name, h, purse) - r.of(base, h, purse))[ok]
                scale, form = (1, "{:+.2f}") if h in ("poor left", "sold") else (100, "{:+.1f}")
                cells.append(f"{middle(gap, scale, form)} {(gap > 0).sum():>2}")
            out(f"  {name + ' / ' + base:<52}" + "".join(f"{x:>30}" for x in cells)
                + f"   of {ok.sum()}")

    for size in SLUMPS:
        out(f"\nA SLUMP {size.upper()}, compared with a twin that was spared")
        out(f"  {'':<42}{'in work, worst year':>24}{'work lost, 5 years':>24}{'10 years':>24}"
            f"{'hours lost, 10 years':>26}{'secure, worst year':>24}{'... than today':>24}")
        for name, purse in FACING:
            gap = r.lost(name, purse, size) - r.lost("Swedish-like", purse, size)
            out(f"  {name + ', ' + purse:<42}"
                f"{middle(r.met(name, purse, size, 'in work').min(axis=1), 100):>24}"
                f"{middle(r.lost(name, purse, size, years=5), 1, '{:+.1f}'):>24}"
                f"{middle(r.lost(name, purse, size), 1, '{:+.1f}'):>24}"
                f"{middle(r.lost(name, purse, size, 'hours'), 1, '{:+.1f}'):>26}"
                f"{middle(r.met(name, purse, size, 'secure').min(axis=1), 100):>24}"
                f"{np.median(gap):>+12.1f}, less in {(gap < 0).sum():>2}")
    out("  work lost: years of work per 100 people; ... than today: compared with the Swedish-like "
        "society, 10 years")

    out(f"\nHOW LARGE CAN THE BASE BE? {SWEEP_YEARS} years, by budget; the last {SWEEP_LATE}")
    out(f"  {'':<34}" + "".join(f"{size:>8.0%}" for size in SIZES))
    for kind in KINDS:
        ok = stands(r.sizes(kind, "secure"), r.sizes(kind, "inflation"))
        out(f"  {kind + ': falls apart, of ' + str(r.count):<34}"
            + "".join(f"{x:>8}" for x in (~ok).sum(axis=0)))
        for what, scale, form in (("secure", 100, ".1f"), ("asks for help", 100, ".1f"),
                                  ("in work", 100, ".0f"), ("tax", 100, ".0f"),
                                  ("poor left", 1, ".2f")):
            x = np.where(ok, r.sizes(kind, what), np.nan)
            out(f"  {'    ' + what:<34}" + "".join(
                f"{format(scale * np.nanmedian(x[:, i]), form) if ok[:, i].any() else '-':>8}"
                for i in range(len(SIZES))))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, grey = "#257de0", "#b93c07", "#6b6b6b"
    r = Results(z)
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.6))

    shown = {"Swedish-like": "Swedish-style rules", "60% on top": "60% base, on top",
             "60%, filled up": "60% base, filled up", "mixed": "Companies shared",
             "together": "Both", "together, job guarantee": "Both, and a\njob guarantee",
             "hardly any safety net": "Hardly any safety net",
             "... but 60%, filled up": "... with 60% base,\nfilled up"}

    def dots(ax, what, title, label):
        for y, name in enumerate(shown):
            x = 100 * r.of(name, what)[r.holds(name)]
            color = red if name in ("hardly any safety net", "... but 60%, filled up") else blue
            ax.plot(np.quantile(x, [0.05, 0.95]), [y, y], color=color, lw=1.5, alpha=0.4)
            ax.plot(np.median(x), y, "s" if color == red else "o", color=color, ms=5.5)
            digits = 1 if np.median(x) > 98 else 0
            ax.annotate(f"{np.median(x):.{digits}f}", (np.median(x), y), (0, 6),
                        textcoords="offset points", ha="center", fontsize=7.5)
        ax.set(yticks=range(len(shown)), yticklabels=shown.values(), xlabel=label,
               ylim=(len(shown) - 0.5, -0.8))
        ax.set_title(title)
    dots(axes[0, 0], "secure", "a  Secure basics", "of 100 people")
    axes[0, 0].set_xlim(72, 102)
    dots(axes[0, 1], "tax", "b  What it costs: tax on work",
         "% of pay, only for what the model pays")
    axes[0, 1].set_xlim(0, 47)

    ax = axes[1, 0]
    rows = {"together, job guarantee": "Both, and a\njob guarantee",
            "job guarantee": "Job guarantee",
            "mixed, workers decide": "Companies shared,\nworkers decide",
            "owned by workers": "Owned by workers", "together": "Both", "mixed": "Companies shared",
            "60%, filled up": "60% base, filled up", "Swedish-like": "Swedish-style rules",
            "owned by all": "Owned by all"}
    lost = [np.median(r.lost(name, SWEDISH, "deep")) for name in rows]
    ax.barh(range(len(rows)), lost, 0.62, color=blue)
    for y, x in enumerate(lost):
        ax.text(x + 0.4, y, f"{x:.0f}", va="center", fontsize=7.5)
    ax.set(yticks=range(len(rows)), yticklabels=rows.values(), ylim=(len(rows) - 0.5, -0.5),
           xlim=(0, 30), xlabel="years of work per 100 people")
    ax.set_title("c  Work lost in ten years, deep slump")

    ax = axes[1, 1]
    styles = {"on top": (grey, "s", ":", "on top of other support"),
              "filled up": (blue, "o", "-", "filled up"),
              "filled up, shared": (red, "D", "--", "filled up, companies shared")}
    for kind, (color, marker, line, text) in styles.items():
        apart = (~stands(r.sizes(kind, "secure"), r.sizes(kind, "inflation"))).sum(axis=0)
        ax.plot(100 * np.array(SIZES), apart, color=color, marker=marker, ls=line, ms=4.5, lw=1.5,
                label=text)
    ax.set(xlabel="size of the base, % of basic needs", ylabel=f"versions of {r.count}",
           ylim=(-0.5, r.count), xticks=[20, 40, 60, 80, 95, 110])
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    ax.set_title("d  Where society falls apart")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=24)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v015_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v015_shares.png")
