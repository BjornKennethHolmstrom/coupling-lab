"""A local currency for care: does it help those who carry most, and what does it cost? (v0.9.1)

    python3 care_currency.py             all of it (about 10 min on 2 cores)
    python3 care_currency.py --quick     a rough look
    python3 care_currency.py --redraw    tables and figure from saved results

Hearts come from the Global Governance Frameworks, where they are part of a basic income: people
get some of it in Hearts, spend them on care from local providers, and the providers can exchange
them for ordinary money. Nobody has tried them. We try that design and a few others in a society
like Sweden, next to plain public care for the same money.
"""
import argparse
import os

import numpy as np

import check
from calibrate import HEARTS
from coupling.world import World
from run import rank_correlation
from third_way import FREE
from unpaid_care import KEPT, build, fitting, in_parallel, run_for
from who_decides import middle

# what we know too little about: every combination gets its own value, evenly spread (volunteers:
# spread by size, as many between 0.2 and 1% as between 1 and 5%)
RANGES = {"hand_over": (0.3, 0.7), "asks_for_help": (0.3, 0.9), "volunteers": (0.002, 0.05),
          "volunteer_hours": (0.015, 0.05), "hearts_take": (0.1, 0.6), "hearts_trust": (0.0, 0.3),
          "hearts_quality": (0.6, 1.0), "hearts_rate": (1.0, 1.8), "hearts_running": (0.2, 1.0)}
PEOPLE = 2000                             # about as many as in one local economy (BAZ)

ON = {"hearts": True}
TO_CARERS = {**ON, "hearts_to": "carers"}
BASIC = {**FREE, "withdrawal": 0.0, "benefit": 0.0, "tax": 0.4}
SOCIETIES = {
    "Swedish-like": {},
    "to everyone": ON,
    "to everyone, passed on": {**ON, "hearts_gifts": 0.10},
    "to carers": TO_CARERS,
    "to those who carry most": {**ON, "hearts_to": "heavy"},
    "to carers, pay kept": {**TO_CARERS, "hearts_count": False},
    "... 30% of pay in money": {**TO_CARERS, "hearts_count": False, "hearts_money": 0.3},
    "... no money, only credits": {**TO_CARERS, "hearts_count": False, "hearts_money": 0.0},
    "more public elder care": {"elder_care": 0.60},
    "Hearts and public care": {**ON, "hearts_to": "heavy", "hearts_count": False,
                               "elder_care": 0.60},
    "to everyone, 0.5% decay": {**ON, "hearts_decay": 0.005},
    "basic income in money": {**BASIC, "guarantee": 0.95},
    "... 30% of it in Hearts": {**BASIC, "guarantee": 0.95 * 0.7, **ON, "hearts_count": False,
                                "hearts_amount": "30%"},
    "... 30% less, no Hearts": {**BASIC, "guarantee": 0.95 * 0.7},
}
GROUPS = ["everyone", "helps much", "first parent", "helpers for pay"]
PER_PERSON = ["pay", "income", "care", "too long days", "unwell", "secure", "in work",
              "Hearts saved"]
WHOLE = ["unpaid care", "public money", "output", "tax", "Hearts issued", "Hearts used",
         "Hearts saved", "help wanted", "help by volunteers", "help by jobless", "care cost",
         "helpers", "homeless", "savings"]


def draw_numbers(count, seed=91):
    """One value of each unknown per combination, evenly spread over its range."""
    r = np.random.default_rng(seed)
    sets = []
    places = np.stack([(r.permutation(count) + r.random(count)) / count for _ in HEARTS], 1)
    for row in places:
        one = {}
        for k, x in zip(HEARTS, row):
            low, high = RANGES[k]
            one[k] = low * (high / low) ** x if k == "volunteers" else low + (high - low) * x
        sets.append(one)
    return sets


def settings(name, numbers):
    s = dict(SOCIETIES[name])
    if s.get("hearts_amount") == "30%":      # worth 30% of the basic income, at what help costs
        s["hearts_amount"] = 0.95 * 0.3 / (numbers["hearts_rate"]
                                           * (1 + numbers["hearts_running"]))
    return build(numbers, **s)


def _one(job):
    """One society, one combination: eleven years to settle, then five to look at."""
    name, numbers, seed = job
    w = run_for(World(settings(name, numbers), PEOPLE, seed), 132)
    people, whole = [], []
    for _ in range(60):
        w.one_month()
        with_child = w.couple_with_children & (w.life >= 120) & (w.life < 300)
        groups = [np.ones(w.n, bool), ~with_child & (w.kin_need * 0.55 >= 11 / 40),
                  with_child & w.first, w.hearts_gross > 0]
        care = w.care_load + w.on_leave
        values = [w.wage * w.hours, w.income / w.price, care, w.overload > 0.05, w.unwell,
                  w.secure(), w.employed | w.in_jg, w.hearts]
        people.append([[v[g].mean() if g.any() else np.nan for v in values] for g in groups])
        n, h = w.n, w.hearts_work
        public = (w.support_cost + w.jg_cost + w.hearts_money_cost + w.services_cost) / w.price
        whole.append([care.mean(), public / n, w.output / n, w.tax, w.hearts_issued / n,
                      w.hearts_used / n, w.hearts.mean(), w.hearts_wanted / n,
                      w.hearts_kindly.mean(), h[~w.employed].sum() / n,
                      w.care_cost / w.price / n, (h > 0).mean(), w.homeless.mean(),
                      np.median(w.savings) / w.price])
    people = np.ma.masked_invalid(people).mean(axis=0).filled(np.nan)     # some months: nobody
    return people, np.mean(whole, axis=0), np.array([w.books_error, w.goods_error])


SAVED = "v091_scores.npz"


def run_all(a):
    base, _ = fitting(12 if a.quick else a.combinations)
    sets = [{**numbers, **new} for numbers, new in zip(base, draw_numbers(len(base)))]
    found = in_parallel(_one, [(name, numbers, i) for i, numbers in enumerate(sets)
                               for name in SOCIETIES], a.jobs, 4)
    shape = (len(sets), len(SOCIETIES))
    people, whole, errors = (np.array(x).reshape(*shape, *np.shape(x[0])) for x in zip(*found))
    np.savez_compressed(SAVED, people=people, whole=whole, errors=errors,
                        unknown=[[s[k] for k in HEARTS] for s in sets],
                        elder_care_cost=[s["elder_care_cost"] for s in sets])


# ---- tables and figure -------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.z, self.names = z, list(SOCIETIES)

    def of(self, name, group, value):
        return self.z["people"][:, self.names.index(name), GROUPS.index(group),
                                PER_PERSON.index(value)]

    def whole(self, name, value):
        return self.z["whole"][:, self.names.index(name), WHOLE.index(value)]

    def change(self, name, group, value, than="Swedish-like"):
        return self.of(name, group, value) - self.of(than, group, value)

    def relief(self, name, group="everyone"):
        """Hours of unpaid care a week that someone else has taken over."""
        return -40 * self.change(name, group, "care")

    def hours_for_money(self, name, among=slice(None)):
        """Hours of relief for each month of basic need that the public spends more."""
        money = self.whole(name, "public money") - self.whole("Swedish-like", "public money")
        care = -self.change(name, "everyone", "care")
        return 160 * care[among].sum() / money[among].sum()

    def if_dear_or_cheap(self, name):
        """The same, in the third of the combinations where we assumed that an hour of help
        costs most, and in the third where it costs least."""
        rate, running, quality = (self.z["unknown"][:, HEARTS.index("hearts_" + k)]
                                  for k in ("rate", "running", "quality"))
        price = self.z["elder_care_cost"] if name == "more public elder care" else \
            rate * (SOCIETIES[name].get("hearts_money", 1) + running) / quality
        third = np.quantile(price, [1 / 3, 2 / 3])
        return (self.hours_for_money(name, price > third[1]),
                self.hours_for_money(name, price < third[0]))


CURRENCIES = [n for n, s in SOCIETIES.items() if s.get("hearts")]


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.9.1: a local currency for care (Hearts), next to plain public care\n"
        f"{len(z['people'])} combinations of numbers that fit Sweden, six trials and the care "
        f"figures, each with its own\nguess about Hearts; {PEOPLE} people. Simulated. Medians, "
        "with the middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    books, goods = z["errors"].max(axis=(0, 1))
    out(f"  the same with Hearts: books balance to {books:.0e}, goods used beyond goods made "
        f"{goods:.0e}")

    out("\nWHERE DO THE HEARTS GO? Hours a week per adult")
    out(f"  {'':<28}{'handed out':>11}{'used':>22}{'used, %':>9}{'helpers':>9}"
        f"{'by jobless':>11}{'for credits':>12}{'saved, months':>15}")
    for name in CURRENCIES:
        issued = r.whole(name, "Hearts issued")
        used = np.maximum(r.whole(name, "Hearts used"), 1e-9)
        out(f"  {name:<28}{np.median(issued) * 40:>11.2f}{middle(used, 40, '{:.2f}'):>22}"
            f"{np.median(used / issued):>9.0%}{np.median(r.whole(name, 'helpers')):>9.1%}"
            f"{np.median(r.whole(name, 'help by jobless') / used):>11.0%}"
            f"{np.median(r.whole(name, 'help by volunteers') / used):>12.1%}"
            f"{np.median(r.whole(name, 'Hearts saved') / issued):>15.0f}")
    out("  helpers = share of adults who help in a month; saved = months of handing out that lie "
        "unused")

    out("\nWHO IS HELPED? Hours of care a week taken over by others")
    for name in r.names[1:]:
        out(f"  {name:<28}helps a relative much {middle(r.relief(name, 'helps much'), 1):>21}; "
            f"parent who does most {middle(r.relief(name, 'first parent'), 1):>20}")

    out("\nWHAT ELSE CHANGES? From the Swedish-like society")
    for name in r.names[1:]:
        pay = r.of(name, "helps much", "pay") / r.of("Swedish-like", "helps much", "pay") - 1
        made = r.whole(name, "output") / r.whole("Swedish-like", "output") - 1
        out(f"  {name}")
        out(f"      helps much: earnings {middle(pay, 100)}%, too long days "
            f"{middle(r.change(name, 'helps much', 'too long days'), 100)}, unwell "
            f"{middle(r.change(name, 'helps much', 'unwell'), 100)}")
        out(f"      everyone: secure {middle(r.change(name, 'everyone', 'secure'), 100)}, unwell "
            f"{middle(r.change(name, 'everyone', 'unwell'), 100)}, output {middle(made, 100)}%, "
            f"tax {np.median(r.whole(name, 'tax')):.0%}")

    out("\nWHAT DOES IT COST? Hours of relief for one month of basic need in public money")
    out(f"  {'':<28}{'all':>5}{'if help is dear':>18}{'if it is cheap':>17}")
    for name in ("to everyone", "to carers", "to those who carry most", "to carers, pay kept",
                 "... 30% of pay in money", "more public elder care"):
        dear, cheap = r.if_dear_or_cheap(name)
        out(f"  {name:<28}{r.hours_for_money(name):>5.0f}{dear:>18.0f}{cheap:>17.0f}")
    out("  All public spending is counted: help, matching, public care and support. Dear and "
        "cheap =\n  the third of the combinations where we assumed the highest and the lowest "
        "price of an hour")
    out("  Hearts that helpers have saved, in hours: " + "; ".join(
        f"{name} {middle(r.of(name, 'helpers for pay', 'Hearts saved'), 160, '{:.0f}')}"
        for name in ("to carers, pay kept", "... 30% of pay in money")))

    out("\nHEARTS AS PART OF A BASIC INCOME")
    for name in ("basic income in money", "... 30% of it in Hearts", "... 30% less, no Hearts"):
        out(f"  {name:<28}secure {middle(r.of(name, 'everyone', 'secure'), 100, '{:.1f}')}%, "
            f"homeless {np.median(r.whole(name, 'homeless')):.2%}, public money "
            f"{np.median(r.whole(name, 'public money')):.2f}, helps much: relief "
            f"{middle(r.relief(name, 'helps much'), 1)};\n{'':<30}breaks down (secure below 85%) "
            f"in {(r.of(name, 'everyone', 'secure') < 0.85).mean():.0%} of the combinations")

    out("\nWHICH GUESSES MATTER MOST? Rank correlation with hours used (Hearts to carers)")
    used = r.whole("to carers", "Hearts used")
    found = [(rank_correlation(z["unknown"][:, i], used), k) for i, k in enumerate(HEARTS)]
    for value, k in sorted(found, key=lambda x: -abs(x[0]))[:5]:
        out(f"  {k:<20}{value:+.2f}")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, light = "#257de0", "#b93c07", "#b9c0c8"
    r = Results(z)
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(7.2, 6.2),
                                         gridspec_kw={"width_ratios": [1, 1.05]})

    # a: handed out and used
    shown = {"to everyone": "To everyone", "to those who carry most": "To those who\ncarry most",
             "... no money, only credits": "Only credits,\nno money",
             "... 30% of it in Hearts": "30% of a\nbasic income"}
    y = np.arange(len(shown))
    issued = [np.median(r.whole(n, "Hearts issued")) * 40 for n in shown]
    used = [np.median(r.whole(n, "Hearts used")) * 40 for n in shown]
    a.barh(y - 0.19, issued, 0.36, color=light, label="handed out")
    a.barh(y + 0.19, used, 0.36, color=blue, label="used")
    for i in y:
        a.text(issued[i] + 0.08, i - 0.19, f"{issued[i]:.1f}", va="center")
        a.text(used[i] + 0.08, i + 0.19, f"{used[i]:.1f}" if used[i] > 0.05 else "nearly none",
               va="center")
    a.set(yticks=y, yticklabels=shown.values(), ylim=(3.6, -0.5), xlim=(0, max(issued) * 1.15),
          xlabel="hours a week per adult")
    a.legend(frameon=False, loc="center right", handlelength=1.2)
    a.set_title("a  Many Hearts lie unused")

    # b: who gets help
    shown = {"to everyone": "Hearts to everyone", "to those who carry most": "Hearts to those\n"
             "who carry most", "more public elder care": "More public\nelder care",
             "Hearts and public care": "Both"}
    y = np.arange(len(shown))
    for shift, group, colour, text in ((-0.19, "helps much", red, "helps a relative much"),
                                       (0.19, "first parent", blue, "parent who does most")):
        hours = [np.median(r.relief(n, group)) for n in shown]
        b.barh(y + shift, hours, 0.36, color=colour, label=text)
        for i in y:
            b.text(hours[i] + 0.12, i + shift, f"{hours[i]:.1f}", va="center")
    b.set(yticks=y, yticklabels=shown.values(), ylim=(3.6, -1.6), xlim=(0, 11),
          xlabel="hours of care a week taken over by others")
    b.legend(frameon=False, loc="upper right", handlelength=1.2)
    b.set_title("b  Who gets relief?")

    # c: what an hour costs
    shown = {"to everyone": "Hearts to everyone", "to those who carry most": "Hearts to those\n"
             "who carry most", "... 30% of pay in money": "Helpers get 30%\nin money",
             "more public elder care": "More public\nelder care"}
    for i, name in enumerate(shown):
        low, high = r.if_dear_or_cheap(name)
        mid = r.hours_for_money(name)
        c.barh(i, mid, 0.5, color=red if "public" in name else blue)
        c.plot([low, high], [i, i], color="#333333", lw=1.2)
        c.text(high + 2, i, f"{mid:.0f}", va="center")
    c.set(yticks=range(len(shown)), yticklabels=shown.values(), ylim=(3.6, -0.5),
          xlabel="hours of relief for one month of basic need\n(lines: if help is dear or cheap)")
    c.set_title("c  What public money buys")

    # d: a basic income partly in Hearts
    shown = {"basic income in money": "All in\nmoney", "... 30% of it in Hearts": "30% in\nHearts",
             "... 30% less, no Hearts": "30% less,\nno Hearts"}
    for i, name in enumerate(shown):
        x = 100 - r.of(name, "everyone", "secure") * 100
        low, mid, high = np.quantile(x, [0.25, 0.5, 0.75])
        d.bar(i, mid, 0.5, color=blue if i == 1 else light)
        d.plot([i, i], [low, high], color="#333333", lw=1.2)
        d.text(i + 0.06, high + 0.08, f"{mid:.1f}", ha="left")
    d.set(xticks=range(3), xticklabels=shown.values(),
          ylabel="basic needs not securely met (%)")
    d.set_title("d  A basic income partly in Hearts")
    for ax in (a, b, c, d):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=1.5, h_pad=2)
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
    with open("v091_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v091_care_currency.png")
