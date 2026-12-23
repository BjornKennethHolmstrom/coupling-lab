"""Unpaid care: who gives it, what does it cost them, and what helps? (v0.9)

    python3 unpaid_care.py                 all of it (about 35 min on 2 cores)
    python3 unpaid_care.py --quick         a rough look
    python3 unpaid_care.py --keep-numbers  no new search for numbers that fit
    python3 unpaid_care.py --redraw        tables and figure from saved results

Until now, nobody in the model had children or old parents. Here they do. Public care covers a
part, families the rest, and in each couple one does more than the other. We compare each society
with a twin where the same people have nobody to care for.
"""
import argparse
import copy
import csv
import os
from multiprocessing import get_context

import numpy as np

import check
from calibrate import CARE, REPAIRED, TRIALS, fits, look_at, repeat_trials
from coupling.settings import Settings
from coupling.world import World
from run import rank_correlation
from third_way import FREE, PLANS
from who_decides import JOBS, KEPT as EARLIER, fitting as earlier_numbers, middle

SWEDISH = {"care_needs": True, "leave_pay": 0.78, "preschool": True, "elder_care": 0.45}
NOBODY = {"children": False, "kin_growth": 0.0, "ill_need": 0.0}      # nobody to care for

# what the numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "mothers' earnings": (-0.37, -0.45, -0.27,
        "average change during the ten years after the first child, Sweden, births 1995-2011 "
        "(Sundberg 2024, IFAU)"),
    "mothers, ten years on": (-0.25, -0.33, -0.16, "the same, ten years after the birth"),
    "fathers' earnings": (-0.07, -0.13, -0.02, "average change for fathers (the same)"),
    "care for relatives": (0.15, 0.10, 0.20,
        "900,000 people of working age regularly help someone who is old, ill or disabled "
        "(Socialstyrelsen 2012)"),
    "gave up paid work for it": (0.11, 0.05, 0.22,
        "of them, 8% had cut their working hours and 3% had left their job (the same)"),
    "... of those who help much": (0.40, 0.20, 0.65,
        "had cut their hours, among those who help 11 hours a week or more (the same)"),
    "their health": (-0.10, -0.30, 0.0,
        "those who help much, in standard deviations. Reviews agree on worse mental health but "
        "give no common size (Bom et al. 2019); the limits are ours"),
    "cost of elder care": (0.024, 0.014, 0.04,
        "share of output: 19% of the municipalities' 823 billion kronor in 2024, GDP about 6,400"),
    "cost of preschool": (0.018, 0.010, 0.03, "14% of the same, with after-school care"),
}
RANGES = {"child_home": (0.45, 0.95), "kin_rate": (0.003, 0.006), "ill_need": (0.0, 0.2),
          "squeeze": (1.0, 7.0), "slack": (0.12, 0.4), "stress_double": (0.0, 0.25),
          "stress_worry": (0.0, 0.07), "career_cost": (0.001, 0.005),
          "preschool_cost": (0.3, 0.8), "elder_care_cost": (1.0, 2.8)}
PEOPLE, MUCH = 2000, 11 / 40              # "much help" = 11 hours a week or more


def build(numbers, **more):
    return Settings("Swedish-like", **{"productivity": 2.0, "tax": 0.05, **REPAIRED, **numbers,
                                       **SWEDISH, **more})


def run_for(w, months):
    for _ in range(months):
        w.one_month()
    return w


# ---- does it look like Sweden? ----------------------------------------------------------------
def look_at_care(numbers, seed, settle=132, months=36, **more):
    """People with someone to care for, compared with themselves without, in a twin world."""
    w = World(build(numbers, **more), PEOPLE, seed)
    twin = World(build(numbers, **more, **NOBODY), PEOPLE, seed)
    run_for(w, settle)
    run_for(twin, settle)
    seen = []
    for _ in range(months):
        w.one_month()
        twin.one_month()
        age = w.life - 120                                  # months since the first child
        family = w.parents & (age >= 0) & (age < 120)
        later = w.parents & (age >= 108) & (age < 132)
        pay, pay0 = w.wage * w.hours, twin.wage * twin.hours

        def change(who):
            return pay[who].sum() / max(pay0[who].sum(), 1e-9) - 1
        only_kin = (w.kin_load > 0.025) & (w.child_load == 0) & ~w.on_leave & twin.employed
        much = only_kin & (w.kin_load >= MUCH)
        less = twin.hours - w.hours > 0.05
        value = max(w.output / w.n, 1e-9)
        s = w.s
        seen.append([change(family & w.first), change(later & w.first), change(family & ~w.first),
                     (w.kin_load > 0.025).mean(), less[only_kin].mean() if only_kin.any() else 0,
                     less[much].mean() if much.any() else 0,
                     (w.health - twin.health)[much].mean() / w.health.std() if much.any() else 0,
                     s.elder_care_cost * w.kin_need.mean() * min(s.elder_care, s.kin_growth)
                     / value,
                     s.preschool_cost * ((w.life >= 132) & (w.life < 192) & w.parents
                                         | (w.life >= 168) & (w.life < 228) & w.parents).mean()
                     / 2 / value])
    return dict(zip(EVIDENCE, np.mean(seen, axis=0)))


def try_numbers(job):
    numbers, seed = job
    found = look_at_care(numbers, seed)
    if all(fits(found, EVIDENCE).values()):
        still = {**look_at({**numbers, **REPAIRED}, seed, **SWEDISH),
                 **repeat_trials({**numbers, **REPAIRED}, seed, **SWEDISH)}
        found["fits"] = all(fits(still).values()) and all(fits(still, TRIALS).values())
        found["still"] = still
    return found


def in_parallel(function, work, jobs, chunk=1):
    with get_context("fork").Pool(jobs) as pool:
        return pool.map(function, work, chunksize=chunk)


FITTING, SEARCHES = "care_numbers.csv", "care_tries.csv"
KEPT = EARLIER + CARE


def search(jobs, draws):
    """Care numbers for each combination that already fits Sweden and six trials."""
    r = np.random.default_rng(90)
    base, _ = earlier_numbers(10 ** 6)
    work = [({**numbers, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for _ in range(draws) for i, numbers in enumerate(base)]
    found = in_parallel(try_numbers, work, jobs, 4)
    with open(SEARCHES, "w", newline="") as f:          # 0 = no, 1 = care fits, 2 = all of it
        out = csv.writer(f)
        out.writerow(["fits"] + list(EVIDENCE))
        for x in found:
            level = int(all(fits(x, EVIDENCE).values())) + int(x.get("fits", False))
            out.writerow([level] + [f"{x[k]:.4f}" for k in EVIDENCE])
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(KEPT + ["= " + k for k in EVIDENCE])
        for (numbers, _), x in zip(work, found):
            if x.get("fits"):
                out.writerow([f"{numbers[k]:.5g}" for k in KEPT]
                             + [f"{x[k]:.4g}" for k in EVIDENCE])


# ---- what helps? -------------------------------------------------------------------------------
EQUAL = {"first_share": 0.5, "leave_share": 0.5, "share_kin": True}
SOCIETIES = {
    "nobody to care for": NOBODY,                            # the twin we compare with
    "Swedish-like": {},
    "without preschool": {"preschool": False},
    "families carry it all": {"preschool": False, "leave_pay": 0.0, "elder_care": 0.10},
    "a third more need": {"kin_growth": 1.33},               # and as much public care as today
    "... met by public care": {"kin_growth": 1.33, "elder_care": 0.78},
    "15% more elder care": {"elder_care": 0.45 * 1.15},      # as the reform in Norway
    "public elder care for most": {"elder_care": 0.75},
    "paid leave to care": {"kin_pay": 0.78},
    "care shared equally": EQUAL,
    "guaranteed jobs": JOBS,
    "guaranteed jobs in care": {**JOBS, "jg_care": 0.5},
    "own word is enough": PLANS,
    "full basic income": {**FREE, "guarantee": 0.95, "withdrawal": 0.0, "benefit": 0.0,
                          "tax": 0.4},
    "three together": {**EQUAL, "elder_care": 0.75, "kin_pay": 0.78},
}
GROUPS = ["everyone", "first parent", "other parent", "helps much", "the rest"]
PER_PERSON = ["pay", "income", "paid hours", "care", "too long days", "unwell", "secure",
              "in work", "health", "shared work"]
WHOLE = ["output", "support", "care cost", "tax", "parents' pay gap", "carried by a tenth",
         "help for relatives", "unwell gap"]
SINCE = np.arange(-2, 15)               # years since the first child


def _one(job):
    """One society, one combination: eleven years to settle, then five to look at. The groups
    are the same people in every society, whoever ends up doing the care."""
    name, numbers, seed = job
    w = run_for(World(build(numbers, **SOCIETIES[name]), PEOPLE, seed), 132)
    people, whole = [], []
    path = np.zeros((2, len(SINCE), 2))
    for _ in range(60):
        w.one_month()
        with_child = w.couple_with_children & (w.life >= 120) & (w.life < 300)
        much = ~with_child & (w.kin_need * 0.55 >= MUCH)
        groups = [np.ones(w.n, bool), with_child & w.first, with_child & ~w.first, much,
                  ~with_child & ~much]
        pay = w.wage * w.hours
        care = w.care_load + w.on_leave
        values = [pay, w.income / w.price, np.where(w.in_jg, w.s.jg_hours, w.hours), care,
                  w.overload > 0.05, w.unwell, w.secure(), w.employed | w.in_jg, w.health,
                  w.shared_work]
        people.append([[v[g].mean() if g.any() else np.nan for v in values] for g in groups])
        ever = w.couple_with_children & (w.life >= 120)
        most = np.sort(care)[-(w.n // 10):].sum() / max(care.sum(), 1e-9)
        value = max(w.output_value, 1e-9)
        whole.append([w.output / w.n, (w.support_cost + w.jg_cost) / value, w.care_cost / value,
                      w.tax, 1 - pay[ever & w.first].sum() / pay[ever & ~w.first].sum(), most,
                      w.kin_load.mean(), w.unwell[w.first].mean() - w.unwell[~w.first].mean()])
        year = np.floor((w.life - 120) / 12).astype(int) - SINCE[0]
        ok = w.couple_with_children & (year >= 0) & (year < len(SINCE))
        for i, who in enumerate((ok & w.first, ok & ~w.first)):
            path[i, :, 0] += np.bincount(year[who], pay[who], minlength=len(SINCE))
            path[i, :, 1] += np.bincount(year[who], minlength=len(SINCE))
    return np.nanmean(people, axis=0), np.mean(whole, axis=0), path


def fitting(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    rows = [rows[i] for i in np.unique(np.linspace(0, len(rows) - 1, most).astype(int))]
    return ([{k: float(r[k]) for k in KEPT} for r in rows],
            np.array([[float(r["= " + k]) for k in EVIDENCE] for r in rows]))


def run_all(a):
    if not a.keep_numbers and not a.quick:
        search(a.jobs, 16)
    sets, fit = fitting(12 if a.quick else a.combinations)
    found = in_parallel(_one, [(name, numbers, i) for i, numbers in enumerate(sets)
                               for name in SOCIETIES], a.jobs, 4)
    shape = (len(sets), len(SOCIETIES))
    people, whole, path = (np.array(x).reshape(*shape, *np.shape(x[0])) for x in zip(*found))
    np.savez_compressed(SAVED, people=people, whole=whole, path=path, fit=fit,
                        numbers=[[s[k] for k in KEPT] for s in sets])


SAVED = "v09_scores.npz"


COMES_BACK = {"without preschool": "preschool", "public elder care for most": "elder care"}


def comes_back(z, name):
    """How much more is produced for each unit of money that public care costs."""
    x = z["whole"]
    here, there = x[:, 1], x[:, list(SOCIETIES).index(name)]
    made, cost = WHOLE.index("output"), WHOLE.index("care cost")
    return ((there[:, made] - here[:, made])
            / (there[:, cost] * there[:, made] - here[:, cost] * here[:, made]))


def report(z, checks, out=print):
    names, k = list(SOCIETIES), len(z["people"])

    def of(name, group, value):
        return z["people"][:, names.index(name), GROUPS.index(group), PER_PERSON.index(value)]

    def whole(name, value):
        return z["whole"][:, names.index(name), WHOLE.index(value)]
    here, twin = "Swedish-like", "nobody to care for"
    out("Coupling model v0.9: who gives the unpaid care, what does it cost them, and what helps?\n"
        f"{k} combinations of numbers that fit ten Swedish figures, six trials and nine figures on "
        f"care;\n{PEOPLE} people. Simulated. Medians, with the middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    out("\nCARE IN SWEDEN, AND IN THE MODEL")
    for i, (name, (found, low, high, source)) in enumerate(EVIDENCE.items()):
        out(f"  {name:<28}found {found:+.3f}, accepted {low:g} to {high:g}; model "
            f"{middle(z['fit'][:, i], 1, '{:+.3f}')}\n      {source}")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), SEARCHES)) as f:
        level = np.array([int(r[0]) for r in list(csv.reader(f))[1:]])
    out(f"  Tries: {len(level)}; as in the care figures {(level >= 1).sum()}; also like Sweden and "
        f"the trials {(level == 2).sum()}")

    out("\nWHAT CARE COSTS THOSE WHO GIVE IT (Swedish-like; the same people without it in "
        "brackets)")
    heads = ["pay", "income", "paid hours", "care", "too long days", "unwell", "secure", "in work"]
    out(f"  {'':<14}" + "".join(f"{h:>15}" for h in heads))
    for g in GROUPS:
        cells = []
        for v in heads:
            form = ".2f" if v in ("pay", "income") else ".0%"
            cells.append(f"{np.median(of(here, g, v)):{form}} ({np.median(of(twin, g, v)):{form}})")
        out(f"  {g:<14}" + "".join(f"{cell:>15}" for cell in cells))
    out("  first, other parent = with children under 12, the one who does most and the other;\n"
        "  helps much = someone who needs 11 hours a week or more beside today's public care;\n"
        "  care = share of full time, with parental leave; too long = work and care together")

    out("\nTHE WHOLE SOCIETY")
    columns = [("care", "unpaid", ".1%"), ("paid hours", "paid", ".1%"),
               ("too long days", "too long", ".1%"), ("unwell", "unwell", ".1%"),
               ("secure", "secure", ".1%"), ("shared work", "shared", ".1%")]
    other = [("output", "output", ".2f"), ("care cost", "care cost", ".1%"),
             ("support", "support", ".1%"), ("tax", "tax", ".0%"),
             ("parents' pay gap", "pay gap", ".0%"), ("carried by a tenth", "a tenth", ".0%")]
    out(f"  {'':<27}" + "".join(f"{h:>10}" for _, h, _ in columns + other))
    for name in names:
        out(f"  {name:<27}"
            + "".join(f"{np.median(of(name, 'everyone', v)):>10{f}}" for v, _, f in columns)
            + "".join(f"{np.median(whole(name, v)):>10{f}}" for v, _, f in other))
    out("  pay gap = how much less the first parent earns than the other, from the first child to "
        "retirement;\n  a tenth = share of all unpaid care carried by the tenth who carry most")

    out("\nWHAT HELPS? Change from the Swedish-like society")
    for name in names[2:]:
        out(f"  {name}")
        for g in GROUPS[1:4]:
            out(f"      {g:<13}pay {middle(of(name, g, 'pay') / of(here, g, 'pay') - 1, 100)}%; "
                f"income {middle(of(name, g, 'income') / of(here, g, 'income') - 1, 100)}%;\n"
                f"{'':<19}unwell {middle(of(name, g, 'unwell') - of(here, g, 'unwell'), 100)}; "
                f"too long days "
                f"{middle(of(name, g, 'too long days') - of(here, g, 'too long days'), 100)}")
        out(f"      {'everyone':<13}output "
            f"{middle(whole(name, 'output') / whole(here, 'output') - 1, 100)}%; unwell "
            f"{middle(of(name, 'everyone', 'unwell') - of(here, 'everyone', 'unwell'), 100)}; pay "
            f"gap {middle(whole(name, WHOLE[4]) - whole(here, WHOLE[4]), 100)}")
    out("\nDOES PUBLIC CARE PAY FOR ITSELF?")
    for name in ("15% more elder care", "public elder care for most", "without preschool"):
        cost = whole(name, "care cost") * whole(name, "output") \
            - whole(here, "care cost") * whole(here, "output")
        more = whole(name, "output") - whole(here, "output")
        out(f"  {name:<28}costs {middle(cost / whole(here, 'output'), 100, '{:+.2f}')}% of output; "
            f"output changes {middle(more / whole(here, 'output'), 100, '{:+.2f}')}%")
    unpaid = of(here, "everyone", "care")
    for name, text in COMES_BACK.items():
        out(f"  Of 100 spent on {text}, {middle(comes_back(z, name), 100, '{:.0f}')} come back "
            "as more produced")
    share = unpaid / of(here, "everyone", "paid hours")
    out(f"  Unpaid care in the Swedish-like society: {middle(unpaid, 100)}% of full time per "
        f"adult, {middle(share, 100, '{:.0f}')} hours per 100 paid")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, sand, light = "#257de0", "#b93c07", "#e08a4f", "#b9c0c8"
    names = list(SOCIETIES)

    def of(name, group, value):
        return z["people"][:, names.index(name), GROUPS.index(group), PER_PERSON.index(value)]

    def label(name):
        return name[0].upper() + name[1:]
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(7.2, 6.2),
                                         gridspec_kw={"width_ratios": [1, 1.05]})

    # a: earnings around the first child
    mean = z["path"].sum(axis=0)
    mean = mean[..., 0] / mean[..., 1]                 # society, parent, year
    change = (mean[1] / mean[0] - 1) * 100
    for i, (text, colour, found, at) in enumerate((
            ("the one who does most", red, -25, -46), ("the other parent", blue, -4, 7))):
        a.plot(SINCE, change[i], color=colour, lw=2)
        a.plot(10.5, found, "o", mfc="white", mec=colour, ms=6, mew=1.5)
        a.text(4.2, at, text, color=colour)
    a.plot([], [], "o", mfc="white", mec="#555555", mew=1.5, ms=6,
           label="found in Sweden, ten years on\n(mothers and fathers)")
    a.axhline(0, color="#999999", lw=0.8, ls=":")
    a.set(xlabel="years since the first child was born", ylim=(-90, 16),
          ylabel="earnings compared with nobody\nto care for (%)")
    a.legend(frameon=False, loc="lower right", handletextpad=0.3)
    a.set_title("a  What a child does to earnings")

    # b: a week
    groups = {"first parent": "Parent who\ndoes most", "other parent": "Other\nparent",
              "helps much": "Helps a\nrelative much", "the rest": "Everyone\nelse"}
    paid = np.array([np.median(of("Swedish-like", g, "paid hours")) * 40 for g in groups])
    care = np.array([np.median(of("Swedish-like", g, "care")) * 40 for g in groups])
    b.bar(range(4), paid, 0.6, color=light, label="paid work")
    b.bar(range(4), care, 0.6, bottom=paid + 0.4, color=red, label="unpaid care")
    for x in range(4):
        b.text(x, paid[x] / 2, f"{paid[x]:.0f}", ha="center", va="center")
        if care[x] > 3:
            b.text(x, paid[x] + care[x] / 2, f"{care[x]:.0f}", ha="center", va="center",
                   color="white")
    b.set(xticks=range(4), xticklabels=groups.values(), ylabel="hours a week, on average",
          ylim=(0, 70))
    b.legend(frameon=False, loc="upper center", ncol=2, handlelength=1.2)
    b.set_title("b  Two kinds of work")

    # c: what helps those who help a relative much?
    shown = ["a third more need", "public elder care for most", "paid leave to care",
             "care shared equally", "guaranteed jobs", "guaranteed jobs in care"]
    y = np.arange(len(shown))
    here = "Swedish-like"
    pay = [np.median(of(n, "helps much", "pay") / of(here, "helps much", "pay") - 1) * 100
           for n in shown]
    days = [np.median(of(n, "helps much", "too long days")
                      - of(here, "helps much", "too long days")) * 100 for n in shown]
    c.barh(y - 0.19, pay, 0.36, color=blue, label="earnings (%)")
    c.barh(y + 0.19, days, 0.36, color=sand, label="share with too long days (points)")
    c.axvline(0, color="#333333", lw=0.8, ymax=0.83)
    c.set(yticks=y, yticklabels=[label(n) for n in shown], ylim=(5.6, -1.9),
          xlabel="change for those who help a relative much")
    c.legend(frameon=False, loc="upper left", bbox_to_anchor=(-0.02, 1.02), handlelength=1.2)
    c.set_title("c  What helps them?")

    # d: what comes back
    for x, (name, text) in enumerate(COMES_BACK.items()):
        low, mid, high = np.quantile(comes_back(z, name) * 100, [0.05, 0.5, 0.95])
        d.bar(x, mid, 0.5, color=blue)
        d.plot([x, x], [low, high], color="#333333", lw=1.2)
        d.text(x + 0.05, mid + 3, f"{mid:.0f}", va="bottom")
    d.axhline(100, color="#999999", lw=0.8, ls=":")
    d.text(1.45, 102, "pays for itself", color="#555555", ha="right", va="bottom")
    d.set(xticks=range(2), xticklabels=[label(t) for t in COMES_BACK.values()],
          xlim=(-0.5, 1.5), ylabel="more produced for every 100\nspent on public care")
    d.set_title("d  What comes back in production")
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
    p.add_argument("--keep-numbers", action="store_true",
                   help="use care_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v09_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v09_care.png")
