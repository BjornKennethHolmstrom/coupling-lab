"""Does it protect nature to pay those who let it recover? (v0.10.1)

    python3 paying_for_nature.py                 all of it (about 45 min on 2 cores)
    python3 paying_for_nature.py --quick         a rough look
    python3 paying_for_nature.py --keep-numbers  no new search for numbers that fit
    python3 paying_for_nature.py --redraw        tables and figure from saved results

Leaves, in Global Governance Frameworks, reward restored nature once it has been checked, and a
charge on the use of nature pays for them. We compare them with limits on use, with pay for
promises, with paid restoration work and with a charge that is shared out to everyone. All of
it in places where we take more than nature can give (see living_nature.py).
"""
import argparse
import copy
import csv
import os

import numpy as np

import check
from calibrate import LEAVES, NATURE, fits
from coupling import nature
from coupling.world import World
from living_nature import SOCIETIES, alone, fitting as earlier_numbers
from run import rank_correlation
from sick_pay import build
from unpaid_care import in_parallel, run_for
from who_decides import middle

FITTING = "leaves_numbers.csv"
RANGES = {"appetite_spread": (0.2, 0.8), "pay_pull": (0.1, 1.0), "signers_take": (0.0, 1.0),
          "results_pull": (0.1, 0.8), "overclaim": (0.0, 3.0), "measure_error": (0.0, 0.1),
          "leakage": (0.0, 0.6), "charge_response": (0.13, 0.58), "restore_gain": (0.0, 0.2)}

# what the numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "forest loss avoided by paying": (0.54, 0.35, 0.75,
        "4.2% against 9.1% of the trees lost in two years, 121 villages in Uganda, by lot "
        "(Jayachandran et al. 2017)"),
    "share who signed up": (0.32, 0.15, 0.50, "a little under a third (the same)"),
    "share of the pay for something real": (0.20, 0.08, 0.50,
        "16% of all carbon credits, 25% of those for forests left standing (Probst et al. 2024)"),
}


def repeat_uganda(numbers, seed):
    """Forest owners are paid for two years to leave their trees. Nobody nearby cuts more."""
    setting = (1.5, 0.55, 2, 0.3, 120)                   # pressure, how alive, years, poor, places
    calm = {**numbers, "weather": 0.0, "leakage": 0.0}
    _, free = alone(calm, seed, "none", *setting)
    w, paid = alone(calm, seed, "none", *setting, leaves="deeds", leaves_budget=1.0)

    def loss(past):
        return (past[0][1] - past[-1][1]).mean()
    return dict(zip(EVIDENCE, [1 - loss(paid) / loss(free), w.signed_up,
                               w.leaves_spared / max(w.leaves_claimed, 1e-9)]))


def _try(job):
    return repeat_uganda(*job)


def search(jobs, draws=24, keep=2):
    """Numbers about paying, for each combination where we take more than nature can give."""
    r = np.random.default_rng(101)
    base = [(i, x) for i, x in enumerate(earlier_numbers(200)) if x["nature_room"] < 1]
    work = [({**x, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for i, x in base for _ in range(draws)]
    found = in_parallel(_try, work, jobs, 8)
    good = [all(fits(f, EVIDENCE).values()) for f in found]
    print(f"{sum(good)} of {len(work)} combinations fit the trial in Uganda and carbon credits")
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["society"] + LEAVES + ["= " + k for k in EVIDENCE])
        for i, _ in base:
            mine = [j for j, (_, place) in enumerate(work) if place == i and good[j]][:keep]
            for j in mine:
                out.writerow([i] + [f"{work[j][0][k]:.5g}" for k in LEAVES]
                             + [f"{found[j][k]:.4f}" for k in EVIDENCE])


def leaves_rows(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    return [rows[i] for i in np.unique(np.linspace(0, len(rows) - 1, most).astype(int))]


def fitting(most):
    """Numbers for each combination, and which society it is (they keep their luck)."""
    base = earlier_numbers(200)
    return [({**base[int(row["society"])], **{k: row[k] for k in LEAVES}}, int(row["society"]))
            for row in leaves_rows(most)]


# ---- fifty years ---------------------------------------------------------------------------------
YEARS, LATE, PEOPLE = 50, 25, 1000
LIMITS = {"nature_rule": "both"}
CHARGE = {"nature_charge": 0.5}                          # using nature costs half as much again
LEAVES_WAY = {**CHARGE, "charge_to": "leaves", "leaves": "results"}
WAYS = {
    "nothing": {},
    "limits": LIMITS,
    "pay for promises": {"leaves": "deeds"},
    "pay for results": {"leaves": "results"},
    "paid restoration": {"restore_budget": 0.01},
    "charge, shared out": CHARGE,
    "high charge, shared out": {"nature_charge": 3.0},
    "Leaves": LEAVES_WAY,
    "limits and charge": {**LIMITS, **CHARGE},
    "limits and Leaves": {**LIMITS, **LEAVES_WAY},
    "late: gentle limits": {**LIMITS, "gentle_limits": True},
    "late: Leaves": LEAVES_WAY,
    "late: both": {**LIMITS, "gentle_limits": True, **LEAVES_WAY},
}
ELSEWHERE = ["nothing", "limits", "Leaves", "limits and Leaves"]      # in the other societies
PLACES = ["Swedish-like", "hardly any safety net", "basic income"]
NOTES = ["waters", "forests", "goods", "secure", "unwell", "reward", "charge", "sparing",
         "real share", "users' reward"]


def fifty_years(w, way):
    """One row per year, one column per name in NOTES."""
    late = way.startswith("late")
    w.s = w.s.with_changes(nature=True, **({} if late else WAYS[way]))
    nature.start(w)
    years = np.zeros((YEARS, len(NOTES)))
    for year in range(YEARS):
        if late and year == LATE:
            w.s = w.s.with_changes(**WAYS[way])
        for _ in range(12):
            w.one_month()
            value = w.output * w.price
            years[year] += [*w.alive.mean(axis=1), w.output / w.n, w.secure().mean(),
                            w.unwell.mean(), w.leaves_due.sum() / value, w.charge_paid / value,
                            w.signed_up, w.leaves_spared / max(w.leaves_claimed, 1e-9),
                            w.leaves_due.sum() / w.users.size / w.price]
    return years / 12, [w.books_error, w.goods_error]


def _one(job):
    """One society, one combination: eleven calm years, then fifty with each way."""
    name, numbers, seed = job
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), 132)
    empty = np.full((YEARS, len(NOTES)), np.nan), [0.0, 0.0]
    return tuple(zip(*(fifty_years(copy.deepcopy(w), way)
                       if name == PLACES[0] or way in ELSEWHERE else empty for way in WAYS)))


MEASURED = [1, 10]                                       # years between measurements


def what_is_paid_for(job):
    """Nature and its users alone, paid for results. How much of the reward is for recovery that
    the reward brought about, for recovery that would have come anyway, and for mistakes in
    the measuring? (The studies of carbon credits ask the same.)"""
    numbers, seed = job
    place = (1 / numbers["nature_room"], numbers["nature_now"], YEARS)
    w, paid = alone(numbers, seed, "none", *place, leaves="results", leaves_budget=1.0)
    _, free = alone(numbers, seed, "none", *place)
    r, shares = np.random.default_rng(220_000 + seed), []

    def recovered(past, error=0.0):
        better = np.maximum(0, np.diff(past, axis=0) + error * past[1:])
        return (better * w.nature_size).sum()
    for every in MEASURED:
        paid_then, free_then = paid[::12 * every], free[::12 * every]
        error = r.normal(0, numbers["measure_error"], paid_then[1:].shape)
        total = recovered(paid_then, error) or np.nan          # nothing recovered at all
        shares.append([recovered(paid_then) / total, recovered(free_then) / total])
    return shares


SAVED = "v0101_scores.npz"


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs)
    sets = fitting(12 if a.quick else a.combinations)
    found = in_parallel(_one, [(name, numbers, i) for numbers, i in sets for name in PLACES],
                        a.jobs, 1)
    years, errors = (np.array(x).reshape(len(sets), len(PLACES), *np.shape(x[0]))
                     for x in zip(*found))
    np.savez_compressed(SAVED, years=years.astype(np.float32), errors=errors,
                        paid_for=in_parallel(what_is_paid_for, sets, a.jobs, 4),
                        numbers=[[s[k] for k in NATURE + LEAVES] for s, _ in sets])


# ---- tables and figure ---------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name. One value per combination."""
    def __init__(self, z):
        self.z = z

    def by_year(self, way, what, place=PLACES[0]):
        found = self.z["years"][:, PLACES.index(place), list(WAYS).index(way)]
        if what == "nature":
            return found[:, :, :2].mean(axis=2)
        return found[:, :, NOTES.index(what)]

    def of(self, way, what, place=PLACES[0], first=YEARS - 10, last=YEARS):
        return self.by_year(way, what, place)[:, first:last].mean(axis=1)

    def worn_down(self, way, place=PLACES[0]):
        return self.of(way, "nature", place) < 0.3

    def security_lost(self, way, place=PLACES[0]):
        """Are ten in a hundred fewer secure than with limits from the start?"""
        return self.of("limits", "secure", place) - self.of(way, "secure", place) > 0.10


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.10.1: paying for nature, fifty years\n"
        f"{len(z['numbers'])} combinations of numbers that fit Sweden, fisheries, forests, a trial "
        "in Uganda and carbon credits,\nall of them with less nature than we take; "
        f"{PEOPLE} people. Simulated. Medians, with the middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = np.nanmax(z["errors"], axis=(0, 1, 2))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    out("\nDOES IT RESEMBLE REAL PAYMENTS?")
    rows = leaves_rows(len(z["numbers"]))
    for name, (found, low, high, source) in EVIDENCE.items():
        ours = middle(np.array([x["= " + name] for x in rows]), 1, "{:.2f}")
        out(f"  {name:<37}{ours:<22}found {found:g} (we accept {low:g} to {high:g})\n"
            f"  {'':<37}{source}")

    def table(ways, place):
        out(f"  {'':<25}{'nature alive':<18}{'worn down':<11}{'insecure':<10}"
            f"{'goods, first ten':<24}{'goods, last ten':<24}{'reward':<9}charge")
        for way in ways:
            nothing = [r.of("nothing", "goods", place, *when) for when in ((0, 10), (40, 50))]
            change = [middle(r.of(way, "goods", place, *when) / base - 1, 100)
                      for when, base in zip(((0, 10), (40, 50)), nothing)]
            alive = middle(r.of(way, "nature", place), 100, "{:.0f}")
            out(f"  {way:<25}{alive:<18}{r.worn_down(way, place).mean():<11.0%}"
                f"{r.security_lost(way, place).mean():<10.0%}{change[0]:<24}{change[1]:<24}"
                f"{np.median(r.of(way, 'reward', place, 0)):<9.1%}"
                f"{np.median(r.of(way, 'charge', place, 0)):.1%}")
    out("\nTHE SWEDISH-LIKE SOCIETY")
    table(WAYS, PLACES[0])
    out("  nature alive in the last ten of fifty years, %; shares of the combinations: worn down = "
        "nature below 30%\n  alive, insecure = 10 in 100 fewer are secure than with limits; goods: "
        "change in % from doing nothing;\n  reward and charge: share of the value of all output, "
        "average over the years. Late = after 25 years")
    out("  Secure in the first ten years, change in points from doing nothing:")
    for way in ("limits", "charge, shared out", "Leaves", "limits and Leaves"):
        change = r.of(way, "secure", first=0, last=10) - r.of("nothing", "secure", first=0, last=10)
        out(f"    {way:<23}{middle(change, 100, '{:+.2f}')}")
    each = middle(r.of("Leaves", "users' reward", first=0), 1, "{:.2f}")
    out(f"  Leaves give each user {each} months of basic need a month, on average")
    for place in PLACES[1:]:
        out(f"\n{place.upper()}")
        table(ELSEWHERE, place)

    out("\nWHAT DOES THE REWARD ADD? Nature alive in the last ten years, points")
    for a, b in (("Leaves", "charge, shared out"), ("Leaves", "nothing"), ("Leaves", "limits"),
                 ("limits and charge", "limits"), ("limits and Leaves", "limits and charge"),
                 ("pay for results", "nothing"),
                 ("pay for promises", "nothing"), ("paid restoration", "nothing"),
                 ("high charge, shared out", "limits"), ("late: Leaves", "nothing"),
                 ("late: both", "late: gentle limits")):
        gap = r.of(a, "nature") - r.of(b, "nature")
        out(f"  {a:<25}compared with {b:<22}{middle(gap, 100):<24}more in {(gap > 0).mean():.0%}")

    gain = z["numbers"][:, len(NATURE) + LEAVES.index("restore_gain")]
    for text, among in (("hardly helps (as in the studies)", gain < 0.05), ("does", gain > 0.15)):
        gap = (r.of("paid restoration", "nature") - r.of("nothing", "nature"))[among]
        out(f"  paid restoration, if such work {text}: {middle(gap, 100)}")

    out("\nWHAT DOES A REWARD FOR RESULTS PAY FOR? Nature and its users alone")
    for i, every in enumerate(MEASURED):
        real, anyway = z["paid_for"][:, i, 0], z["paid_for"][:, i, 1]
        out(f"  measured every {'year' if every == 1 else f'{every} years':<10}"
            f"real recovery {middle(real, 100, '{:.0f}')}%, which would have come anyway "
            f"{middle(anyway, 100, '{:.0f}')}%; the rest is mistakes in the measuring")
    promises = r.of("pay for promises", "real share", first=5)
    out(f"  pay for promises: {middle(promises, 100, '{:.0f}')}% is for something really spared")

    out("\nWHICH NUMBERS MATTER MOST? Rank correlation with nature alive after fifty years")
    names = NATURE + LEAVES
    for way in ("Leaves", "limits and Leaves", "charge, shared out", "pay for promises"):
        link = [rank_correlation(z["numbers"][:, i], r.of(way, "nature"))
                for i in range(len(names))]
        top = np.argsort(-np.abs(link))[:6]
        out(f"  {way:<20}" + ", ".join(f"{names[i]} {link[i]:+.2f}" for i in top))


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, green, grey = "#257de0", "#b93c07", "#2e8540", "#6b6b6b"
    r = Results(z)
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 6.2))

    def bars(ax, shown, values, colors, title, label):
        y = np.arange(len(shown))
        ax.barh(y, values, 0.62, color=colors)
        for i, value in enumerate(values):
            ax.text(value + 0.02 * max(values), i, f"{value:.0f}", va="center", fontsize=7.5)
        ax.set(yticks=y, yticklabels=shown, ylim=(len(shown) - 0.5, -0.5), xlabel=label,
               xlim=(0, 1.15 * max(values)))
        ax.set_title(title)

    def risk(way):
        return 100 * r.worn_down(way).mean()
    shown = {"nothing": "Nothing", "pay for promises": "Pay for promises",
             "pay for results": "Pay for results",
             "charge, shared out": "Charge on use,\nshared out",
             "Leaves": "Leaves: charge\nand reward", "limits": "Limits",
             "limits and Leaves": "Limits\nand Leaves"}
    bars(axes[0, 0], shown.values(), [risk(w) for w in shown],
         [red, grey, grey, grey, green, blue, blue], "a  Risk that nature is worn down",
         "% of the versions of the model")

    ax, year = axes[0, 1], np.arange(1, YEARS + 1)
    for way, text, color, style in (("nothing", "Nothing", red, "-"),
                                    ("charge, shared out", "Charge", grey, "--"),
                                    ("Leaves", "Leaves", green, "-"),
                                    ("limits", "Limits", blue, "-")):
        y = 100 * (r.by_year(way, "nature") < 0.3).mean(axis=0)
        ax.plot(year, y, color=color, ls=style, lw=1.8)
        ax.text(YEARS + 1, y[-1], text, color=color, va="center", fontsize=7.5)
    ax.set(xlabel="years", ylabel="% of the versions of the model", xlim=(0, YEARS), ylim=(0, 40))
    ax.set_title("b  The same risk, year by year")

    real = [100 * np.median(r.of("pay for promises", "real share", first=5)),
            *(100 * np.nanmedian(z["paid_for"][:, i, 0]) for i in (0, 1))]
    bars(axes[1, 0], ["Promises", "Results, measured\nevery year",
                      "Results, measured\nevery 10 years"], real, green,
         "c  How much of a reward is for something real", "% of the money")
    late = {"nothing": "Nothing", "late: Leaves": "Leaves", "late: gentle limits": "Gentle limits",
            "late: both": "Both", "limits": "Limits\n25 years earlier"}
    bars(axes[1, 1], late.values(), [risk(w) for w in late], [red, green, grey, grey, blue],
         "d  If we wait 25 years: risk of worn nature", "% of the versions of the model")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2.5, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=200)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use leaves_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v0101_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v0101_leaves.png")
