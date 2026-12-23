"""How does a society get from one system to another? (v0.11.2)

    python3 changing_systems.py            all of it (about 35 min on 2 cores)
    python3 changing_systems.py --quick    a rough look
    python3 changing_systems.py --redraw   tables and figure from saved results

Until now we have compared finished systems. Here a society changes its rules while people live in
it: all at once, for everyone a little at a time, or in one place at a time. New payments fail at
first. A reform may stop halfway. And in one society volunteers help while people wait, which may
make the call for reform weaker.

The predictions were written down before anything was run: see PREDICTIONS_v0112.md.
"""
import argparse
import copy
import os

import numpy as np

import check
import paper_nine_again
from coupling import changeover
from coupling.rules import rules_for
from coupling.settings import CHOICES
from coupling.world import World
from trusting import SOCIETIES, begin, fitting
from unpaid_care import build, in_parallel, run_for
from who_decides import middle

PEOPLE, MONTHS, STEPS = 1000, 360, 10
NET, SWEDEN, BASIC = "hardly any safety net", "Swedish-like", "basic income"
JOURNEYS = {"to a basic income": (SWEDEN, BASIC), "to a safety net": (NET, SWEDEN),
            "taking it away": (SWEDEN, NET)}
# name: how, and what is special about it
ROUTES = {
    "no reform": ("stay", {}),
    "all at once": ("once", {}),
    "everyone a little": ("steps", {}),
    "a place at a time": ("places", {}),
    "... the old goes first": ("steps", {"new_waits": 1}),
    "... the new comes first": ("steps", {"old_stays": 1}),
    "everyone a little, stops at 2": ("steps", {"stops": 2}),
    "everyone a little, stops at 5": ("steps", {"stops": 5}),
    "... and back if prices run away": ("careful", {}),
    "all at once, undone if so": ("once", {"undo": 1}),
    "... but not before year three": ("once", {"undo": 3}),
    "a place at a time, stops at 5": ("places", {"stops": 5}),
    "all at once, no mistakes": ("once", {"errors": False}),
    "everyone a little, no mistakes": ("steps", {"errors": False}),
    "a place at a time, no mistakes": ("places", {"errors": False}),
}
WAYS = [("to a basic income", r) for r in ROUTES] + [("to a safety net", r) for r in ROUTES] + [
    ("to a safety net", "... protection first"), ("to a safety net", "... protection last"),
    ("taking it away", "all at once, no mistakes"),
    ("taking it away", "everyone a little, no mistakes")]
MORE = {"... protection first": ("steps", {"switch": 0.05}),      # care for all, the job kept ...
        "... protection last": ("steps", {"switch": 1.0})}
CHANGE = {"change_errors": (0.10, 0.45), "change_learning": (0.2, 0.5), "change_scale": (0.0, 1.0),
          "relief": (0.3, 1.0), "relief_reach": (0.2, 0.8), "years_needed": (5, 30)}

# reform that needs people to call for it
RELIEF = {
    "no volunteers": {"relief": 0.0},
    "volunteers": {"relief_calms": 0.25},
    "volunteers who tell": {"relief_calms": 0.0},
    "calms half": {"relief_calms": 0.5},
    "calms most": {"relief_calms": 0.75},
    "calms all": {"relief_calms": 1.0},
    "calms all, for ten years": {"relief_calms": 1.0, "ends": 120},
    "volunteers, never any reform": {"relief_calms": 1.0, "push": 0.0},
}
SEEN = ["secure", "unwell", "in work", "trust", "lacks", "goods", "tax", "inflation",
        "hurt by it", "helped by it", "how far"]


def draw(count):
    """Numbers about change for each combination, spread evenly over their ranges."""
    r = np.random.default_rng(112)
    return [dict(zip(CHANGE, x)) for x in np.stack(
        [low + (high - low) * (r.permutation(count) + r.random(count)) / count
         for low, high in CHANGE.values()], axis=1)]


def note(row, w, twin):
    """Add this month to a row: one value per name in SEEN."""
    secure = w.secure()
    row += [secure.mean(), w.unwell.mean(), w.employed.mean(), w.trust.mean(),
            np.minimum(w.shortfall, 1).mean(), w.output / w.n, w.tax, 1200 * w.inflation,
            (twin & ~secure).mean(), (secure & ~twin).mean(), 0.0]


def goals(numbers, start, goal):
    """The settings to go from and to. Taxes and prices are left to find their own way."""
    a, b = build_like(numbers, start), build_like(numbers, goal)
    return {k: getattr(b, k) for k in CHOICES if k != "tax" and getattr(a, k) != getattr(b, k)}


def build_like(numbers, society):
    return build(numbers, sick_leave=True, **SOCIETIES[society])


def use(w, settings, tax):
    """New rules, and the tax that is expected to pay for them."""
    w.s, w.rules = settings, rules_for(settings)
    w.tax = float(np.clip(w.tax + tax, 0, max(w.s.tax_max, w.s.tax)))


RUNS_AWAY, CALM = 0.08, 0.05                # price rises in a year: too much, and calm again


def travel(w, new, tax, how, twin=None, **more):
    """Thirty years, with a reform that starts at once. One row per quarter."""
    errors, stops = more.get("errors", True), more.get("stops", STEPS)
    old, everyone = w.s, np.ones(w.n, bool)
    if not errors:
        old, new = old.with_changes(change_errors=0.0), new.with_changes(change_errors=0.0)
        w.s = old
    order = np.random.default_rng(252_000 + w.seed).permutation(w.n_regions)
    rows, secure = np.zeros((MONTHS // 3, len(SEEN))), np.zeros((MONTHS, w.n), bool)
    far, prices = 0.0, [w.price]
    for month in range(MONTHS):
        year = month // 12
        step = None
        rise = prices[-1] / prices[-13] - 1 if month >= 12 else 0.0
        if month == 0 and how == "once":
            use(w, new, tax)
            far, step = 1.0, (everyone, 1.0)
        elif far and month % 12 == 0 and more.get("undo", 99) <= year <= STEPS \
                and how == "once" and rise > RUNS_AWAY:
            use(w, old, -tax)
            far, step = 0.0, (everyone, 1.0)
        elif how == "careful" and month % 12 == 0:
            goes = -0.2 if rise > RUNS_AWAY else 0.1 if rise < CALM else 0.0
            goes = float(np.clip(far + goes, 0, 1)) - far
            if abs(goes) > 1e-9:
                far = round(far + goes, 6)
                use(w, changeover.between(old, new, far), tax * goes)
                step = (everyone, abs(goes))
        elif how == "steps" and month % 12 == 0 and year < stops + more.get("new_waits", 0) \
                + more.get("old_stays", 0):
            far = min(year + 1, stops) / STEPS
            give = np.clip(year + 1 - more.get("new_waits", 0), 0, stops) / STEPS
            take = np.clip(year + 1 - more.get("old_stays", 0), 0, stops) / STEPS
            use(w, changeover.between(old, new, give, take, more.get("switch", 0.5)),
                tax / STEPS if year < stops else 0.0)
            step = (everyone, 1 / STEPS)
        elif how == "places" and month % 12 == 0 and year < stops:
            if year == 0:
                w.old_s, w.old_rules = old, rules_for(old)
                w.moved = np.zeros(w.n, bool)
            use(w, new, tax / STEPS)
            now = w.region == order[year]
            w.moved = w.moved | now
            far, step = (year + 1) / STEPS, (now, 1.0)
            if w.moved.all():
                w.old_s = w.old_rules = None
        w.one_month()
        prices.append(w.price)
        if step:                               # those who now have a new payment to wait for
            changeover.payments_fail(w, *step, year)
        secure[month] = w.secure()
        note(rows[month // 3], w, secure[month] if twin is None else twin[month])
        rows[month // 3, -1] += far
    return rows / 3, secure


def called_for(w, new, tax, years_needed, ends=None, push=1.0):
    """Each year a step, the larger the more hardship there is to see and the less it is calmed."""
    old, far = w.s, 0.0
    need = 1 - w.secure().mean()
    rows = np.zeros((MONTHS // 3, len(SEEN)))
    nobody = np.zeros(w.n, bool)
    for month in range(MONTHS):
        if ends is not None and month == ends:
            old, new = old.with_changes(relief=0.0), new.with_changes(relief=0.0)
            w.s = w.s.with_changes(relief=0.0)
        if month % 12 == 0 and month > 0 and push > 0 and far < 1:
            step = min(1 - far, push * changeover.pressure(w, need) / years_needed)
            far += step
            use(w, changeover.between(old, new, far), tax * step)
            w.one_month()
            changeover.payments_fail(w, ~nobody, step, month // 12)
        else:
            w.one_month()
        note(rows[month // 3], w, nobody)
        rows[month // 3, -1] += far
    return rows / 3


def one(job):
    """All routes, for one combination of numbers."""
    (numbers, seed), change = job
    years_needed = change["years_needed"]
    change = {k: v for k, v in change.items() if k != "years_needed"}
    settled, taxes = {}, {}
    for name in (NET, SWEDEN, BASIC):
        w = begin(run_for(World(build_like(numbers, name), PEOPLE, seed), 132),
                  **{k: v for k, v in change.items() if k != "relief"})
        w.comes_for_help = np.random.default_rng(251_000 + seed).random(w.n) \
            < change["relief_reach"]
        paid = []
        for month in range(120):
            w.one_month()
            paid.append(w.tax)
        settled[name], taxes[name] = w, np.mean(paid[-60:])
    out, wrong, twins = [], 0.0, {}
    for journey, route in WAYS:
        start, goal = JOURNEYS[journey]
        w = copy.deepcopy(settled[start])
        new = w.s.with_changes(**goals(numbers, start, goal))
        how, more = {**ROUTES, **MORE}[route]
        twin = twins.get(start) if how != "stay" else None
        rows, secure = travel(w, new, taxes[goal] - taxes[start], how, twin, **more)
        if how == "stay":
            twins[start] = secure
        out.append(rows)
        wrong = max(wrong, w.books_error, w.goods_error)
    relief = []
    for name, more in RELIEF.items():
        w = copy.deepcopy(settled[NET])
        w.s = w.s.with_changes(relief=more.get("relief", change["relief"]),
                               relief_calms=more.get("relief_calms", 0.0))
        new = w.s.with_changes(**goals(numbers, NET, SWEDEN))
        relief.append(called_for(w, new, taxes[SWEDEN] - taxes[NET], years_needed,
                                 more.get("ends"), more.get("push", 1.0)))
        wrong = max(wrong, w.books_error, w.goods_error)
    return np.array(out), np.array(relief), wrong


# ---- which protection, and does the start have to be so expensive? Looked into afterwards --------
PROTECTIONS = {"health care for all": {"care_for_all": True},
               "the job kept when ill": {"job_kept_when_ill": True},
               "the ill need not search": {"exempt_unwell": True}}
CLOSER = ["no reform", "ten steps, all protection last"] + [
    f"... {name} first" for name in PROTECTIONS] + [
    "all at once", "... paid for from the start", "... and undone if prices run away"]
START_TAX = 0.13                             # what the tax rises by anyway in the first years


def look_closer(job):
    """The journey to a safety net again: security over thirty years, how much prices rise in the
    first two, and how far the reform gets."""
    (numbers, seed), change = job
    change = {k: v for k, v in change.items() if k.startswith("change")}
    settled, taxes = {}, {}
    for name in (NET, SWEDEN):
        w = begin(run_for(World(build_like(numbers, name), PEOPLE, seed), 132), **change)
        paid = []
        for _ in range(120):
            w.one_month()
            paid.append(w.tax)
        settled[name], taxes[name] = w, np.mean(paid[-60:])
    tax = taxes[SWEDEN] - taxes[NET]
    out = []
    for name in CLOSER:
        w = copy.deepcopy(settled[NET])
        new = w.s.with_changes(**goals(numbers, NET, SWEDEN))
        how, more, extra = "steps", {"switch": 1.0}, 0.0
        for protection, choice in PROTECTIONS.items():
            if protection in name:
                w.s = w.s.with_changes(**choice)
                w.rules = rules_for(w.s)
        if name == "no reform":
            how, more = "stay", {}
        elif name in CLOSER[-3:]:
            how, more = "once", {"undo": 1} if "undone" in name else {}
            extra = 0.0 if name == "all at once" else START_TAX
        rows, _ = travel(w, new, tax + extra, how, None, **more)
        out.append([rows[:, 0].mean(), rows[:8, SEEN.index("inflation")].mean() / 100,
                    rows[-1, -1]])
    return np.array(out)


SAVED = "v0112_scores.npz"


def run_all(a):
    most = 12 if a.quick else 100
    combinations, change = fitting(most), draw(most)
    routes, relief, wrong = zip(*in_parallel(one, list(zip(combinations, change)), a.jobs))
    closer = in_parallel(look_closer, list(zip(combinations, change))[:40], a.jobs)
    np.savez_compressed(SAVED, closer=np.array(closer), routes=np.array(routes, np.float32),
                        relief=np.array(relief, np.float32), errors=np.array(wrong),
                        change=[[x[k] for k in CHANGE] for x in change])


# ---- tables and figure --------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name. Years are counted from 1."""
    def __init__(self, z):
        self.routes, self.relief, self.change = z["routes"], z["relief"], z["change"]

    def on(self, journey, route, what="secure", first=1, last=30):
        """Average over some years, one value per combination, in points of 100."""
        rows = self.routes[:, WAYS.index((journey, route)), 4 * (first - 1):4 * last]
        return 100 * rows[:, :, SEEN.index(what)].mean(axis=1)

    def curve(self, journey, route, what="secure"):
        return 100 * np.median(
            self.routes[:, WAYS.index((journey, route)), :, SEEN.index(what)], axis=0)

    def tips(self, journey, route):
        """The economy tips over: far fewer secure in the end than without any reform."""
        return self.on(journey, route, "secure", 21) < self.on(
            journey, "no reform", "secure", 21) - 10

    def waiting(self, name, what="secure", first=1, last=30):
        rows = self.relief[:, list(RELIEF).index(name), 4 * (first - 1):4 * last]
        return 100 * rows[:, :, SEEN.index(what)].mean(axis=1)

    def with_risk(self, journey, risk):
        """Everyone a little, if each year there is a risk that the reform stops where it is."""
        known = np.stack([self.on(journey, r) for r in (
            "no reform", "everyone a little, stops at 2", "everyone a little, stops at 5",
            "everyone a little")])
        done = [1]                                   # the first step is always taken
        while done[-1] < STEPS:
            done.append(done[-1] + 1)
        values = [np.array([np.interp(k, [0, 2, 5, STEPS], x) for x in known.T]) for k in done]
        chance = [(1 - risk) ** (k - 1) * (risk if k < STEPS else 1) for k in done]
        return sum(c * v for c, v in zip(chance, values))

    def half_way(self, journey, route):
        """Years until half of the change in security has come."""
        start = {"taking it away": "to a basic income"}.get(journey, journey)
        gap = np.median(self.routes[:, WAYS.index((journey, route)), :, 0]
                        - self.routes[:, WAYS.index((start, "no reform")), :, 0], axis=0)
        full = gap[-20:].mean()
        return (np.argmax(gap / full >= 0.5) + 1) / 4


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.11.2: from one system to another\n"
        f"{len(r.routes)} combinations that fit Sweden and what is known about trust. Simulated. "
        "Medians, middle 90% in\nbrackets. Secure = needs met, a home and no unpaid rent, "
        "of 100 people.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    out(f"  in these societies: books and goods balance to {z['errors'].max():.0e}")
    for journey in list(JOURNEYS)[:2]:
        out(f"\n{journey.upper()}: from {JOURNEYS[journey][0]} to {JOURNEYS[journey][1]}")
        out(f"  {'':<34}{'secure, all 30 years':<26}{'year 1':<8}{'year 5':<8}{'year 10':<9}"
            f"{'last ten':<10}{'tips over':<11}hurt, years 1-5")
        for way, route in WAYS:
            if way != journey or (way == "to a safety net" and " goes first" in route) or (
                    way == "to a safety net" and "comes first" in route):
                continue                     # nothing is taken away there
            out(f"  {route:<34}{middle(r.on(way, route), 1, '{:.1f}'):<26}" + "".join(
                f"{np.median(r.on(way, route, 'secure', y, y)):<{8 + (y == 10)}.1f}"
                for y in (1, 5, 10))
                + f"{np.median(r.on(way, route, 'secure', 21)):<10.1f}"
                f"{100 * r.tips(way, route).mean():<11.0f}"
                f"{np.median(r.on(way, route, 'hurt by it', 1, 5)):.1f}")
        out("  tips over: % of combinations where at least 10 fewer are secure at last than "
            "without reform")
        out("  hurt: insecure in a month when they would have been secure without the reform")
        for route in ("no reform", "all at once", "everyone a little"):
            out(f"    {route:<20}" + "   ".join(
                f"{what} {np.median(r.on(journey, route, what, 1, 3)):.0f}, then "
                f"{np.median(r.on(journey, route, what, 21)):.0f}"
                for what in ("tax", "in work", "goods", "unwell", "trust")))
        out("    (years 1-3, then years 21-30)")
        first = r.routes[:, WAYS.index((journey, "all at once")), :12, SEEN.index("inflation")]
        out("    prices, all at once, % a year, quarter by quarter: "
            + " ".join(f"{x:.0f}" for x in np.median(first, axis=0)))
        for route in ("all at once, undone if so", "... but not before year three",
                      "... and back if prices run away"):
            end = r.on(journey, route, "how far", 30)
            out(f"    {route:<34}not carried through in {100 * (end < 99).mean():.0f}% of cases")

    out("\nPAIRS, all thirty years, points of 100 (above zero: the first is better)")
    for journey, a, b in (
            ("to a basic income", "all at once", "everyone a little"),
            ("to a basic income", "a place at a time", "everyone a little"),
            ("to a basic income", "... the old goes first", "everyone a little"),
            ("to a safety net", "all at once", "everyone a little"),
            ("to a safety net", "a place at a time", "everyone a little"),
            ("to a safety net", "... protection first", "... protection last"),
            ("to a safety net", "all at once", "... protection first")):
        gap = r.on(journey, a) - r.on(journey, b)
        out(f"  {journey:<20}{a:<24}against {b:<22}{middle(gap, 1, '{:+.1f}'):<24}"
            f"better in {100 * (gap > 0).mean():.0f}%")

    out(f"\nLOOKED INTO AFTERWARDS: building a safety net, {len(z['closer'])} combinations")
    out(f"  {'':<38}{'secure, 30 years':<26}{'prices, % a year, years 1-2':<30}carried through")
    for i, name in enumerate(CLOSER):
        secure, prices, far = z["closer"][:, i].T
        out(f"  {name:<38}{middle(secure, 100, '{:.1f}'):<26}{100 * np.median(prices):<30.0f}"
            + ("" if name == "no reform" else f"{100 * (far > 0.99).mean():.0f}%"))

    out("\nIF A SLOW REFORM CAN BE STOPPED: secure, all thirty years, everyone a little")
    for journey in list(JOURNEYS)[:2]:
        out(f"  {journey:<20}" + "   ".join(
            f"{risk:.0%} a year: {np.median(r.with_risk(journey, risk)):.1f}"
            for risk in (0, 0.02, 0.05, 0.10, 0.20))
            + f"   (all at once: {np.median(r.on(journey, 'all at once')):.1f})")

    out("\nUP AND DOWN: years until half of the change has come, all at once")
    out(f"  building a safety net {r.half_way('to a safety net', 'all at once, no mistakes'):.1f}, "
        f"taking it away {r.half_way('taking it away', 'all at once, no mistakes'):.1f}")
    for route in ("all at once, no mistakes", "everyone a little, no mistakes"):
        out(f"  taking it away, {route:<34}" + "  ".join(
            f"year {y}: {np.median(r.on('taking it away', route, 'secure', y, y)):.1f}"
            for y in (1, 3, 5, 10, 20, 30)))

    out("\nVOLUNTEERS WHILE PEOPLE WAIT, and a reform that comes faster the more it is called for")
    out(f"  {'':<32}{'secure, 30 years':<26}{'go without, % of need':<24}"
        "reform done, year 10   year 20")
    for name in RELIEF:
        out(f"  {name:<32}{middle(r.waiting(name), 1, '{:.1f}'):<26}"
            f"{middle(r.waiting(name, 'lacks'), 1, '{:.1f}'):<24}"
            f"{np.median(r.waiting(name, 'how far', 10, 10)):<23.0f}"
            f"{np.median(r.waiting(name, 'how far', 20, 20)):.0f}%")
    for what, sign in (("secure", 1), ("lacks", -1)):
        out(f"  better than no volunteers, {what}, by points of 100 (share of cases)")
        for name in ("volunteers who tell", "volunteers", "calms half", "calms most", "calms all"):
            gain = sign * (r.waiting(name, what) - r.waiting("no volunteers", what))
            out(f"    {name:<22}{np.median(gain):+.1f} ({100 * (gain > 0).mean():.0f}%)")


def draw_figure(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, orange, grey, green = "#257de0", "#b93c07", "#c98500", "#6b6b6b", "#15803d"
    r = Results(z)
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.2))
    year = np.arange(1, MONTHS // 3 + 1) / 4
    looks = {"no reform": ("No reform", grey, ":"), "all at once": ("All at once", blue, "-"),
             "everyone a little": ("Everyone a little, ten steps", orange, "-"),
             "a place at a time": ("A place at a time", green, "--"),
             "... protection first": ("Ten steps, protection first", red, "-")}
    for ax, journey, title, low in (
            (axes[0, 0], "to a safety net", "a  Building a safety net", 60),
            (axes[0, 1], "to a basic income", "b  From Swedish-style rules to a basic income", 88)):
        for route, (text, color, line) in looks.items():
            if (journey, route) in WAYS:
                ax.plot(year, r.curve(journey, route), color=color, ls=line, lw=1.7, label=text)
        ax.set(xlim=(0, 30), ylim=(low, 101), xlabel="years", ylabel="secure, % of people")
        ax.legend(frameon=False, fontsize=7, loc="lower right",
                  bbox_to_anchor=(1, 0.17 if low == 60 else 0.02))
        ax.set_title(title)
    ax = axes[1, 0]
    names = {"all at once": "Carried\nthrough",
             "all at once, undone if so": "Undone if\nprices rise",
             "... but not before year three": "... but not\nbefore\nyear three"}
    for shift, journey, text, color in ((-0.2, "to a safety net", "Safety net", red),
                                        (0.2, "to a basic income", "Basic income", blue)):
        for i, route in enumerate(names):
            value = 100 - 100 * (r.on(journey, route, "how far", 30) < 99).mean()
            ax.bar(i + shift, value, 0.36, color=color, label=text if i == 0 else None)
            ax.text(i + shift, value + 1.5, f"{value:.0f}", ha="center", va="bottom", fontsize=7)
    ax.set(xticks=range(3), xticklabels=list(names.values()), ylim=(0, 128),
           ylabel="reform still there after 30 years, %", yticks=range(0, 101, 25))
    ax.legend(frameon=False, fontsize=7, loc="upper right", ncol=2)
    ax.set_title("c  All at once, with or without giving up")
    ax = axes[1, 1]
    shown = {"no volunteers": "No\nvolun-\nteers", "volunteers who tell": "They\nalso\ntell",
             "volunteers": "Calm\na\nquarter", "calms half": "Calm\nhalf",
             "calms all": "Calm\nit all", "volunteers, never any reform": "No\nreform\never"}
    for i, name in enumerate(shown):
        value = np.median(r.waiting(name, "lacks"))
        ax.bar(i, value, 0.6, color=grey if i == 0 else green if i < 4 else orange)
        ax.text(i, value + 0.2, f"{value:.1f}", ha="center", va="bottom", fontsize=7)
    ax.set(xticks=range(len(shown)), xticklabels=list(shown.values()),
           ylabel="go without, % of what is needed")
    ax.set_title("d  Volunteers while people wait")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2.5, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v0112_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
        both()
        paper_nine_again.report(both)
    draw_figure(saved, "v0112_change.png")
