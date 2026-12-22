"""Who decides whose path counts, what does being judged do, and what comes back? (v0.8.3)

    python3 who_decides.py                 all of it (about 40 min on 2 cores)
    python3 who_decides.py --quick         a rough look
    python3 who_decides.py --keep-numbers  no new search for numbers that fit
    python3 who_decides.py --redraw        tables and figure from saved results

In v0.8.1, making room for plans of one's own did much good, unless plans were refused. Here the
refusals are no longer drawn by lot: an official sees what is easy to show, people nearby know
more but not about everyone, or one's own word is enough. Deciding costs staff, and running
guaranteed jobs does too. And we count what people on a path of their own give to others.
"""
import argparse
import copy
import csv
import os
from multiprocessing import get_context

import numpy as np

import check
from calibrate import HOMES, JUDGING, REPAIRED, SEARCHED, TARGETS, TRIALS, fits, look_at, \
    repeat_trials
from coupling.conclusions import spread
from coupling.measure import warmed_up, with_and_without
from coupling.people import SEEKING
from coupling.settings import Settings
from coupling.world import World
from housing import fitting as housing_numbers
from run import rank_correlation
from third_way import FREE, PLANS

# what the new numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "freed from job search, in work": (0.0, -0.05, 0.12,
        "Dutch trials 2017-2019: people on social assistance released from job-search and other "
        "obligations. No loss of work in any of six towns (CPB 2020), more in work in Utrecht "
        "(Verlaat et al. 2026). The limits are ours"),
    "freed from job search, health": (0.0, -0.20, 0.20,
        "no systematic effect on health or well-being in the same trials, difference in standard "
        "deviations. The limits are ours"),
    "artists, other paid work": (-0.08, -0.16, 0.0,
        "Basic Income for the Arts, Ireland 2022-2025: 325 euros a week to 2,000 artists drawn by "
        "lot. About 3 hours a week less in other work after two years, share of full time"),
}
RANGES = {"calling_share": (0.05, 0.25), "stress_judged": (0.0, 0.3), "judge_noise": (0.05, 0.4),
          "judge_cost": (0.05, 0.4), "gives_on_path": (0.05, 0.4)}
# not new, but the Dutch trials showed that together we had set them too high
LOWERED = {"stress_misfit": (0.0, 0.3), "illness_lock": (0.0, 0.5), "search_demands": (0.1, 1.0)}
RUNNING = 0.5         # Marienthal: 10,700 euros for staff, premises and materials on 19,200 in pay
PEOPLE = 2000


def build(numbers, **more):
    return Settings("Swedish-like", **{"productivity": 2.0, "tax": 0.05, **REPAIRED, **numbers,
                                       **more})


def run_for(w, months):
    for _ in range(months):
        w.one_month()
    return w


# ---- the evidence, repeated inside the model -------------------------------------------------
def dutch_trial(numbers, seed, n=8000):
    """Half of those on benefit, without insurance, are released from all requirements."""
    w = run_for(World(build(numbers), n, seed), 60)
    poor = (~w.employed & (w.path == SEEKING) & ~w.on_sick_pay & (w.support > 0)
            & ~(w.insured & (w.insurance_used < w.insurance_length)))
    chosen = poor & (np.random.default_rng(120_000 + seed).random(n) < 0.5)
    if chosen.sum() < 10:
        return {"freed from job search, in work": 0.0, "freed from job search, health": 0.0}
    free = copy.deepcopy(w)
    free.exempt = chosen
    free.s = free.s.with_changes(other_ways_count=True)
    free.may_plan = chosen.copy()
    work = []
    for _ in range(24):
        w.one_month()
        free.one_month()
        work.append(free.employed[chosen].mean() - w.employed[chosen].mean())
    return {"freed from job search, in work": np.mean(work[12:]),
            "freed from job search, health": (free.health - w.health)[chosen].mean()
            / max(w.health[chosen].std(), 1e-6)}


def artists_trial(numbers, seed, n=5000):
    """People with a calling get about the cost of basic needs, on top, for two years."""
    w = run_for(World(build(numbers), n, seed), 60)
    chosen = w.calling & (np.random.default_rng(130_000 + seed).random(n) < 0.5)
    paid = copy.deepcopy(w)
    paid.trial_pay, paid.trial_on_top = 1.0 * chosen, True
    hours, given = [], []
    for _ in range(24):
        w.one_month()
        paid.one_month()
        hours.append((paid.hours * paid.employed - w.hours * w.employed)[chosen].mean())
        given.append((paid.given - w.given)[chosen].mean())
    return {"artists, other paid work": np.mean(hours[12:]),
            "artists, more given": np.mean(given[12:])}


def try_numbers(job):
    numbers, seed = job
    found = {**dutch_trial(numbers, seed), **artists_trial(numbers, seed)}
    if all(fits(found, EVIDENCE).values()):
        still = {**look_at({**numbers, **REPAIRED}, seed),
                 **repeat_trials({**numbers, **REPAIRED}, seed)}
        found["fits"] = all(fits(still).values()) and all(fits(still, TRIALS).values())
    return found


def in_parallel(function, work, jobs, chunk=1):
    with get_context("fork").Pool(jobs) as pool:
        return pool.map(function, work, chunksize=chunk)


FITTING, SEARCHES = "judging_numbers.csv", "judging_trials.csv"
KEPT = SEARCHED + HOMES + JUDGING
FOUND = list(EVIDENCE) + ["artists, more given"]


def search(jobs, draws):
    """New numbers for each combination that already fits Sweden and the housing trials. The first
    round keeps the old strains of having to look for work, to compare."""
    r = np.random.default_rng(83)
    base, _ = housing_numbers(10 ** 6)
    work = []
    for round_ in range(draws + 1):
        for i, numbers in enumerate(base):
            new = {k: r.uniform(*limits) for k, limits in {**RANGES, **LOWERED}.items()
                   if round_ > 0 or k in RANGES}
            work.append(({**numbers, **new}, i + 1000 * round_))
    found = in_parallel(try_numbers, work, jobs, 4)
    with open(SEARCHES, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["strains", "fits"] + FOUND)
        for i, x in enumerate(found):
            out.writerow(["old" if i < len(base) else "new",
                          int(all(fits(x, EVIDENCE).values())) + int(x.get("fits", False))]
                         + [f"{x[k]:.4f}" for k in FOUND])
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(KEPT + ["= " + k for k in FOUND])
        for i, ((numbers, _), x) in enumerate(zip(work, found)):
            if i >= len(base) and x.get("fits"):
                out.writerow([f"{numbers[k]:.5g}" for k in KEPT] + [f"{x[k]:.4g}" for k in FOUND])


# ---- who should decide? ------------------------------------------------------------------------
JOBS = {"job_guarantee": True, "jg_for_unwell": False, "jg_running": RUNNING}
OFFICIAL = {**PLANS, "who_decides": "official"}
SOCIETIES = {
    "Swedish-like": {},
    "own word is enough": PLANS,
    "people nearby decide": {**PLANS, "who_decides": "peers"},
    "an official decides": OFFICIAL,
    "... without the strain": {**OFFICIAL, "stress_judged": 0.0},
    "a strict official": {**OFFICIAL, "strictness": 0.75, "review_every": 6},
    "no search requirement": {"must_search": False},
    "stricter demands": {"exempt_unwell": False, "sanction_months": 3},
    "getting well is safe": {"grace_months": 12},
    "sick pay reviewed": {"sick_reviews": 6, "sick_refused": 0.07},
    "sick pay reviewed strictly": {"sick_reviews": 6, "sick_refused": 0.30},
    "job guarantee": JOBS,
    "job guarantee + own word": {**PLANS, **JOBS},
    "full basic income": {**FREE, "guarantee": 0.95, "withdrawal": 0.0, "benefit": 0.0,
                          "tax": 0.4},
}
MEASURES = ["chosen, easy to show", "chosen, hard to show", "chosen, calling", "chosen, all",
            "own way, calling", "secure", "unwell", "in work", "hours", "given", "shared",
            "support", "deciding", "running", "decisions", "refused", "plans without calling",
            "output", "homeless", "on a plan", "job loss"]


def _one(job):
    """One society, one combination: seven years to settle, then five to look at."""
    name, numbers, seed = job
    w = warmed_up(build(numbers, **SOCIETIES[name]), PEOPLE, seed)
    trouble = spread(with_and_without(w, "job loss", 60, seed=seed))
    run_for(w, 60)
    c = w.calling
    easy, hard = c & (w.easy_to_show >= 0.5), c & (w.easy_to_show < 0.5)
    seen, decisions, refusals = [], 0, w.refusals
    for _ in range(60):
        w.one_month()
        decisions += w.decisions
        chosen = w.living_as_chosen() & w.secure()
        own = w.out_of_work_as()[2]
        plan = w.may_plan & ~w.employed & ~w.in_jg & (w.path != SEEKING)
        value = max(w.output_value, 1e-9)
        deciding = w.s.judge_cost * w.decisions * w.price / value
        seen.append([chosen[easy].mean(), chosen[hard].mean(), chosen[c].mean(), chosen.mean(),
                     own[c].mean(), w.secure().mean(), w.unwell.mean(),
                     (w.employed | w.in_jg).mean(),
                     np.where(w.employed, w.hours, w.in_jg * w.s.jg_hours).mean(),
                     w.given.mean(), w.shared_work.mean(),
                     (w.support_cost + w.jg_cost) / value, deciding,
                     max(0.0, w.services_cost / value - deciding), 0.0, 0.0,
                     (plan & ~c).sum() / plan.sum() if plan.any() else np.nan,
                     w.output / w.n, w.homeless.mean(), plan.mean()])
    m = np.append([np.nanmean(x) if np.isfinite(x).any() else np.nan
                   for x in np.transpose(seen)], trouble)
    m[MEASURES.index("decisions")] = decisions / 5 / w.n            # a year, per person
    m[MEASURES.index("refused")] = (w.refusals - refusals) / max(1, decisions)
    return m


def after_refusal(job):
    """What does a refusal do to the one who gets it? Twin worlds: half of those on sick pay are
    told that they are not ill enough, or half of those on an accepted plan that it no longer
    counts. The same people are followed for two years in both worlds."""
    numbers, seed = job
    lot = np.random.default_rng(140_000 + seed).random(8000) < 0.5
    rows = []
    for plans in (False, True):
        w = run_for(World(build(numbers, **(PLANS if plans else {})), 8000, seed), 84)
        chosen = lot & (w.may_plan & w.calling & ~w.employed & (w.path != SEEKING) if plans
                        else w.on_sick_pay)
        no = copy.deepcopy(w)
        no.judged_months[chosen] = 4
        if plans:
            no.may_plan[chosen] = False
        else:
            no.not_ill_enough[chosen] = 6
            no.s = no.s.with_changes(sick_reviews=10 ** 9)       # refused now, not again
        seen = []
        for month in range(24):
            if plans and month == 12:                            # they may try again
                no.may_plan[chosen] = True
            w.one_month()
            no.one_month()
            seen.append([(x(no)[chosen].mean() - x(w)[chosen].mean()) if chosen.any() else np.nan
                         for x in (lambda v: v.employed, lambda v: v.unwell, lambda v: v.secure(),
                                   lambda v: v.living_as_chosen() & v.secure())])
        seen = np.array(seen)
        rows += [seen[:12].mean(axis=0), seen[12:].mean(axis=0)]
    return np.array(rows)


def fitting(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        rows = list(csv.DictReader(f))
    rows = [rows[i] for i in np.unique(np.linspace(0, len(rows) - 1, most).astype(int))]
    return ([{k: float(r[k]) for k in KEPT} for r in rows],
            np.array([[float(r["= " + k]) for k in FOUND] for r in rows]))


def run_all(a):
    if not a.keep_numbers and not a.quick:
        search(a.jobs, 9)
    sets, fit = fitting(12 if a.quick else a.combinations)
    found = np.array(in_parallel(_one, [(name, numbers, i) for i, numbers in enumerate(sets)
                                        for name in SOCIETIES], a.jobs, 4))
    refused = in_parallel(after_refusal, list(zip(sets, range(len(sets)))), a.jobs)
    found = found.reshape(len(sets), len(SOCIETIES), -1)
    np.savez_compressed(SAVED, refused=refused, found=found, fit=fit,
                        numbers=[[s[k] for k in KEPT] for s in sets])


SAVED = "v083_scores.npz"


def middle(x, scale=1.0, form="{:+.1f}"):
    lo, mid, hi = np.nanquantile(np.asarray(x) * scale, [0.05, 0.5, 0.95])
    return f"{form.format(mid)} ({form.format(lo)} to {form.format(hi)})"


def tries():
    """All the tries in the search: with the old strains or new ones, how well, and what."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), SEARCHES)) as f:
        rows = list(csv.reader(f))[1:]
    return (np.array([r[0] == "old" for r in rows]), np.array([int(r[1]) for r in rows]),
            np.array([[float(x) for x in r[2:]] for r in rows]))


def report(z, checks, out=print):
    f, names, n = z["found"], list(SOCIETIES), len(z["found"])

    def of(name, measure):
        return f[:, names.index(name), MEASURES.index(measure)]
    out("Coupling model v0.8.3: who decides whose path counts, what does being judged do, and "
        "what comes back?\n"
        f"{n} combinations of numbers that fit ten Swedish figures and six trials; {PEOPLE} "
        "people. Simulated.\nMedians, with the middle 90% in brackets.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    out("\nTHE EVIDENCE, REPEATED IN THE MODEL")
    old, level, x = tries()
    for i, (name, (found, low, high, source)) in enumerate(EVIDENCE.items()):
        out(f"  {name:<32}found {found:.2f}, accepted {low:g} to {high:g}\n"
            f"      with the old strains {middle(x[old, i], 1, '{:+.2f}')}, "
            f"kept {middle(z['fit'][:, i], 1, '{:+.2f}')}\n      {source}")
    out(f"  Tries: {(~old).sum()}; like the Dutch and Irish trials {(level[~old] >= 1).sum()}; "
        f"also like Sweden and the earlier trials {(level[~old] == 2).sum()}. "
        f"With the old strains: {old.sum()}, {(level[old] >= 1).sum()} and "
        f"{(level[old] == 2).sum()}")
    for k in LOWERED:
        out(f"      {k:<18}{middle(z['numbers'][:, KEPT.index(k)], 1, '{:.2f}')}")

    out("\nPEOPLE WITH A CALLING OUTSIDE PAID WORK")
    columns = ["chosen, calling", "chosen, easy to show", "chosen, hard to show",
               "own way, calling", "refused", "decisions", "plans without calling", "on a plan"]
    heads = ["chosen life", "easy path", "hard path", "own way", "refused", "decisions",
             "no calling", "on a plan"]
    out(f"  {'':<28}" + "".join(f"{h:>12}" for h in heads))
    for name in names:
        out(f"  {name:<28}" + "".join(
            f"{np.nanmedian(of(name, c)):>12.1%}" if np.isfinite(of(name, c)).any()
            else f"{'-':>12}" for c in columns))
    out("  chosen life = secure, and on a path of one's own or in a job that fits, for the hours "
        "one would choose;\n  easy, hard path = easy or hard to show to someone else; refused = "
        "share of the decisions; decisions = a year,\n  per 100 people; no calling = share of "
        "those on a plan who have no calling; on a plan = share of everyone")

    out("\nEVERYONE")
    columns = ["chosen, all", "secure", "unwell", "in work", "hours", "given", "shared", "support",
               "deciding", "running", "homeless", "output", "job loss"]
    heads = ["chosen", "secure", "unwell", "in work", "paid time", "given", "shared", "support",
             "deciding", "running", "homeless", "output", "job loss"]
    form = {"deciding": ".2%", "running": ".2%", "output": ".2f", "job loss": ".1f"}
    out(f"  {'':<28}" + "".join(f"{h:>10}" for h in heads))
    for name in names:
        out(f"  {name:<28}" + "".join(
            f"{np.nanmedian(of(name, c)):>10{form.get(c, '.1%')}}"
            for c in columns))
    out("  paid time, given and shared = share of full time, averaged over everyone; support, "
        "deciding, running = share of output;\n  job loss = extra months of trouble after one")

    out("\nCHANGE COMPARED WITH THE SWEDISH-LIKE SOCIETY (percentage points)")
    base = "Swedish-like"
    for name in names[1:]:
        out(f"  {name}")
        for group in (("chosen, easy to show", "chosen, hard to show", "unwell"),
                      ("in work", "hours", "given")):
            out("      " + "; ".join(f"{m} {middle(of(name, m) - of(base, m), 100)}"
                                     for m in group))
    out("\nDOES THE GIVING MAKE UP FOR LESS PAID WORK?")
    for name in ("own word is enough", "people nearby decide", "an official decides",
                 "no search requirement", "full basic income"):
        lost = of(base, "hours") - of(name, "hours")
        back = (of(name, "given") + of(name, "shared") - of(base, "given") - of(base, "shared"))
        ok = lost > 0.005
        out(f"  {name:<28}hours given per hour less in paid work: "
            f"{middle(back[ok] / lost[ok], 1, '{:.2f}')}, in the {ok.mean():.0%} of the "
            "combinations where paid work falls")

    out("\nWHAT DOES BEING JUDGED COST PEOPLE?")
    a, b = "an official decides", "... without the strain"
    out("  After a refusal, compared with the same people without it (percentage points):")
    kinds = ["sick pay, first year", "sick pay, second year", "own plan, first year",
             "own plan, second year"]
    for i, kind in enumerate(kinds):
        out(f"    {kind:<24}" + "; ".join(
            f"{m} {middle(z['refused'][:, i, j], 100)}"
            for j, m in enumerate(("in work", "unwell", "secure", "chosen life"))))
    out(f"  Strain of being judged, unwell in the whole society: "
        f"{middle(of(a, 'unwell') - of(b, 'unwell'), 100, '{:+.2f}')} points")
    for kind in ("chosen, easy to show", "chosen, hard to show"):
        less = of(a, kind) - of("own word is enough", kind)
        out(f"  An official instead of one's own word, {kind}: {middle(less, 100)} points")
    for name in ("sick pay reviewed", "sick pay reviewed strictly"):
        out(f"  {name}: unwell {middle(of(name, 'unwell') - of(base, 'unwell'), 100)}, in work "
            f"{middle(of(name, 'in work') - of(base, 'in work'), 100)}, homeless "
            f"{middle(of(name, 'homeless') - of(base, 'homeless'), 100, '{:+.2f}')} points")
    gain = of("own word is enough", "chosen, calling") - of(base, "chosen, calling")
    out("\nWHAT THE GAIN FROM TRUSTING PEOPLE'S OWN WORD DEPENDS ON (rank correlation)")
    link = [rank_correlation(z["numbers"][:, i], gain) for i in range(len(KEPT))]
    for i in np.argsort(-np.abs(link))[:5]:
        out(f"    {KEPT[i]:<20}{link[i]:+.2f}")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, grey, sand = "#257de0", "#b93c07", "#555555", "#e08a4f"
    f, names = z["found"], list(SOCIETIES)

    def of(name, measure):
        return f[:, names.index(name), MEASURES.index(measure)]

    def label(name):
        return name[0].upper() + name[1:]
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(7.2, 6.4),
                                         gridspec_kw={"width_ratios": [1.15, 1]})

    # a: whose path counts?
    shown = ["Swedish-like", "a strict official", "an official decides", "people nearby decide",
             "own word is enough", "job guarantee + own word", "full basic income"]
    for y, name in enumerate(shown):
        easy = np.median(of(name, "chosen, easy to show")) * 100
        hard = np.median(of(name, "chosen, hard to show")) * 100
        a.plot([hard, easy], [y, y], color="#bbbbbb", lw=2, zorder=1)
        a.plot(easy, y, "o", color=blue, ms=6, label="easy to show (a course)" if not y else None)
        a.plot(hard, y, "D", color=red, ms=5, label="hard to show (care, silence)"
               if not y else None)
    a.set(yticks=range(len(shown)), yticklabels=[label(n) for n in shown], ylim=(6.6, -2.1),
          xlabel="living securely, as they would choose\n(% of people with a calling)")
    a.legend(frameon=False, loc="upper left", bbox_to_anchor=(-0.02, 1.02), handletextpad=0.3)
    a.set_title("a  Who decides whose path counts?")

    # b: the Dutch trial
    old, level, x = tries()
    i = FOUND.index("freed from job search, health")
    rows = [("Dutch trials: no clear effect\n(grey: the range we accept)", 0.0, -0.2, 0.2, grey)]
    for text, values, colour in (("Our model, before", x[old, i], red),
                                 ("Our model, corrected", z["fit"][:, i], blue)):
        lo, mid, hi = np.quantile(values, [0.05, 0.5, 0.95])
        rows.append((f"{text}: {mid:.2f}", mid, lo, hi, colour))
    b.axvline(0, color="#999999", lw=0.8, ls=":", ymax=0.8)
    for y, (text, mid, lo, hi, colour) in enumerate(rows):
        b.plot([lo, hi], [y, y], color=colour, lw=2, alpha=0.5, solid_capstyle="round")
        if y:
            b.plot(mid, y, "o", color=colour, ms=6)
        b.text(lo, y - 0.2, text, color=colour, va="bottom")
    b.set(yticks=[], ylim=(2.5, -0.7), xlabel="better health when released from job search\n"
          "(standard deviations)")
    b.spines["left"].set_visible(False)
    b.set_title("b  Does freedom from demands heal?")

    # c: what comes back?
    shown = ["own word is enough", "people nearby decide", "an official decides",
             "no search requirement", "job guarantee + own word", "full basic income"]
    y = np.arange(len(shown))
    paid = [np.median(of(n, "hours") - of("Swedish-like", "hours")) * 100 for n in shown]
    back = [np.median(of(n, "given") + of(n, "shared") - of("Swedish-like", "given")
                      - of("Swedish-like", "shared")) * 100 for n in shown]
    c.barh(y - 0.19, paid, 0.36, color="#9aa3ad", label="paid work")
    c.barh(y + 0.19, back, 0.36, color=blue, label="given to others and shared work")
    c.axvline(0, color="#333333", lw=0.8, ymax=0.83)
    c.set(yticks=y, yticklabels=[label(n) for n in shown], ylim=(5.6, -1.9),
          xlabel="change in time, average for everyone\n(% of full time)")
    c.legend(frameon=False, loc="upper left", bbox_to_anchor=(-0.02, 1.02), handlelength=1.2)
    c.set_title("c  Less paid work, more given?")

    # d: what a refusal does to the one who gets it
    texts = ["In work", "Ill or exhausted", "Securely provided for"]
    y = np.arange(3)
    for i, (row, colour, text) in enumerate(((0, red, "refused sick pay"),
                                             (2, sand, "own plan refused"))):
        x = z["refused"][:, row, :3] * 100
        lo, mid, hi = np.nanquantile(x, [0.25, 0.5, 0.75], axis=0)
        at = y + 0.38 * i - 0.19
        d.barh(at, mid, 0.36, color=colour, label=text)
        d.hlines(at, lo, hi, color="#333333", lw=0.9)
        for k, v in enumerate(mid):
            d.text(hi[k] + 1.2 if v > -1 else lo[k] - 1.2, at[k], f"{v:+.0f}".replace("-0", "0"),
                   va="center", ha="left" if v > -1 else "right", fontsize=7.5)
    d.axvline(0, color="#333333", lw=0.8, ymax=0.8)
    d.set(yticks=y, yticklabels=texts, ylim=(2.5, -1.2), xlim=(-22, 38),
          xlabel="first year, compared with the same people\nwithout a refusal (percentage points)")
    d.legend(frameon=False, loc="upper left", bbox_to_anchor=(-0.02, 1.02), handlelength=1.2)
    d.set_title("d  What does a refusal do?")
    for axis in (a, b, c, d):
        axis.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(h_pad=2.2, w_pad=1.5)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=200)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--keep-numbers", action="store_true",
                   help="use judging_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v083_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
    draw(saved, "v083_who_decides.png")
