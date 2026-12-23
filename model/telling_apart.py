"""Can a rough start be told from a real failure while it happens? (v0.11.3)

    python3 telling_apart.py            all of it (about 35 min on 2 cores)
    python3 telling_apart.py --quick    a rough look
    python3 telling_apart.py --redraw   tables and figure from saved results

Five reforms, some of which go wrong in some of the societies. Each is carried through, and also
undone after one, two, three and five years. So we know afterwards what a government should have
done, and can ask which signs it could have seen in time.

The predictions were written down before anything was run: see PREDICTIONS_v0113.md.
"""
import argparse
import copy

import numpy as np

import real_reforms
from changing_systems import BASIC, MONTHS, NET, SEEN, SWEDEN, build_like, draw, goals, note, use
from coupling import changeover
from coupling.world import World
from trusting import begin, fitting
from unpaid_care import in_parallel, run_for

PEOPLE, QUARTERS, BEFORE = 1000, MONTHS // 3, 4
REFORMS = {                    # from, to, what is different, the share of the tax that is planned
    "a safety net": (NET, SWEDEN, {}, 1.0),
    "a basic income": (SWEDEN, BASIC, {}, 1.0),
    "... a third larger": (SWEDEN, BASIC, {"guarantee": 1.25}, 1.0),
    "... that nobody has paid for": (SWEDEN, BASIC, {}, 0.0),
    "... from hardly any safety net": (NET, BASIC, {}, 1.0),
}
UNDONE = [1, 2, 3, 5]             # years after the start
WAYS = ["carried through"] + [f"undone after {y}" for y in UNDONE]


def live(w, months, rows, first):
    """Live on for some months, and write down what can be seen, by quarter."""
    nobody = np.zeros(w.n, bool)
    for month in range(first, first + months):
        w.one_month()
        note(rows[month // 3], w, nobody)


def one(job):
    """All reforms, for one combination of numbers and one draw of luck."""
    (numbers, seed), change = job
    change = {k: v for k, v in change.items() if k.startswith("change")}
    settled, taxes, before, stays = {}, {}, {}, {}
    for name in (NET, SWEDEN, BASIC):
        w = begin(run_for(World(build_like(numbers, name), PEOPLE, seed), 132), **change)
        paid, rows = [], [[] for _ in range(40)]
        for month in range(120):
            w.one_month()
            paid.append(w.tax)
            note(rows[month // 3], w, np.zeros(w.n, bool))
        settled[name], taxes[name] = w, np.mean(paid[-60:])
        before[name] = np.array(rows[-BEFORE:]).reshape(BEFORE, 3, -1).mean(axis=1)
    for name in (NET, SWEDEN):
        rows = [[] for _ in range(QUARTERS)]
        live(copy.deepcopy(settled[name]), MONTHS, rows, 0)
        stays[name] = np.array(rows).reshape(QUARTERS, 3, -1).mean(axis=1)
    out, start_of = np.zeros((len(REFORMS), len(WAYS), QUARTERS, len(SEEN)), np.float32), []
    for i, (start, goal, more, paid_for) in enumerate(REFORMS.values()):
        w = copy.deepcopy(settled[start])
        old, everyone = w.s, np.ones(w.n, bool)
        new = old.with_changes(**{**goals(numbers, start, goal), **more})
        tax = (taxes[goal] - taxes[start]) * paid_for
        use(w, new, tax)
        rows, at, fails = [[] for _ in range(QUARTERS)], 0, True
        for j, year in enumerate(UNDONE + [None]):
            until = MONTHS if year is None else 12 * year
            if fails:                               # the first month, when new payments may fail
                w.one_month()
                changeover.payments_fail(w, everyone, 1.0, 0)
                note(rows[0], w, ~everyone)
                at, fails = 1, False
            live(w, until - at, rows, at)
            at = until
            if year is not None:                    # the same society, but the reform is undone
                back, rest = copy.deepcopy(w), copy.deepcopy(rows)
                use(back, old, -tax)
                live(back, MONTHS - at, rest, at)
                out[i, j + 1] = np.array(rest).reshape(QUARTERS, 3, -1).mean(axis=1)
        out[i, 0] = np.array(rows).reshape(QUARTERS, 3, -1).mean(axis=1)
        start_of.append(start)
    return out, np.array([before[s] for s in start_of]), np.array([stays[s] for s in start_of])


# ---- looked into afterwards: trimming instead of undoing ----------------------------------------
TRIMMED, LESS = [1, 2, 3], 0.8                 # after so many years, to this share of the money


def trim(job):
    """The basic incomes again, with the same luck, but made a fifth smaller after some years."""
    (numbers, seed), change = job
    change = {k: v for k, v in change.items() if k.startswith("change")}
    settled, taxes = {}, {}
    for name in (NET, SWEDEN, BASIC):
        w = begin(run_for(World(build_like(numbers, name), PEOPLE, seed), 132), **change)
        paid = []
        for _ in range(120):
            w.one_month()
            paid.append(w.tax)
        settled[name], taxes[name] = w, np.mean(paid[-60:])
    out = np.zeros((len(REFORMS), len(TRIMMED), QUARTERS, len(SEEN)), np.float32)
    for i, (start, goal, more, paid_for) in enumerate(REFORMS.values()):
        if goal != BASIC:
            continue
        w = copy.deepcopy(settled[start])
        everyone = np.ones(w.n, bool)
        new = w.s.with_changes(**{**goals(numbers, start, goal), **more})
        use(w, new, (taxes[goal] - taxes[start]) * paid_for)
        rows, at = [[] for _ in range(QUARTERS)], 1
        w.one_month()
        changeover.payments_fail(w, everyone, 1.0, 0)
        note(rows[0], w, ~everyone)
        for j, year in enumerate(TRIMMED):
            live(w, 12 * year - at, rows, at)
            at = 12 * year
            other, rest = copy.deepcopy(w), copy.deepcopy(rows)
            use(other, new.with_changes(guarantee=LESS * new.guarantee), 0.0)
            live(other, MONTHS - at, rest, at)
            out[i, j] = np.array(rest).reshape(QUARTERS, 3, -1).mean(axis=1)
    return out


SAVED, TRIMS = "v0113_signs.npz", "v0113_trims.npz"


def jobs(quick):
    count, lucks = (6, 1) if quick else (129, 2)
    base, change = fitting(count), draw(count)
    return [((numbers, seed + 10_000 * luck), c) for luck in range(lucks)
            for (numbers, seed), c in zip(base, change)], list(range(len(base))) * lucks


def run_trims(a):
    work, combination = jobs(a.quick)
    work = work[:len(set(combination))]                       # the first draw of luck is enough
    np.savez_compressed(TRIMS, trims=np.array(in_parallel(trim, work, a.jobs)))


def run_all(a):
    work, combination = jobs(a.quick)
    runs, before, stays = zip(*in_parallel(one, work, a.jobs))
    np.savez_compressed(SAVED, runs=np.array(runs), before=np.array(before, np.float32),
                        stays=np.array(stays, np.float32), combination=combination)


# ---- which signs tell? --------------------------------------------------------------------------
WATCHED = {"inflation": "prices rise", "tax": "taxes", "in work": "in work", "secure": "secure",
           "lacks": "go without", "unwell": "unwell", "goods": "goods made", "trust": "trust"}
TIMES = [0.5, 1, 1.5, 2, 3, 5]                 # years after the start
TIPS = 0.10                                    # as in v0.11.2: 10 fewer of 100 secure at last


class Runs:
    """Saved runs. First index: society and luck, then reform."""
    def __init__(self, z):
        self.runs, self.before, self.stays = z["runs"], z["before"], z["stays"]
        self.group = np.repeat(z["combination"], len(REFORMS))
        self.reform = np.tile(np.arange(len(REFORMS)), len(self.runs))
        last = np.s_[..., -40:, SEEN.index("secure")]
        gap = self.runs[last].mean(-1) - self.stays[last].mean(-1)[:, :, None]
        self.wrong = (gap < -TIPS).reshape(-1, len(WAYS))        # by way: carried through, undone
        self.secure = self.runs[..., SEEN.index("secure")].mean(-1).reshape(-1, len(WAYS))

    def sign(self, what, kind, years):
        """What can be seen after some years. `now`: the last half year against the year before the
        reform. `direction`: the later half of the time that has passed (two years at most)
        against the earlier half."""
        q, k = int(4 * years), SEEN.index(what)
        x = self.runs[:, :, 0, :q, k]
        if kind == "now":
            return (x[..., -2:].mean(-1) - self.before[..., k].mean(-1)).ravel()
        w = min(q, 8)
        return (x[..., q - w // 2:].mean(-1) - x[..., q - w:q - w // 2].mean(-1)).ravel()


def pairs_right(sign, wrong, reform):
    """Of all pairs of the same reform, one that goes wrong and one that does not: in how large a
    share is the sign higher where it goes wrong? 0.5 is a coin toss."""
    right = pairs = 0.0
    for i in np.unique(reform):
        bad, good = sign[wrong & (reform == i)], sign[~wrong & (reform == i)]
        if len(bad) and len(good):
            gap = bad[:, None] - good[None]
            right += (gap > 0).sum() + 0.5 * (gap == 0).sum()
            pairs += gap.size
    return right / pairs if pairs else np.nan


FOLDS = 10


def parts(r):
    """Ten parts of the societies. What is learned from nine is tried on the tenth."""
    for k in range(FOLDS):
        yield r.group % FOLDS != k


def judge(r):
    """In how many pairs is each sign right, in societies that it was not learned from?"""
    wrong, out = r.wrong[:, 0], {}
    for what in WATCHED:
        for kind in ("now", "direction"):
            row = []
            for years in TIMES:
                s, turned = r.sign(what, kind, years), np.zeros(len(wrong))
                for learn in parts(r):
                    way = 1 if pairs_right(s[learn], wrong[learn], r.reform[learn]) >= 0.5 else -1
                    turned[~learn] = way * s[~learn]
                row.append(pairs_right(turned, wrong, r.reform))
            out[what, kind] = row
    return out


# ---- a government that uses them ----------------------------------------------------------------
def yearly_rise(r, year):
    """How much prices rose in the last year, as a share."""
    return r.runs[:, :, 0, 4 * year - 4:4 * year, SEEN.index("inflation")].mean(-1).ravel() / 100


def outcome(r, way, who):
    """What happens if each society follows the way it is given (0 = carried through)."""
    i, bad = np.flatnonzero(who), r.wrong[who, 0]
    got, back = r.secure[i, way[who]], way[who] > 0
    return dict(secure=100 * got.mean(), worst=100 * np.quantile(got, 0.05),
                undone=100 * back[~bad].mean(), saved=100 * (~r.wrong[i, way[who]])[bad].mean(),
                wrong=100 * r.wrong[i, way[who]].mean())


def best_limit(r, year, act, learn):
    """The sign and the limit that would have given the most security in some of the societies.
    `act`: the security of each if something is done, against `stay` if nothing is."""
    best, stay = (-1.0,), r.secure[:, 0]
    for what in WATCHED:
        for kind in ("now", "direction"):
            s = r.sign(what, kind, year)
            for sign in (1, -1):
                for limit in np.quantile(sign * s[learn], np.linspace(0.5, 0.995, 34)):
                    got = np.where(sign * s > limit, act, stay)[learn].mean()
                    if got > best[0]:
                        best = (got, what, kind, sign, limit)
    return best[1:]


def governments(r):
    """Rules for when to turn back. Limits are learned from nine tenths, tried on the tenth."""
    n, everyone = len(r.reform), np.ones(len(r.reform), bool)
    ways, limits = {"never turns back": np.zeros(n, int)}, {}
    for name, first in (("impatient: prices rise by over 8% a year", 1),
                        ("... but waits until year three", 3)):
        way = np.zeros(n, int)
        for j, year in enumerate(UNDONE, 1):
            if year >= first:
                way[(way == 0) & (yearly_rise(r, year) > 0.08)] = j
        ways[name] = way
    ways["prices rise faster in year two than in year one"] = np.where(
        r.sign("inflation", "direction", 2) > 0, UNDONE.index(2) + 1, 0)
    for j, year in enumerate(UNDONE, 1):
        way = np.zeros(n, int)
        for learn in parts(r):
            what, kind, sign, limit = best_limit(r, year, r.secure[:, j], learn)
            way[~learn] = np.where(sign * r.sign(what, kind, year) > limit, j, 0)[~learn]
        ways[f"looks once, at the best single sign, year {year}"] = way
        limits[year] = best_limit(r, year, r.secure[:, j], everyone)
    ways["knows the future"] = np.argmax(r.secure, axis=1)
    return {k: outcome(r, way, everyone) for k, way in ways.items()}, limits


def how_sure(r, what, kind, years, draws=300):
    """Middle 90% of a sign's score if other societies had been drawn."""
    s, wrong = r.sign(what, kind, years), r.wrong[:, 0]
    luck, groups = np.random.default_rng(0), np.unique(r.group)
    where = [np.flatnonzero(r.group == g) for g in groups]
    scores = []
    for _ in range(draws):
        i = np.concatenate([where[g] for g in luck.integers(0, len(groups), len(groups))])
        score = pairs_right(s[i], wrong[i], r.reform[i])
        scores.append(max(score, 1 - score))
    return 100 * np.quantile(scores, [0.05, 0.95])


def trimming(r, trims):
    """Trim instead of undo: the four basic incomes, the first draw of luck."""
    n = trims.shape[0]
    basic = np.array([goal == BASIC for _, goal, _, _ in REFORMS.values()])
    who = np.zeros(len(r.reform), bool)
    who[:n * len(REFORMS)] = np.tile(basic, n)
    secure = trims[..., SEEN.index("secure")]
    kept = np.full((len(who), len(TRIMMED)), np.nan)
    kept[:n * len(REFORMS)] = secure.mean(-1).reshape(-1, len(TRIMMED))
    without = r.stays[:n, :, -40:, SEEN.index("secure")].mean(-1)
    gap = secure[..., -40:].mean(-1) - without[..., None]
    wrong = np.ones_like(kept, bool)
    wrong[:n * len(REFORMS)] = (gap < -TIPS).reshape(-1, len(TRIMMED))
    bad, rows = r.wrong[:, 0], {}

    def row(got, fails):
        good = who & ~bad
        return (100 * got[who].mean(), 100 * np.quantile(got[who], 0.05),
                100 * (~fails)[who & bad].mean(), 100 * (got - r.secure[:, 0])[good].mean(),
                100 * fails[who].mean())

    rows["carried through"] = row(r.secure[:, 0], bad)
    for k, year in enumerate(TRIMMED):
        j = UNDONE.index(year) + 1
        for name, act, fails in ((f"all are undone, year {year}", r.secure[:, j], r.wrong[:, j]),
                                 (f"all are trimmed, year {year}", kept[:, k], wrong[:, k])):
            rows[name] = row(act, fails)
        for name, act, fails in (("undone", r.secure[:, j], r.wrong[:, j]),
                                 ("trimmed", kept[:, k], wrong[:, k])):
            does = np.zeros(len(who), bool)
            for learn in parts(r):
                what, kind, sign, limit = best_limit(r, year, act, learn & who)
                does[~learn] = (sign * r.sign(what, kind, year) > limit)[~learn]
            rows[f"{name} if the best sign says so, year {year}"] = row(
                np.where(does, act, r.secure[:, 0]), np.where(does, fails, bad))
    return rows


def report(z, trims, out=print):
    r = Runs(z)
    out("Coupling model v0.11.3: can a rough start be told from a real failure while it happens?\n"
        f"{len(r.runs)} societies ({len(set(z['combination']))} combinations of numbers), five "
        "reforms in each. Simulated.\n")
    out("THE REFORMS, all at once")
    out(f"  {'':<34}{'go wrong':<11}{'saved if undone after':<34}")
    out(f"  {'':<34}{'':<11}" + "".join(f"{y} y".ljust(8) for y in UNDONE))
    for i, name in enumerate(REFORMS):
        w = r.wrong[r.reform == i]
        bad = w[:, 0]
        out(f"  {name:<34}{100 * bad.mean():<11.0f}" + "".join(
            f"{100 * (~w[bad, j]).mean():<8.0f}" if bad.any() else "-".ljust(8)
            for j in range(1, len(WAYS))))
    out("  go wrong: at least 10 fewer of 100 secure in the last ten years than without the reform")
    out("\nTHE SIGNS: in how many of 100 pairs of the same reform is the sign right? "
        "(50 = a coin toss)")
    out(f"  {'years after the start':<34}" + "".join(f"{t:<7}" for t in TIMES))
    judged = judge(r)
    for (what, kind), row in judged.items():
        out(f"  {WATCHED[what] + ', ' + kind:<34}" + "".join(f"{100 * v:<7.0f}" for v in row))
    out("  now: the last half year against the year before the reform. direction: the later half\n"
        "  of the time that has passed (two years at most) against the earlier half. Which way a\n"
        "  sign points is learned from nine tenths of the societies; the numbers are for the last\n"
        "  tenth, ten times over.")
    out(f"  {r.wrong[:, 0].sum()} failures, in {len(set(r.group[r.wrong[:, 0]]))} of the "
        "combinations. How sure (middle 90% if other societies had been drawn):")
    for what, kind, years in (("inflation", "now", 1), ("inflation", "direction", 2),
                              ("in work", "now", 2), ("secure", "now", 1), ("secure", "now", 3)):
        low, high = how_sure(r, what, kind, years)
        out(f"    {WATCHED[what]}, {kind}, year {years}: {low:.0f} to {high:.0f}")
    halves = r.wrong[:, 0].reshape(2, -1) if len(r.runs) % 2 == 0 else None
    if halves is not None and (r.group.reshape(2, -1)[0] == r.group.reshape(2, -1)[1]).all():
        out(f"  Of {halves[0].sum()} failures {(halves[0] & halves[1]).sum()} fail again when the "
            "same society has other luck.")
    who, limits = governments(r)
    out("\nGOVERNMENTS THAT CAN TURN BACK (after 1, 2, 3 or 5 years)")
    out(f"  {'':<50}{'secure':<9}{'worst 5%':<10}{'good ones undone':<18}{'bad ones saved':<16}"
        "ends badly")
    for name, x in who.items():
        out(f"  {name:<50}{x['secure']:<9.1f}{x['worst']:<10.1f}{x['undone']:<18.0f}"
            f"{x['saved']:<16.0f}{x['wrong']:.1f}")
    for year, (what, kind, sign, limit) in limits.items():
        out(f"  year {year}: turns back if {WATCHED[what]}, {kind}, is "
            f"{'over' if sign > 0 else 'under'} "
            f"{sign * limit * (1 if what == 'inflation' else 100):.1f}")
    trimmed = trimming(r, trims)
    out(f"\nLOOKED INTO AFTERWARDS: trimming a basic income by a fifth instead of undoing it "
        f"({len(trims)} societies, four reforms)")
    out(f"  {'':<48}{'secure':<9}{'worst 5%':<10}{'bad ones saved':<16}{'cost to good ones':<19}"
        "ends badly")
    for name, (secure, worst, saved, cost, wrong) in trimmed.items():
        out(f"  {name:<48}{secure:<9.1f}{worst:<10.1f}{saved:<16.0f}{cost:<+19.1f}{wrong:.1f}")
    return r, judged, who, trimmed



SHORT = ["Taiwan 1995", "Thailand 2001", "Mexico 2004", "USA 1988", "USA 2013", "Iran 2010",
         "Mongolia 2010", "Poland 2016", "Britain 2013", "Stockholm 2006", "Canada 2008",
         "Denmark 2011", "Kansas 2012", "Sri Lanka 2021", "Oregon 2021", "Tennessee 2005",
         "Arkansas 2018"]


def draw_figure(found, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, orange, grey, green = "#257de0", "#b93c07", "#c98500", "#6b6b6b", "#15803d"
    r, judged, who, trimmed = found
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.4))
    ax = axes[0, 0]
    for (what, kind), text, color, line, mark in (
            (("in work", "now"), "How many have left work", red, "-", "o"),
            (("inflation", "now"), "How fast prices rise", orange, "-", "s"),
            (("inflation", "direction"), "... and if it is getting worse", orange, "--", "s"),
            (("secure", "now"), "How many are secure", blue, "-", "D")):
        ax.plot(TIMES, [100 * v for v in judged[what, kind]], color=color, ls=line, marker=mark,
                ms=4, lw=1.6, label=text)
    ax.axhline(50, color=grey, ls=":", lw=1)
    ax.text(5, 49, "a coin toss", ha="right", va="top", color=grey, fontsize=7)
    ax.set(xlabel="years after the start", ylabel="right in how many pairs of 100", ylim=(14, 102),
           yticks=range(20, 101, 20))
    ax.legend(frameon=False, fontsize=7, loc="lower right", bbox_to_anchor=(1, 0))
    ax.set_title("a  Which signs tell a failure?")
    ax = axes[0, 1]
    bad = r.wrong[:, 0]
    saved = [100 * (~r.wrong[bad, j]).mean() for j in range(1, len(WAYS))]
    ax.plot(UNDONE, saved, color=red, marker="o", ms=5, lw=1.8)
    for year, value in zip(UNDONE, saved):
        ax.text(year + 0.12, value + 2, f"{value:.0f}", fontsize=7.5)
    ax.set(xlabel="years until the reform is undone", ylabel="failing societies that recover, %",
           xlim=(0.7, 5.5), ylim=(0, 108), xticks=UNDONE)
    ax.set_title("b  Is it too late?")
    ax = axes[1, 0]
    shown = {"impatient: prices rise by over 8% a year": "Turns back\nif prices\nrise fast",
             "... but waits until year three": "Same, but\nnot before\nyear three",
             "looks once, at the best single sign, year 1": "Best sign,\nyear one",
             "looks once, at the best single sign, year 2": "Best sign,\nyear two"}
    for shift, key, text, color in ((-0.2, "saved", "Failures saved", green),
                                    (0.2, "undone", "Good reforms undone", orange)):
        for i, name in enumerate(shown):
            v = who[name][key]
            ax.bar(i + shift, v, 0.36, color=color, label=text if i == 0 else None)
            ax.text(i + shift, v + 1.5, f"{v:.0f}", ha="center", va="bottom", fontsize=7)
    ax.set(xticks=range(len(shown)), xticklabels=list(shown.values()), ylabel="%", ylim=(0, 128),
           yticks=range(0, 101, 25))
    ax.legend(frameon=False, fontsize=7, loc="upper right", ncol=2)
    ax.set_title("c  Governments that can turn back")
    ax = axes[1, 1]
    trends = [real_reforms.WORSE, real_reforms.UNKNOWN, real_reforms.EASED]
    results = [real_reforms.GOOD, real_reforms.SPLIT, real_reforms.BAD, real_reforms.NEVER]
    for x, result in enumerate(results):
        for y, (trend, color) in enumerate(zip(trends, (red, grey, green))):
            names = [s for s, c in zip(SHORT, real_reforms.REFORMS)
                     if c["trend"] == trend and c["result"] == result]
            ax.text(x, y, "\n".join(names), ha="center", va="center", fontsize=6.2, color=color,
                    linespacing=1.35)
    ax.set(xlim=(-0.55, 3.55), ylim=(-0.5, 2.5), xticks=range(4), yticks=range(3),
           xticklabels=["Worked", "Disputed", "Did not\nwork", "Never\nknown"],
           yticklabels=["Got\nworse", "Not\nknown", "Eased"])
    for line in (0.5, 1.5):
        ax.axhline(line, color="#d4d4d4", lw=0.8)
    for line in (0.5, 1.5, 2.5):
        ax.axvline(line, color="#d4d4d4", lw=0.8)
    ax.tick_params(length=0)
    ax.set_title("d  Seventeen real reforms: the first two years")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2.5, h_pad=2)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    p.add_argument("--jobs", type=int, default=2)
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
        run_trims(a)
    with open("v0113_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        found = report(np.load(SAVED), np.load(TRIMS)["trims"], both)
        both()
        real_reforms.report(both)
    draw_figure(found, "v0113_signs.png")
