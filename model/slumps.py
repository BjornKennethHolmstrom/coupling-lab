"""Slumps that cost jobs, and companies that can be owned. (v0.14)

    python3 slumps.py                 all of it (about two and a half hours on 2 cores)
    python3 slumps.py --quick         a rough look
    python3 slumps.py --keep-numbers  no new search for numbers that fit
    python3 slumps.py --redraw        tables and figure from saved results

In v0.13 prices fell in a slump and people kept their jobs. Real slumps are not like that. Now
prices fall slowly and wages never, so when people buy less, companies let people go and stop
buying machines, and those who lost their jobs buy less, too.

Companies also have owners now: a few who hold shares, those who work there, or everyone alike.
As in v0.13 each society is run "by budget" and "by resources".
"""
import argparse
import copy
import csv
import os
from collections import Counter

import numpy as np

import check
import owning
from calibrate import COMPANIES, REPAIRED, TARGETS, TRIALS, fits, look_at, repeat_trials
from coupling import companies, shocks
from coupling.world import World
from growing_up import FAMILY, UNPROTECTED
from owning import FULL, OWN, SWEDISH, housing_share, typical, wealth
from unpaid_care import in_parallel, run_for
from who_decides import JOBS, middle

PEOPLE = 2000
FIRMS = {"companies": True, "sticky": True}
PURSES = {**owning.PURSES, "by resources, at once": {"tax_delay": 0},
          "by resources, calmly": {"tax_steps": 0.25}}

EVIDENCE = {
    **owning.EVIDENCE,
    "dear loans": (0.0, -0.0199, 0.03, owning.EVIDENCE["dear loans"][3]),
    "richest tenth": (0.57, 0.40, 0.72, "share of all wealth, 2020 (Hammar et al. 2026)"),
    "pay": (0.706, 0.65, 0.76,
        "wages, share of what companies make: their profit share was 29.4% in the second quarter "
        "of 2025 (SCB)"),
    "machines": (0.25, 0.13, 0.27,
        "investment, share of all that is made, 2025; but this includes homes and the state's"),
    "slump: sales": (-0.05, -0.10, -0.025, "fall in GDP in Sweden in 2009 (ILO)"),
    "slump: in work": (-0.021, -0.045, -0.01,
        "fall in the share of people in work in Sweden, 2008-2009 (ILO)"),
    "slump: jobs per sale": (0.42, 0.20, 0.90,
        "the two compared; between 0.15 in Japan and 0.85 in Spain for unemployment (Ball, Leigh "
        "and Loungani 2013)"),
    "slump: 6-8 years later": (0.0, -0.015, 0.02,
        "share in work, compared with no slump. Our limits: one slump should not lead to another"),
}
NOT_USED = {"no wealth": (0.16, "zero or less, 2020 (Hammar et al. 2026)"),
            "worth of companies": (np.nan, "in years of all that is made")}
SHOWN = list(EVIDENCE) + list(NOT_USED)
RANGES = {"machines_add": (0.40, 0.60), "invest_share": (0.17, 0.27), "wear": (0.05, 0.12),
          "invest_swing": (0.2, 1.5), "invest_rate": (2.0, 10.0), "share_yield": (0.05, 0.10),
          "share_spread": (1.2, 3.0), "share_turnover": (0.003, 0.02), "price_down": (0.05, 0.4),
          "jobs_follow": (0.10, 0.25), "jobs_return": (0.02, 0.08), "slump_size": (0.15, 0.6),
          "workers_keep": (0.3, 0.7)}
# earlier numbers that have to change when jobs follow sales and machines make people richer:
# how many times as large as before
SCALED = {"vacancies": (1.0, 2.5), "job_search": (1.0, 1.6), "place_rent": (1.0, 1.6),
          "paperwork_burden": (1.0, 2.0), "save_span": (0.5, 1.0)}
FITTING = "slumps_numbers.csv"
KEPT = owning.KEPT + COMPANIES + ["slump_size"]


def build(numbers, purse=SWEDISH, **more):
    return owning.growing_up.build(numbers, **{**OWN, **FIRMS, **PURSES[purse], **more})


# ---- does it look like Sweden? -----------------------------------------------------------------
def look_at_society(numbers, seed, settle=480, years=20):
    w = run_for(World(build(numbers), PEOPLE, seed), settle)
    seen, before = [], w.price
    for month in range(12 * years):
        w.one_month()
        if month % 3 == 0:
            share, made = housing_share(w), w.output * w.price
            seen.append([w.owns_home.mean(), w.enforced.mean(), typical(share[~w.owns_home]),
                         typical(share[w.owns_home]), w.rate_gap, *wealth(w),
                         w.private_wages / made, w.invested / w.output,
                         companies.value(w) / (12 * made), w.real_income])
    names = ["own their home", "enforced debts", "tenants pay", "owners pay", "dear loans",
             "richest tenth", "no wealth", "pay", "machines", "worth of companies",
             "usual_income"]
    found = dict(zip(names, np.nanmean(seen, axis=0)))
    found["inflation"] = (w.price / before) ** (1 / years) - 1
    return w, found


def look_at_slump(twin):
    """How far do sales and jobs fall, in the worst year?"""
    w = copy.deepcopy(twin)
    shocks.hit(w, "slump", None)
    rows = [(twin.one_month(), w.one_month(),
             [w.sold / twin.sold - 1, w.employed.mean() - twin.employed.mean()])[2]
            for _ in range(96)]
    rows = np.array(rows).reshape(8, 12, 2).mean(axis=1)
    sales, jobs = rows[:5].min(axis=0)
    return {"slump: sales": sales, "slump: in work": jobs,
            "slump: jobs per sale": jobs / min(sales, -1e-6),
            "slump: 6-8 years later": rows[5:, 1].mean()}


PLACES = [("new", k, v) for k, v in RANGES.items()] + [("times", k, v) for k, v in SCALED.items()]


def to_numbers(base, place):
    """A place between 0 and 1 for each number we vary, turned into the numbers themselves."""
    numbers = dict(base)
    for (kind, k, (low, high)), x in zip(PLACES, place):
        value = low + x * (high - low)
        numbers[k] = value if kind == "new" else base[k] * value
    return numbers


def try_numbers(job):
    """How far from Sweden is a society with these numbers? 0 = within all our limits."""
    numbers, seed = job
    w, found = look_at_society(numbers, seed)
    found.update(look_at_slump(w))
    more = {**FAMILY, **OWN, **FIRMS, **PURSES[SWEDISH]}
    rest = look_at({**numbers, **REPAIRED}, seed, settle=480, **more)
    away = {}
    for seen, limits in ((found, EVIDENCE), (rest, TARGETS)):
        for k, (_, low, high, _) in limits.items():
            x = float(seen[k]) if np.isfinite(seen[k]) else high + 3 * (high - low)
            away[k] = max(0.0, low - x, x - high) / (high - low)
    trials = max(away.values()) == 0 and all(
        fits(repeat_trials({**numbers, **REPAIRED}, seed, **more), TRIALS).values())
    return found, away, trials


def search(jobs, rounds, size=260):
    """First at random, and then near the numbers that came closest, a few from each of the
    earlier combinations. We keep all that end up within every limit.
    The earlier combinations go back to a few kinds of people ("root"), so we look near each."""
    r = np.random.default_rng(140)
    base = owning.fitting(10 ** 6)[0]
    root = [f"{x['wage_extra']:.5g}" for x in base]
    tried, found = [], []                    # which combination, and which place
    for turn in range(rounds):
        if turn == 0:
            new = [(i % len(base), r.random(len(PLACES))) for i in range(size)]
        else:
            distance = np.array([sum(min(x, 3) ** 2 for x in f[1].values()) for f in found])
            near, taken = [], Counter()
            for i in np.argsort(distance):
                b = tried[i][0]
                if taken[b] < 4 and taken[root[b]] < 7:
                    taken.update([b, root[b]])
                    near.append(tried[i])
            new = []
            for _ in range(size):
                b, place = near[r.integers(len(near))]
                step = place + r.normal(0, 0.12, len(PLACES))
                new.append((b, np.abs(1 - np.abs(1 - np.abs(step)))))
        found += in_parallel(try_numbers, [(to_numbers(base[b], x), b) for b, x in new], jobs, 2)
        tried += new
        inside = [i for i, f in enumerate(found) if max(f[1].values()) == 0]
        good = [i for i in inside if found[i][2]]
        with open(FITTING, "w", newline="") as f:         # saved as we go
            out = csv.writer(f)
            out.writerow(KEPT + ["= " + k for k in SHOWN] + ["base"])
            for i in good:
                numbers = {**to_numbers(base[tried[i][0]], tried[i][1]),
                           "usual_income": found[i][0]["usual_income"]}
                out.writerow([f"{numbers[k]:.5g}" for k in KEPT]
                             + [f"{found[i][0][k]:.5f}" for k in SHOWN]
                             + [f"{root[tried[i][0]]}-{tried[i][0]}"])
        missed = Counter(k for f in found[-size:] for k, x in f[1].items() if x > 0)
        print(f"{len(found)} tried; {len(inside)} are like Sweden in all we compare; {len(good)} "
              f"of them also respond as people did in the trials; most often missed lately: "
              f"{missed.most_common(8)}", flush=True)


# ---- who owns the companies? Over 100 years -----------------------------------------------------
WORKERS, ALL = {"company_owners": "workers"}, {"company_owners": "all"}
BARE = {**UNPROTECTED, "rents": "market", "relief_chance": 0.0}
SOCIETIES = {
    "Swedish-like": {},
    "owned by workers": WORKERS,
    "owned by all": ALL,
    "job guarantee": JOBS,
    "shorter hours": {"short_work": 0.5},
    "full basic income": FULL,
    "... companies owned by all": {**FULL, **ALL},
    "hardly any safety net": BARE,
    "... but owned by workers": {**BARE, **WORKERS},
    "... but owned by all": {**BARE, **ALL},
}
RUNS = [(name, purse) for purse in ("by budget", "by resources") for name in SOCIETIES]
SEEN = ["secure", "tenants secure", "unwell", "in work", "hours", "sold", "tax", "inflation",
        "public debt", "household debt", "own", "young own", "enforced", "tenants left",
        "poor left", "richest tenth", "no wealth", "dear loans", "profit each", "machines"]
YEARS, LATE = 100, 50


def now(w):
    secure, rents = w.secure(), ~w.owns_home
    left = (w.earnings + w.support + w.other_income - w.home_cost) / w.price
    made = max(12 * w.output_value, 1e-9)
    return [secure.mean(), secure[rents].mean() if rents.any() else np.nan, w.unwell.mean(),
            (w.employed | w.in_jg).mean(), w.hours.mean() + w.s.jg_hours * w.in_jg.mean(),
            w.sold / w.n, w.tax, 12 * w.inflation, w.debt / made,
            (w.mortgage + w.owed).sum() / made, w.owns_home.mean(),
            w.owns_home[w.life < 180].mean(), w.enforced.mean(), typical(left[rents]),
            np.quantile(left[rents], 0.2) if rents.any() else np.nan, *wealth(w), w.rate_gap,
            w.yearly_profit / 12 / w.n, w.machines]


def one(job):
    """One society, one combination of numbers, 100 years. One row per year."""
    (name, purse), numbers, seed = job
    w = World(build(numbers, purse, **SOCIETIES[name]), PEOPLE, seed)
    rows = []
    for _ in range(YEARS):
        rows.append(np.nanmean([(w.one_month(), now(w))[1] for _ in range(12)], axis=0))
    return np.array(rows), [w.books_error, w.goods_error, w.money_error]


# ---- slumps, in twin worlds ---------------------------------------------------------------------
SLUMPS = {"like 2009": (1.0, 37), "deep": (2.5, 61)}
BOTH = ("by budget", "by resources")
FACING = [(name, purse) for name in ("Swedish-like", "hardly any safety net") for purse in PURSES] \
    + [(name, purse) for name in ("job guarantee", "shorter hours", "owned by workers",
                                  "owned by all", "full basic income") for purse in BOTH]
MEETS = ["secure", "tenants secure", "in work", "hours", "sold", "public debt", "enforced",
         "own", "inflation", "tax", "unwell"]
BEFORE, AFTER = 50, 10


def slump(job):
    """A society in two kinds of slumps, each compared with a twin that was spared."""
    (name, purse), numbers, seed = job
    spared = run_for(World(build(numbers, purse, **SOCIETIES[name]), PEOPLE, seed), 12 * BEFORE)
    hit = []
    for size, months in SLUMPS.values():
        w = copy.deepcopy(spared)
        w.s = w.s.with_changes(slump_size=size * w.s.slump_size)
        shocks.hit(w, "slump", None)
        w.slump_months = w.slump_length = months
        hit.append(w)
    k = [SEEN.index(x) for x in MEETS]
    rows = []
    for _ in range(12 * AFTER):
        spared.one_month()
        usual, change = np.array(now(spared)), []
        for w in hit:
            w.one_month()
            change.append((np.array(now(w)) - usual)[k])
        rows.append(change + [usual[k]])
    return np.array(rows).reshape(AFTER, 12, len(hit) + 1, -1).mean(axis=1)


SAVED = "v014_scores.npz"


def fitting(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    turn = Counter()                         # as many as possible from each kind of people
    for x in rows:
        kind = x["base"].split("-")[0]
        x["turn"] = turn[kind] + turn[x["base"]] / 100
        turn.update([kind, x["base"]])
    rows = sorted(rows, key=lambda x: x["turn"])[:most]
    return ([{k: float(x[k]) for k in KEPT} for x in rows],
            np.array([[float(x["= " + k]) for k in SHOWN] for x in rows]))


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs, a.rounds)
    sets, found = fitting(3 if a.quick else a.combinations)
    lived = in_parallel(one, [(run, x, i) for i, x in enumerate(sets) for run in RUNS], a.jobs)
    years, errors = (np.array(x).reshape(len(sets), len(RUNS), *np.shape(x[0]))
                     for x in zip(*lived))
    met = np.array(in_parallel(slump, [(m, x, i) for i, x in enumerate(sets) for m in FACING],
                               a.jobs))
    np.savez_compressed(SAVED, years=years, errors=errors, found=found,
                        met=met.reshape(len(sets), len(FACING), *met.shape[1:]))


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.count = z, len(z["years"])

    def of(self, name, what, purse=SWEDISH):
        x = self.z["years"][:, RUNS.index((name, purse)), YEARS - LATE:, SEEN.index(what)]
        return np.nanmean(x, axis=1)

    def holds(self, name, purse=SWEDISH):
        """The combinations where this society does not fall apart."""
        return (self.of(name, "secure", purse) > 0.6) & (self.of(name, "inflation", purse) < 0.1)

    def met(self, name, purse, size, what):
        """The change in a slump, per combination and year."""
        kind = list(SLUMPS).index(size)
        return self.z["met"][:, FACING.index((name, purse)), :, kind, MEETS.index(what)]

    def lost(self, name, purse, size, what="in work", years=AFTER):
        """Years of work lost per 100 people, or months of what is usually sold."""
        change = self.met(name, purse, size, what)[:, :years]
        if what == "sold":
            usual = self.z["met"][:, FACING.index((name, purse)), :years, -1, MEETS.index(what)]
            return -12 * (change / usual).sum(axis=1)
        return -100 * change.sum(axis=1)


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.14: slumps that cost jobs, and who owns the companies\n"
        f"{r.count} combinations of numbers with homes, companies and slumps as in Sweden; "
        f"{PEOPLE} people.\nSimulated. Medians, with the middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods, money = z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    out("\nTHE SWEDISH-LIKE SOCIETY, by budget")
    for k, name in enumerate(SHOWN):
        real = (EVIDENCE.get(name) or NOT_USED[name])[0]
        out(f"  {name:<22}{middle(z['found'][:, k], 100, '{:.1f}'):>24}   Sweden: "
            f"{100 * real:.1f}" + ("" if name in EVIDENCE else "   (not used to choose)"))

    for size in SLUMPS:
        out(f"\nA SLUMP {size.upper()}, compared with a twin that was spared")
        out(f"  {'':<44}{'sales, worst year':>24}{'in work, worst year':>24}"
            f"{'work lost, 5 years':>26}{'... 10 years':>26}{'secure, worst year':>24}"
            f"{'enforced, worst':>24}{'public debt, most':>26}")
        for name, purse in FACING:
            usual = r.z["met"][:, FACING.index((name, purse)), :, -1, MEETS.index("sold")]
            sales = (r.met(name, purse, size, "sold") / usual).min(axis=1)
            out(f"  {name + ', ' + purse:<44}{middle(sales, 100):>24}"
                f"{middle(r.met(name, purse, size, 'in work').min(axis=1), 100):>24}"
                f"{middle(r.lost(name, purse, size, years=5), 1, '{:+.1f}'):>26}"
                f"{middle(r.lost(name, purse, size), 1, '{:+.1f}'):>26}"
                f"{middle(r.met(name, purse, size, 'secure').min(axis=1), 100):>24}"
                f"{middle(r.met(name, purse, size, 'enforced').max(axis=1), 100):>24}"
                f"{middle(r.met(name, purse, size, 'public debt').max(axis=1), 1, '{:+.2f}'):>26}")
        out("  Differences in work lost over five and ten years (minus = less is lost), and in how "
            "many combinations it is less")
        pairs = [(("Swedish-like", "by resources"), ("Swedish-like", SWEDISH)),
                 (("Swedish-like", "by resources, at once"), ("Swedish-like", "by resources")),
                 (("Swedish-like", "by resources, at once"), ("Swedish-like", SWEDISH)),
                 (("Swedish-like", "by resources, calmly"), ("Swedish-like", "by resources")),
                 (("Swedish-like", "by resources, calmly"), ("Swedish-like", SWEDISH)),
                 (("Swedish-like", "by budget, with cuts"), ("Swedish-like", SWEDISH)),
                 (("hardly any safety net", "by resources"), ("hardly any safety net", SWEDISH)),
                 (("hardly any safety net", SWEDISH), ("Swedish-like", SWEDISH))]
        pairs += [((name, SWEDISH), ("Swedish-like", SWEDISH)) for name in (
            "job guarantee", "shorter hours", "owned by workers", "owned by all",
            "full basic income")]
        for years, (one_, other) in [(y, pair) for y in (5, 10) for pair in pairs]:
            gap = r.lost(*one_, size, years=years) - r.lost(*other, size, years=years)
            share = np.median(r.lost(*one_, size, years=years)) \
                / np.median(r.lost(*other, size, years=years)) - 1
            hours = r.lost(*one_, size, "hours", years) - r.lost(*other, size, "hours", years)
            out(f"  {years:>2} {', '.join(one_):<44} than {', '.join(other):<34}"
                f"{middle(gap, 1, '{:+.1f}'):>24} ({(gap < 0).sum()} of {r.count}), {share:+.0%}; "
                f"hours {middle(hours, 1, '{:+.1f}')}")
    out("  work lost: years of work per 100 people; public debt in years of all that is made")

    shown = [("secure", 100, ".1f"), ("tenants secure", 100, ".1f"), ("unwell", 100, ".1f"),
             ("in work", 100, ".0f"), ("sold", 1, ".2f"), ("poor left", 1, ".2f"),
             ("tenants left", 1, ".2f"), ("richest tenth", 100, ".0f"), ("no wealth", 100, ".0f"),
             ("enforced", 100, ".1f"), ("own", 100, ".0f"), ("tax", 100, ".0f"),
             ("dear loans", 100, ".1f"), ("inflation", 100, ".1f"), ("profit each", 1, ".2f"),
             ("machines", 1, ".2f")]
    heads = ["secure", "tenants", "unwell", "in work", "sold", "poorest", "middle", "top 10%",
             "nothing", "enforced", "own", "tax", "interest", "prices", "profit", "machines"]
    for purse in BOTH:
        out(f"\nWHO OWNS THE COMPANIES? 100 years, {purse}; the last {LATE} years")
        out(f"  {'':<28}" + "".join(f"{h:>9}" for h in heads) + "  falls apart")
        for name in SOCIETIES:
            ok = r.holds(name, purse)
            cells = [format(np.median(r.of(name, h, purse)[ok]) * scale, form) if ok.any() else "-"
                     for h, scale, form in shown]
            out(f"  {name:<28}" + "".join(f"{x:>9}" for x in cells)
                + f"{(~ok).sum():>8} of {r.count}")
    out("  poorest, middle: what the poorest fifth of tenants and tenants in the middle have left "
        "after housing, months of need;\n  richest tenth's share of all wealth; share with none; "
        "interest above the usual; yearly rise of prices;\n  profit per person a month, after "
        "tax. Only combinations where the society holds together")

    out("\nCHANGE WITH OTHER OWNERS")
    heads = ["secure", "tenants secure", "poor left", "richest tenth", "enforced", "dear loans",
             "in work"]
    out(f"  {'':<44}" + "".join(f"{h:>25}" for h in heads))

    def form(what):
        return (1, "{:+.2f}") if what == "poor left" else (100, "{:+.1f}")
    for purse in BOTH:
        for name in ("owned by workers", "owned by all", "job guarantee", "shorter hours",
                     "... companies owned by all", "... but owned by workers",
                     "... but owned by all"):
            base = ("hardly any safety net" if "but" in name else "full basic income"
                    if name.startswith("...") else "Swedish-like")
            ok = r.holds(name, purse) & r.holds(base, purse)
            out(f"  {name + ', ' + purse:<44}" + "".join(
                f"{middle((r.of(name, h, purse) - r.of(base, h, purse))[ok], *form(h)):>25}"
                for h in heads) + f"{ok.sum():>4}")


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
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.4))

    ax, years = axes[0, 0], np.arange(1, AFTER + 1)
    lines = [("by budget", blue, "-", "s"), ("by budget, with cuts", blue, "--", "v"),
             ("by resources", red, "-", "o"), ("by resources, calmly", red, ":", "D")]
    for purse, color, style, marker in lines:
        ax.plot(years, 100 * np.median(r.met("Swedish-like", purse, "deep", "in work"), axis=0),
                color=color, ls=style, marker=marker, ms=3.5, lw=1.5, label=purse)
    ax.axhline(0, color="#cccccc", lw=0.8, zorder=0)
    ax.set(xlabel="years after a deep slump begins", ylabel="points", xticks=years)
    ax.legend(frameon=False, fontsize=7.5)
    ax.set_title("a  In work, compared with no slump")

    def bars(ax, shown, value, form, title, label):
        y = np.arange(len(shown))
        x = [value(k) for k in shown]
        ax.barh(y, x, 0.62, color=[red if "net" in v else blue for v in shown.values()])
        for k, v in enumerate(x):
            ax.text(max(v, 0) + 0.015 * max(x), k, form.format(v), va="center")
        ax.set(yticks=y, yticklabels=shown.values(), ylim=(len(shown) - 0.5, -0.5),
               xlim=(min(0, *x), 1.18 * max(x)), xlabel=label)
        ax.set_title(title)
    bars(axes[0, 1], {"job guarantee": "Job guarantee", "shorter hours": "Shorter hours",
                      "owned by workers": "Owned by those\nwho work there", "full basic income":
                      "Full basic income", "Swedish-like": "Swedish-style rules",
                      "owned by all": "Owned by all",
                      "hardly any safety net": "Hardly any safety net"},
         lambda k: np.median(r.lost(k, SWEDISH, "deep")), "{:.0f}",
         "b  Work lost in ten years, deep slump", "years of work per 100 people")

    def owners(ax, what, scale, form, title, label):
        rows = {"Swedish-style rules": ("Swedish-like", "owned by workers", "owned by all"),
                "Hardly any\nsafety net": ("hardly any safety net", "... but owned by workers",
                                           "... but owned by all")}
        kinds = [("a few", grey, "s"), ("those who work there", red, "o"), ("all", blue, "D")]
        for k, names in enumerate(rows.values()):
            for j, (name, (text, color, marker)) in enumerate(zip(names, kinds)):
                x = scale * r.of(name, what)[r.holds(name)]
                y = k + 0.24 * (j - 1)
                ax.plot(np.quantile(x, [0.05, 0.95]), [y, y], color=color, lw=1.2, alpha=0.5)
                ax.plot(np.median(x), y, marker, color=color, ms=6,
                        label=text if k == 0 else None)
                ax.annotate(form.format(np.median(x)), (np.median(x), y), (0, 5),
                            textcoords="offset points", ha="center", fontsize=7.5)
        ax.set(yticks=range(len(rows)), yticklabels=rows, ylim=(1.5, -0.6), xlabel=label)
        ax.set_title(title)
    owners(axes[1, 0], "richest tenth", 100, "{:.0f}",
           "c  Wealth of the richest tenth", "% of all private wealth")
    owners(axes[1, 1], "secure", 100, "{:.0f}", "d  Secure basics", "% of all people")
    axes[1, 1].legend(frameon=False, title="companies owned by", loc="upper left", fontsize=7.5,
                      title_fontsize=7.5)
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2.5, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=24)
    p.add_argument("--rounds", type=int, default=10)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use slumps_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v014_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v014_slumps.png")
