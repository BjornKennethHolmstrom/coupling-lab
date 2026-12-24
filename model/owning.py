"""Who owns the homes, who is in debt, and what limits public money? (v0.13)

    python3 owning.py                 all of it (about 90 min on 2 cores)
    python3 owning.py --quick         a rough look
    python3 owning.py --keep-numbers  no new search for numbers that fit
    python3 owning.py --redraw        tables and figure from saved results

Homes are owned by some and let to others. The place itself costs nothing to make, yet it has a
rent and a price. People borrow for homes and to get by, and debts can follow them for years.

Every society is run twice. "By budget": the state's income and spending balance over some years,
as in Sweden, and a central bank keeps prices stable. "By resources": taxes follow what people and
machines can produce, whatever the budget says. This is close to what supporters of modern
monetary theory (MMT) want. The model cannot say whether they are right about currencies and
confidence, as it has no other countries and no one who loses faith in the money.
"""
import argparse
import copy
import csv
import os
from collections import Counter

import numpy as np

import check
import growing_up
from calibrate import OWNING, REPAIRED, TRIALS, fits, look_at, repeat_trials
from care_currency import BASIC
from coupling import ownership, shocks
from coupling.measure import public_money
from coupling.world import World
from growing_up import FAMILY, UNPROTECTED
from unpaid_care import in_parallel, run_for
from who_decides import JOBS, middle

PEOPLE = 2000
OWN = {"ownership": True, "tax_delay": 6}
ALIKE = 240                                  # the first 20 years are the same under both rules
PURSES = {
    "by resources": {},
    "by budget": {"tax_rule": "cycle", "central_bank": True, "rule_from": ALIKE},
    "by budget, with cuts": {"tax_rule": "cycle", "central_bank": True, "rule_from": ALIKE,
                             "budget_cuts": 0.5},
}
SWEDISH = "by budget"                        # close to the rules that Sweden has

# what the numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "own their home": (0.59, 0.45, 0.75,
        "households in owned houses (38%) or tenant-owned flats (21%), 2024 (SCB)"),
    "enforced debts": (0.053, 0.03, 0.085,
        "nearly 450,000 people at the end of 2025 (Kronofogden), of about 8.5 million adults"),
    "tenants pay": (0.27, 0.20, 0.34,
        "housing costs, share of disposable income, rented homes, 2024 (SCB)"),
    "owners pay": (0.19, 0.10, 0.25,
        "the same: 18% in owned houses, 21% in tenant-owned flats, 2024 (SCB)"),
    "inflation": (0.02, 0.0, 0.04, "the Riksbank's target is 2%"),
    "dear loans": (0.0, -0.0199, 0.05,
        "real interest above the usual. Our limits: a central bank that is neither stuck at its "
        "lowest rate nor far above the usual one"),
}
NOT_USED = {                                 # shown, but not used to choose
    "richest tenth": (0.57, "share of all wealth, 2020 (Hammar et al. 2026)"),
    "no wealth": (0.16, "zero or less, 2020 (same)"),
}
RANGES = {"place_rent": (0.25, 0.6), "home_yield": (0.03, 0.06), "rent_follows": (0.5, 1.2),
          "mortgage_rate": (0.01, 0.03), "loan_rate": (0.08, 0.20), "credit_limit": (1.0, 4.0),
          "garnish": (0.6, 0.95), "down_payment": (0.05, 0.15), "rate_power": (1.0, 8.0),
          "would_own": (0.55, 0.85), "buy_rate": (0.01, 0.10), "stress_debt": (0.1, 0.4)}
FITTING = "owning_numbers.csv"
KEPT = growing_up.KEPT + OWNING


def build(numbers, purse=SWEDISH, **more):
    return growing_up.build(numbers, **{**OWN, **PURSES[purse], **more})


# ---- does it look like Sweden? -----------------------------------------------------------------
def housing_share(w):
    """Upkeep, rent or interest, as a share of income after tax."""
    income = np.maximum((w.earnings + w.support + w.other_income) / w.price, 0.3)
    return (w.home_cost / w.price + ownership.UPKEEP * ownership.RENT) / income


def typical(x):
    return float(np.median(x)) if len(x) else np.nan


def wealth(w):
    rich = np.sort(ownership.net_wealth(w))
    return rich[-(w.n // 10):].sum() / max(rich.sum(), 1e-9), (rich <= 0).mean()


def look_at_homes(numbers, seed, settle=480, years=20):
    w = run_for(World(build(numbers), PEOPLE, seed), settle)
    seen, prices = [], [w.price]
    for month in range(12 * years):
        w.one_month()
        prices.append(w.price)
        if month % 3 == 0:
            share = housing_share(w)
            seen.append([w.owns_home.mean(), w.enforced.mean(), typical(share[~w.owns_home]),
                         typical(share[w.owns_home]), w.rate_gap, *wealth(w), w.real_income])
    own, enforced, tenants, owners, gap, top, none, income = np.mean(seen, axis=0)
    return {"own their home": own, "enforced debts": enforced, "tenants pay": tenants,
            "owners pay": owners, "inflation": (prices[-1] / prices[0]) ** (1 / years) - 1,
            "dear loans": gap, "richest tenth": top, "no wealth": none, "usual_income": income}


def try_numbers(job):
    """Homes and debts as in Sweden? And does the rest still look like Sweden, too?"""
    numbers, seed = job
    homes = look_at_homes(numbers, seed)
    if not all(fits(homes, EVIDENCE).values()):
        return None
    more = {**FAMILY, **OWN, **PURSES[SWEDISH]}
    rest = fits(look_at({**numbers, **REPAIRED}, seed, settle=480, **more))
    missed = [k for k, ok in rest.items() if not ok]
    rest = not missed
    trials = rest and all(fits(repeat_trials({**numbers, **REPAIRED}, seed, **more),
                               TRIALS).values())
    return homes, rest, trials, missed


def search(jobs, draws):
    r = np.random.default_rng(130)
    base, _ = growing_up.fitting(10 ** 6)
    work = [({**numbers, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for _ in range(draws) for i, numbers in enumerate(base)]
    found = in_parallel(try_numbers, work, jobs, 2)
    good = [({**x, "usual_income": f[0]["usual_income"], "base": i}, f[0])
            for (x, i), f in zip(work, found) if f and f[1] and f[2]]
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(KEPT + ["= " + k for k in SHOWN] + ["base"])
        for numbers, seen in good:
            out.writerow([f"{numbers[k]:.5g}" for k in KEPT] + [f"{seen[k]:.5f}" for k in SHOWN]
                         + [numbers["base"]])
    print(f"{len(work)} tried; {sum(f is not None for f in found)} have homes and debts as in "
          f"Sweden; {sum(bool(f and f[1]) for f in found)} of them also the rest; {len(good)} of "
          "them also respond as people did in the trials", flush=True)
    print("missed:", Counter(k for f in found if f for k in f[3]).most_common(), flush=True)


SHOWN = list(EVIDENCE) + list(NOT_USED)


# ---- the societies, over 100 years --------------------------------------------------------------
FULL = {**BASIC, "guarantee": 0.95}
LAND = {"land_tax": 0.8}
SOCIETIES = {
    "Swedish-like": {},
    "market rents": {"rents": "market"},
    "homes at cost": {"rents": "cost"},
    "land shared": LAND,
    "no debt relief": {"relief_chance": 0.0},
    "early debt relief": {"relief_chance": 0.1, "relief_months": 36},
    "inheritance shared at 20": {"inheritance": "all"},
    "job guarantee": JOBS,
    "full basic income": FULL,
    "... with market rents": {**FULL, "rents": "market"},
    "... market rents, land shared": {**FULL, "rents": "market", **LAND},
    "... market rents, land pays part": {**FULL, "rents": "market", "land_tax": 0.8,
                                         "land_to_all": 0.0},
    "hardly any safety net": {**UNPROTECTED, "rents": "market", "relief_chance": 0.0},
    "... but homes at cost": {**UNPROTECTED, "rents": "cost", "relief_chance": 0.0},
    "... but early debt relief": {**UNPROTECTED, "rents": "market", "relief_chance": 0.1,
                                  "relief_months": 36},
}
CUT = ["Swedish-like", "job guarantee", "full basic income", "hardly any safety net"]
RUNS = [(name, purse) for purse in ("by budget", "by resources") for name in SOCIETIES] \
    + [(name, "by budget, with cuts") for name in CUT]
SEEN = ["secure", "tenants secure", "unwell", "in work", "output", "public money", "tax",
        "inflation", "public debt", "own", "young own", "enforced", "owe", "household debt",
        "tenants pay", "owners pay", "rent level", "home price", "tenants left", "poor left",
        "richest tenth",
        "no wealth", "dear loans", "support level"]
YEARS, LATE = 100, 50                                # we look at the last fifty years


def now(w):
    secure, rents = w.secure(), ~w.owns_home
    share = housing_share(w)
    left = (w.earnings + w.support + w.other_income - w.home_cost) / w.price
    return [secure.mean(), secure[rents].mean() if rents.any() else np.nan, w.unwell.mean(),
            (w.employed | w.in_jg).mean(), w.output / w.n, public_money(w) / w.n, w.tax,
            12 * w.inflation, w.debt / max(12 * w.output_value, 1e-9), w.owns_home.mean(),
            w.owns_home[w.life < 180].mean(), w.enforced.mean(), (w.owed > 0).mean(),
            (w.mortgage + w.owed).sum() / max(12 * w.output_value, 1e-9), typical(share[rents]),
            typical(share[~rents]), w.rent_level, w.land_value / w.price, typical(left[rents]),
            np.quantile(left[rents], 0.2) if rents.any() else np.nan, *wealth(w), w.rate_gap,
            w.support_level]


def one(job):
    """One society, one combination of numbers, 100 years. One row per year."""
    (name, purse), numbers, seed = job
    w = World(build(numbers, purse, **SOCIETIES[name]), PEOPLE, seed)
    rows = []
    for _ in range(YEARS):
        rows.append(np.nanmean([(w.one_month(), now(w))[1] for _ in range(12)], axis=0))
    return np.array(rows), [w.books_error, w.goods_error, w.money_error]


# ---- bad years, in twin worlds ---------------------------------------------------------------
TROUBLES = {"people stop spending": "slump", "jobs disappear": "long recession",
            "goods are missing": "supply"}
FACING = ["Swedish-like", "hardly any safety net"]
MEETS = ["secure", "in work", "output", "public debt", "enforced", "own", "inflation"]
BEFORE, AFTER = 50, 10


def bad_year(job):
    """Trouble in a settled society, compared with a twin that was spared."""
    (trouble, name, purse), numbers, seed = job
    twin = run_for(World(build(numbers, purse, **SOCIETIES[name]), PEOPLE, seed), 12 * BEFORE)
    w = copy.deepcopy(twin)
    shocks.hit(w, TROUBLES[trouble], None)
    if trouble == "people stop spending":    # three years of worried saving
        w.slump_months = 37
    k = [SEEN.index(x) for x in MEETS]
    rows = [(w.one_month(), twin.one_month(), np.subtract(now(w), now(twin))[k])[2]
            for _ in range(12 * AFTER)]
    return np.array(rows).reshape(AFTER, 12, -1).mean(axis=1)


MET = [(t, name, purse) for t in TROUBLES for name in FACING for purse in PURSES]
SAVED = "v013_scores.npz"


def fitting(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    # a few from each of the earlier combinations, so that no single one of them decides
    turn = Counter()
    for x in rows:
        x["turn"] = turn[x["base"]]
        turn[x["base"]] += 1
    rows = sorted(rows, key=lambda x: x["turn"])[:most]
    return ([{k: float(x[k]) for k in KEPT} for x in rows],
            np.array([[float(x["= " + k]) for k in SHOWN] for x in rows]))


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs, a.draws)
    sets, found = fitting(4 if a.quick else a.combinations)
    lived = in_parallel(one, [(run, x, i) for i, x in enumerate(sets) for run in RUNS], a.jobs)
    years, errors = (np.array(x).reshape(len(sets), len(RUNS), *np.shape(x[0]))
                     for x in zip(*lived))
    met = np.array(in_parallel(bad_year, [(m, x, i) for i, x in enumerate(sets) for m in MET],
                               a.jobs))
    np.savez_compressed(SAVED, years=years, errors=errors, found=found,
                        met=met.reshape(len(sets), len(MET), *met.shape[1:]))


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.count = z, len(z["years"])

    def of(self, name, what, purse=SWEDISH, first=YEARS - LATE, last=YEARS):
        x = self.z["years"][:, RUNS.index((name, purse)), first:last, SEEN.index(what)]
        return np.nanmean(x, axis=1)

    def curve(self, name, what, purse=SWEDISH):
        return np.nanmedian(self.z["years"][:, RUNS.index((name, purse)), :, SEEN.index(what)],
                            axis=0)

    def holds(self, name, purse):
        """The combinations where this society does not fall apart."""
        return (self.of(name, "secure", purse) > 0.6) & (self.of(name, "inflation", purse) < 0.1)

    def met(self, trouble, name, purse, what):
        """The change after a bad year, per combination and year."""
        return self.z["met"][:, MET.index((trouble, name, purse)), :, MEETS.index(what)]


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.13: debt, rent and ownership, and what limits public money\n"
        f"{r.count} combinations of numbers with homes and debts as in Sweden; {PEOPLE} people, "
        f"{YEARS} years.\nSimulated. Medians, with the middle 90% in brackets. Levels are averages "
        f"of the last {LATE} years.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods, money = z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e},\n  money that came from nowhere {money:.0e}")

    out("\nHOMES AND DEBTS in the Swedish-like society, by budget")
    for k, name in enumerate(SHOWN):
        real = (EVIDENCE.get(name) or NOT_USED[name])[0]
        out(f"  {name:<20}{middle(z['found'][:, k], 100, '{:.1f}'):>24}   Sweden: {100 * real:.0f}"
            + ("" if name in EVIDENCE else "   (not used to choose)"))

    shown = [("secure", 100, ".1f"), ("tenants secure", 100, ".1f"), ("unwell", 100, ".1f"),
             ("own", 100, ".0f"), ("young own", 100, ".0f"), ("enforced", 100, ".1f"),
             ("tenants pay", 100, ".0f"), ("tenants left", 1, ".2f"), ("rent level", 1, ".2f"),
             ("richest tenth", 100, ".0f"), ("in work", 100, ".0f"), ("output", 1, ".2f"),
             ("tax", 100, ".0f")]
    heads = ["secure", "tenants", "unwell", "own", "young", "enforced", "rent, %", "left",
             "rents", "top 10%", "in work", "output", "tax"]
    for purse in PURSES:
        names = [n for n, p in RUNS if p == purse]
        out(f"\nTHE SOCIETIES, {purse}")
        out(f"  {'':<34}" + "".join(f"{h:>9}" for h in heads))
        for name in names:
            out(f"  {name:<34}" + "".join(
                f"{format(np.median(r.of(name, h, purse)) * scale, form):>9}"
                for h, scale, form in shown))
    out("  secure basics, everyone and tenants, %; own a home, everyone and at 20-35, %; debts "
        "enforced, %;\n  tenants: housing, % of income, and what is left after it, months of "
        "basic need; rents compared with today's;\n  the richest tenth's share of wealth in "
        "homes and money, %")

    out("\nHOW OFTEN IT FALLS APART: combinations with fewer than 60% secure, or prices rising by "
        "more than 10% a year")
    for name in SOCIETIES:
        fell = [(purse, (~r.holds(name, purse)).sum()) for n, purse in RUNS if n == name]
        if any(k for _, k in fell):
            out(f"  {name:<34}" + "; ".join(f"{purse}: {k}" for purse, k in fell)
                + f"   (of {r.count})")

    out("\nCHANGE FROM THE SAME SOCIETY WITHOUT IT, by budget: points secure, all and tenants; "
        "points with enforced debts;\n  points of wealth held by the richest tenth. Only where "
        "both hold together (last column: how many)")
    for name in list(SOCIETIES)[1:]:
        base = ("hardly any safety net" if name.startswith("... but") else "full basic income"
                if name.startswith("...") else "Swedish-like")
        both = r.holds(name, SWEDISH) & r.holds(base, SWEDISH)
        out(f"  {name:<34}" + "".join(
            f"{middle((r.of(name, h) - r.of(base, h))[both], 100):>24}"
            for h in ("secure", "tenants secure", "enforced", "richest tenth"))
            + f"{both.sum():>5}")

    out("\nBY RESOURCES MINUS BY BUDGET, where both hold together")
    heads = ["secure", "in work", "young own", "enforced", "tax", "inflation", "dear loans"]
    out(f"  {'':<34}" + "".join(f"{h:>24}" for h in heads))
    for name in SOCIETIES:
        both = r.holds(name, "by resources") & r.holds(name, SWEDISH)
        out(f"  {name:<34}" + "".join(
            f"{middle((r.of(name, h, 'by resources') - r.of(name, h))[both], 100):>24}"
            for h in heads))
    out("  output, public and private debt (years of output)")
    for name in SOCIETIES:
        both = r.holds(name, "by resources") & r.holds(name, SWEDISH)
        out(f"  {name:<34}" + "".join(
            f"{middle((r.of(name, h, 'by resources') - r.of(name, h))[both], 1, '{:+.2f}'):>24}"
            for h in ("output", "public debt", "household debt")))
    out("  By budget, with cuts, minus by budget: points secure; support left, % of what was "
        "promised")
    for name in CUT:
        cut = "by budget, with cuts"
        out(f"  {name:<30}{middle(r.of(name, 'secure', cut) - r.of(name, 'secure'), 100):>22}"
            f"{middle(r.of(name, 'support level', cut), 100, '{:.0f}'):>22}")

    out("\nDO RENTS EAT THE BASIC INCOME? What tenants have left after housing, months of need")
    whole = np.array([r.holds(name, purse) for name, purse in RUNS if "basic income" in name
                      or "market rents" in name]).all(axis=0)
    out(f"  only the {whole.sum()} combinations where all these societies hold together")
    for who, what in (("in the middle", "tenants left"), ("the poorest fifth", "poor left")):
        plain, basic, market, land, part = (r.of(name, what)[whole] for name in (
            "Swedish-like", "full basic income", "... with market rents",
            "... market rents, land shared", "... market rents, land pays part"))
        out(f"  {who + ':':<20}{np.median(plain):.2f} with Swedish-like rules; basic income "
            f"{middle(basic - plain, 1, '{:+.2f}')};\n    with market rents "
            f"{middle(market - plain, 1, '{:+.2f}')}; and land shared "
            f"{middle(land - plain, 1, '{:+.2f}')};\n    and if land pays part of the basic income "
            f"{middle(part - plain, 1, '{:+.2f}')};\n    rents take "
            f"{middle((basic - market) / (basic - plain), 100, '{:.0f}')} % of the gain")
    for name in ("market rents", "... with market rents", "... market rents, land shared",
                 "... market rents, land pays part"):
        out(f"  {name:<34}rents {middle(r.of(name, 'rent level')[whole] - 1, 100)} %")

    for trouble in TROUBLES:
        out(f"\nWHEN {trouble.upper()}, compared with a twin that was spared")
        out(f"  {'':<46}{'secure, worst year':>22}{'secure, 5 years':>22}"
            f"{'work lost, 5 years':>24}{'output lost':>28}")
        for name in FACING:
            for purse in PURSES:
                secure = r.met(trouble, name, purse, "secure")
                work = r.met(trouble, name, purse, "in work")[:, :5].sum(axis=1)
                made = r.met(trouble, name, purse, "output")[:, :5].sum(axis=1)
                out(f"  {name + ', ' + purse:<46}{middle(secure.min(axis=1), 100):>22}"
                    f"{middle(secure[:, :5].mean(axis=1), 100):>22}"
                    f"{middle(work, 100, '{:+.2f}'):>24}{middle(made, 1, '{:+.3f}'):>28}")
    out("  work: years of work per 100 people; output: years of output per person, in months of "
        "need a month")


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

    def bars(ax, shown, value, form, title, label, top):
        y = np.arange(len(shown))
        x = [value(name) for name in shown]
        ax.barh(y, x, 0.62, color=[red if SOCIETIES[k].get("care_for_all") is False else blue
                                   for k in shown])
        for k, v in enumerate(x):
            ax.text(v + 0.015 * top, k, form.format(v), va="center")
        ax.set(yticks=y, yticklabels=shown.values(), ylim=(len(shown) - 0.5, -0.5),
               xlim=(0, top), xlabel=label)
        ax.set_title(title)
    bars(axes[0, 0], {"full basic income": "Full basic income", "land shared": "Land shared",
                      "early debt relief": "Early debt relief", "job guarantee": "Job guarantee",
                      "homes at cost": "Homes at cost", "Swedish-like": "Swedish-style rules",
                      "no debt relief": "No debt relief",
                      "... but early debt relief": "Hardly any safety net,\nbut early debt relief",
                      "... but homes at cost": "... but homes at cost",
                      "hardly any safety net": "Hardly any safety net"},
         lambda k: 100 * np.median(r.of(k, "enforced")), "{:.1f}",
         "a  Debts that are enforced", "% of all people", 36)

    shown = {"Swedish-like": "Swedish-style\nrules", "full basic income": "Full basic\nincome",
             "... with market rents": "... with\nmarket rents",
             "... market rents, land pays part": "... land pays\npart of it"}
    whole = np.array([r.holds(k, SWEDISH) for k in shown]).all(axis=0)
    ax, y = axes[0, 1], np.arange(len(shown))
    x = np.array([[np.median(r.of(k, what)[whole]) for k in shown]
                  for what in ("poor left", "tenants left")])
    for k in y:
        ax.plot(x[:, k], [k, k], color="#cccccc", lw=2, zorder=1)
    for row, color, marker, text in ((0, red, "o", "poorest fifth"),
                                     (1, blue, "s", "in the middle")):
        ax.scatter(x[row], y, color=color, marker=marker, s=30, zorder=2)
        ax.text(x[row, 0], -0.32, text, color=color, ha="center")
        for k in y:
            ax.text(x[row, k], k + 0.32, f"{x[row, k]:.2f}", ha="center")
    ax.set(yticks=y, yticklabels=shown.values(), ylim=(len(shown) - 0.4, -0.65),
           xlim=(0, 1.15 * x.max()), xlabel="months of basic need")
    ax.set_title("b  What tenants have left after housing")

    shown = {"Swedish-like": "Swedish-style rules", "job guarantee": "Job guarantee",
             "homes at cost": "Homes at cost", "hardly any safety net": "Hardly any safety net"}
    ways = (("by budget", blue, "s", "by budget"), ("by resources", red, "o", "by resources"))

    def pairs(ax, what, title, label, limits):
        for k, name in enumerate(shown):
            x = [100 * np.median(r.of(name, what, purse)) for purse, *_ in ways]
            ax.plot(x, [k, k], color="#cccccc", lw=2, zorder=1)
            for (_, color, marker, text), v in zip(ways, x):
                ax.scatter(v, k, color=color, marker=marker, s=30, zorder=2,
                           label=text if k == 0 else None)
        ax.set(yticks=range(len(shown)), yticklabels=shown.values(),
               ylim=(len(shown) - 0.5, -0.5), xlabel=label, xlim=limits)
        ax.set_title(title)
    pairs(axes[1, 0], "secure", "c  Secure basics, by what limits public money",
          "% of all people", (70, 101))
    pairs(axes[1, 1], "young own", "d  Own their home at 20\u201335", "%", (20, 60))
    axes[1, 0].legend(frameon=False, loc="center left", handletextpad=0.2)
    axes[1, 1].text(0.02, 0.03, "same symbols as in c", transform=axes[1, 1].transAxes, color=grey)
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2.5, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=30)
    p.add_argument("--draws", type=int, default=20)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use owning_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v013_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v013_owning.png")
