"""The first page of an atlas: the same setbacks, in the same lives, under eight sets of rules.
(v0.9.2)

    python3 atlas.py             all of it (about 14 min on 2 cores)
    python3 atlas.py --quick     a rough look
    python3 atlas.py --redraw    tables and figure from saved results

Each society has been tried before, but in different versions of the model and with different
questions. Here all of them meet the same five setbacks. Every setback runs in a twin world:
the same people with the same luck, with and without it. The difference is what it did.
"""
import argparse
import copy
import json
import os

import numpy as np

import check
from care_currency import BASIC, ON, draw_numbers
from coupling import shocks
from coupling.world import World
from unpaid_care import build, fitting, in_parallel, run_for
from who_decides import JOBS, PLANS, middle

SOCIETIES = {
    "Swedish-like": {},
    "stricter demands": {"exempt_unwell": False, "sanction_months": 3},
    "families carry the care": {"preschool": False, "leave_pay": 0.0, "elder_care": 0.10},
    "Housing First": {"home_first": True},
    "Hearts to carers": {**ON, "hearts_to": "heavy", "hearts_count": False},
    "own word is enough": PLANS,
    "job guarantee": JOBS,
    "full basic income": {**BASIC, "guarantee": 0.95},
}
# what happens, and to whom it can happen
SETBACKS = {
    "job loss": lambda w: w.employed & ~w.on_leave,
    "illness": lambda w: ~w.unwell,
    "care need": lambda w: w.kin_need == 0,          # a relative needs 25 hours of help a week
    "lost home": lambda w: ~w.homeless,
    "recession": lambda w: w.employed & ~w.on_leave,     # the same job loss, but in a year when
}                                                    # one job in ten goes and everyone saves
EFFECTS = ["not secure", "ill or exhausted", "not in work", "too long days", "income lost",
           "others in trouble", "public money", "not secure, third year", "ill, third year",
           "not secure, no savings", "ill, no savings"]
LEVELS = ["secure", "unwell", "in work", "too long days", "output", "public money"]
PEOPLE, MONTHS = 2000, 36


def state(w):
    """How everyone is doing this month: one column per kind of trouble, and income."""
    return np.stack([~w.secure(), w.unwell, ~(w.employed | w.in_jg), w.overload > 0.05,
                     -w.income / w.price, ~w.secure() | w.unwell], axis=1).astype(float)


def public_money(w):
    return (w.support_cost + w.jg_cost + w.hearts_money_cost + w.services_cost) / w.price


def follow(w):
    """Three years: each person's months of trouble, the last year of it, and public money."""
    months, last, money = 0, 0, 0
    for month in range(MONTHS):
        w.one_month()
        now = state(w)
        months, money = months + now, money + public_money(w)
        last = last + now * (month >= MONTHS - 12)
    return months, last, money


def _one(job):
    """One society, one combination: eleven calm years, then each setback in a world of its own."""
    name, numbers, seed = job
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), 132)
    lot = np.random.default_rng(180_000 + seed).random(PEOPLE)
    poor = w.savings < w.price                       # less than a month of basic need
    calm = copy.deepcopy(w)
    without, last_without, money_without = follow(calm)
    effects = []
    for setback, can_happen in SETBACKS.items():
        shaken = copy.deepcopy(w)
        hit = can_happen(w) & (lot < (0.10 if setback == "recession" else 0.05))
        if not hit.any():                            # nobody has a job to lose, for example
            effects.append([np.nan] * len(EFFECTS))
            continue
        shocks.hit(shaken, {"lost home": "eviction", "recession": "job loss"}.get(
            setback, setback), hit)
        if setback == "recession":
            shocks.hit(shaken, "slump", None)
        months, last, money = follow(shaken)
        more, late = months - without, last - last_without
        effects.append([*more[hit, :5].mean(axis=0), more[~hit, 5].sum() / hit.sum(),
                        (money - money_without) / hit.sum(), *late[hit, :2].mean(axis=0),
                        *(more[hit & poor, :2].mean(axis=0) if (hit & poor).any()
                          else (np.nan, np.nan))])
    levels = without.mean(axis=0) / MONTHS
    return (effects, [1 - levels[0], levels[1], 1 - levels[2], levels[3], calm.output / calm.n,
                      money_without / MONTHS / calm.n], [calm.books_error, calm.goods_error])


SAVED = "v092_scores.npz"


def run_all(a):
    base, _ = fitting(12 if a.quick else a.combinations)
    sets = [{**numbers, **new} for numbers, new in zip(base, draw_numbers(len(base)))]
    found = in_parallel(_one, [(name, numbers, i) for i, numbers in enumerate(sets)
                               for name in SOCIETIES], a.jobs, 4)
    effects, levels, errors = (np.array(x).reshape(len(sets), len(SOCIETIES), *np.shape(x[0]))
                               for x in zip(*found))
    np.savez_compressed(SAVED, effects=effects, levels=levels, errors=errors)


class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.names = z, list(SOCIETIES)

    def effect(self, name, setback, what):
        x = self.z["effects"][:, :, list(SETBACKS).index(setback), EFFECTS.index(what)]
        x = x[np.isfinite(x).all(axis=1)]            # leave out those where nobody could be hit
        return x[:, self.names.index(name)]

    def level(self, name, what):
        return self.z["levels"][:, self.names.index(name), LEVELS.index(what)]


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.9.2: the same setbacks under eight sets of rules\n"
        f"{len(z['effects'])} combinations of numbers that fit Sweden, six trials and the care "
        f"figures; {PEOPLE} people.\nSimulated. Medians, with the middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = z["errors"].max(axis=(0, 1))
    out(f"  in these societies: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    usable = np.isfinite(z["effects"]).all(axis=1)
    out("  combinations where somebody could be hit in every society: " + ", ".join(
        f"{s} {usable[:, i, 0].sum()} ({usable[:, i, -1].sum()} without savings)"
        for i, s in enumerate(SETBACKS)))

    out("\nBEFORE ANYTHING HAPPENS")
    out(f"  {'':<25}" + "".join(f"{h:>15}" for h in LEVELS))
    for name in r.names:
        out(f"  {name:<25}" + "".join(
            f"{np.median(r.level(name, h)):>15{'.2f' if h in LEVELS[4:] else '.1%'}}"
            for h in LEVELS))
    out("  output and public money per person, in months of basic need a month")

    for what in EFFECTS:
        unit = "months of basic need" if what in ("public money", "income lost") else \
            "months (of 12)" if "third year" in what else "months (of 36)"
        out(f"\nMORE {what.upper()}: {unit} per person hit")
        out(f"  {'':<25}" + "".join(f"{s:>22}" for s in SETBACKS))
        for name in r.names:
            cells = [middle(r.effect(name, s, what), 1, "{:.1f}") for s in SETBACKS]
            out(f"  {name:<25}" + "".join(f"{cell:>22}" for cell in cells))
    out("\n  others in trouble = not secure, ill or exhausted, among people who were not hit;\n"
        "  no savings = the same setback for those with less than a month of basic need saved")

    out("\nHOW SURE ARE THE DIFFERENCES? Share of combinations with less than the Swedish-like")
    for what in EFFECTS[:5]:
        out(f"  {what:<27}" + "".join(f"{s:>12}" for s in SETBACKS))
        for name in r.names[1:]:
            less = [(r.effect(name, s, what) < r.effect(r.names[0], s, what)).mean()
                    for s in SETBACKS]
            out(f"    {name:<25}" + "".join(f"{share:>12.0%}" for share in less))


SHOWN = {"not secure": "Months without secure basics",
         "ill or exhausted": "Months ill or exhausted",
         "income lost": "Income lost, in months of basic need",
         "too long days": "Months of too long days"}


def draw(z, path):
    """The figure for the site: four small tables, darker = more."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    shades = LinearSegmentedColormap.from_list("red", ["#fdf6f2", "#e08a4f", "#8a2a05"])
    r = Results(z)
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.4), sharex=True, sharey=True)
    for ax, letter, (what, title) in zip(axes.flat, "abcd", SHOWN.items()):
        table = np.array([[np.median(r.effect(name, s, what)) for s in SETBACKS]
                          for name in r.names])
        top = table.max()
        ax.imshow(np.clip(table, 0, None), cmap=shades, vmin=0, vmax=top, aspect="auto")
        for (i, j), value in np.ndenumerate(table):
            ax.text(j, i, "0" if abs(value) < 0.05 else f"{value:.1f}", ha="center", va="center",
                    color="white" if value > 0.62 * top else "#222222")
        ax.set(xticks=range(len(SETBACKS)), yticks=range(len(r.names)),
               xticklabels=[s.replace(" ", "\n") for s in SETBACKS],
               yticklabels=[n[0].upper() + n[1:] for n in r.names])
        ax.tick_params(length=0)
        ax.spines[:].set_visible(False)
        ax.set_title(f"{letter}  {title}")
    fig.tight_layout(w_pad=1.5, h_pad=1.5)
    fig.savefig(path)
    plt.close(fig)


def for_the_site(z, path):
    """The medians, for the table on the website."""
    r = Results(z)
    table = {s: {name: {what: round(float(np.median(r.effect(name, s, what))), 1) + 0.0
                        for what in SHOWN} for name in r.names} for s in SETBACKS}
    with open(path, "w") as f:
        json.dump(table, f, indent="\t")
        f.write("\n")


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
    with open("v092_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v092_atlas.png")
    for_the_site(saved, "v092_atlas.json")
