"""Can an institution be caught in distrust, and does it pay to be open? (v0.11.1)

    python3 trusting.py                 all of it (about 65 min on 2 cores)
    python3 trusting.py --quick         a rough look
    python3 trusting.py --keep-numbers  no new search for numbers that fit
    python3 trusting.py --redraw        tables and figure from saved results

Paper XIII of Governance as Engineering describes a trap: people who do not trust an institution
do not help it to work, so it works badly, so they trust it less. We give people trust, fit it to
what surveys and trials have found, and look for the trap: with the links as strong as they seem
to be, and with links that are stronger.

The predictions were written down before anything was run: see PREDICTIONS_v0111.md.
"""
import argparse
import copy
import csv
import os

import numpy as np

import check
import paper_thirteen_again
from calibrate import NATURE, TRUST, fits
from care_currency import BASIC
from coupling import nature, shocks, trust
from coupling.people import SEEKING
from coupling.world import World
from living_nature import fitting as nature_societies
from seeing_late import government
from sick_pay import SOCIETIES as SICK, build, fitting as societies
from unpaid_care import in_parallel, run_for
from who_decides import middle

FITTING = "trust_numbers.csv"
RANGES = {"trust_level": (0.5, 0.75), "trust_return": (0.01, 0.12), "trust_let_down": (0, 0.06),
          "trust_lost_job": (0, 0.12), "trust_checked": (0, 0.03), "trust_refused": (0, 0.3),
          "trust_hard_times": (0, 0.3), "trust_spreads": (0, 0.05), "trust_scar": (0, 0.01),
          "stays_away": (0.1, 0.9), "trust_rules": (0, 0.8)}
SEARCHED = list(RANGES)

# what the numbers have to agree with: (found, lowest and highest we accept, source)
EVIDENCE = {
    "people with high trust": (0.43, 0.36, 0.52,
        "trust in the government 6-10 on a scale to 10, Sweden 2023 (OECD)"),
    "... fewer among the worse off": (-0.20, -0.30, -0.03,
        "people with money worries, Sweden 2025, OECD 18; here the half with least savings. We "
        "accept less, since part of it has other causes"),
    "after losing a job": (-0.05, -0.09, -0.02,
        "on a scale to 1, Britain, the same people over time (Devine and Valgarðsson 2023)"),
    "when 5 in 100 more lack work": (-0.025, -0.05, -0.005,
        "-0.015 to -0.035, regions of Europe 2000-2017 (Algan et al. 2017)"),
    "a year without demands": (0.078, 0.02, 0.13,
        "people on social assistance in Nijmegen, by lot, trust in local government (Betkó et "
        "al. 2022)"),
    "how much one person varies": (0.33, 0.005, 0.40,
        "compared with how much people differ, five countries (Devine and Valgarðsson 2023); an "
        "upper limit, since part of it is how people happen to answer"),
}


def begin(w, **changes):
    """People start to have trust, at their own level."""
    w.s = w.s.with_changes(trust=True, **changes)
    trust.start(w)
    return w


def repeat_studies(job):
    """The same questions as in the surveys and trials."""
    numbers, seed = job
    w = begin(run_for(World(build(numbers), 2000, seed), 132))
    past = []
    for _ in range(72):
        w.one_month()
        past.append(w.trust)
    past = np.array(past[12:])
    high, worse_off = w.trust >= trust.HIGH, w.savings < np.median(w.savings)
    seen = [high.mean(), high[worse_off].mean() - high[~worse_off].mean()]
    # who loses a job in a year, compared with those who do not
    calm = copy.deepcopy(w)
    before, worked = calm.trust, calm.employed
    free = copy.deepcopy(w)                    # people on assistance, half of them left in peace
    claims = trust.checked(w) & (w.savings < w.s.savings_limit * w.price)
    lot = np.random.default_rng(241_000 + seed).random(w.n) < 0.5
    free.exempt = free.exempt | (claims & lot)
    crisis = copy.deepcopy(w)
    shocks.hit(crisis, "long recession", None)
    for _ in range(12):
        calm.one_month()
        free.one_month()
    change = calm.trust - before
    lost = worked & ~calm.employed & (calm.path == SEEKING)
    seen.append(change[lost].mean() - change[worked & calm.employed].mean())
    without, falls = [], []
    for month in range(36):
        crisis.one_month()
        if month >= 12:
            calm.one_month()
            without.append(calm.employed.mean() - crisis.employed.mean())
            falls.append(crisis.trust.mean() - calm.trust.mean())
    seen.append(np.mean(falls) / max(np.mean(without), 1e-9) * 0.05)
    seen.append((free.trust - before)[claims & lot].mean() if (claims & lot).any() else 0)
    seen[-1] -= (free.trust - before)[claims & ~lot].mean() if (claims & ~lot).any() else 0
    seen.append(past.var(axis=0).mean() / past.mean(axis=0).var())
    return dict(zip(EVIDENCE, seen))


def search(jobs, draws=10, most=200, keep=1):
    """Numbers about trust, for each combination that already fits Sweden."""
    r = np.random.default_rng(102)
    base = societies(most)
    work = [({**x, **{k: r.uniform(*limits) for k, limits in RANGES.items()}}, i)
            for i, x in enumerate(base) for _ in range(draws)]
    found = in_parallel(repeat_studies, work, jobs, 4)
    good = [all(fits(f, EVIDENCE).values()) for f in found]
    print(f"{sum(good)} of {len(work)} combinations fit what is known about trust")
    for name in EVIDENCE:
        values = np.array([f[name] for f in found])
        print(f"  {name:<32}{np.mean([fits(f, EVIDENCE)[name] for f in found]):>5.0%} fit   "
              f"{middle(values, 1, '{:.3f}')}")
    with open(FITTING, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["society"] + SEARCHED + ["= " + k for k in EVIDENCE])
        for i in range(len(base)):
            mine = [j for j, (_, place) in enumerate(work) if place == i and good[j]][:keep]
            for j in mine:
                out.writerow([i] + [f"{work[j][0][k]:.5g}" for k in SEARCHED]
                             + [f"{found[j][k]:.4f}" for k in EVIDENCE])


def rows(most):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), FITTING)) as f:
        return [{k: float(v) for k, v in row.items()} for row in list(csv.DictReader(f))[:most]]


def fitting(most, with_nature=False):
    """Societies that fit Sweden and what is known about trust, each with its own seed."""
    base = nature_societies(200) if with_nature else societies(200)
    return [({**base[int(x["society"])], **{k: x[k] for k in SEARCHED}}, int(x["society"]))
            for x in rows(most)]


# ---- is there a trap? ---------------------------------------------------------------------------
SOCIETIES = {
    "Swedish-like": {},
    "stricter rules": {"exempt_unwell": False, "sanction_months": 3},
    "hardly any safety net": SICK["... and hardly any safety net"],
    "basic income": {**BASIC, "guarantee": 0.95},
}
STARTS = {"as usual": (0.0, 0.0), "after a scandal": (0.5, 0.0), "another history": (0.5, 0.5)}
#                                share of trust lost at the start: now, and in people's own level
STRONGER = [2, 4, 8, 16]                                   # times as strong links
LINKS = ["trust_let_down", "trust_lost_job", "trust_checked", "trust_refused",
         "trust_hard_times", "stays_away", "trust_rules"]
WAYS = [(name, start, 1) for name in SOCIETIES for start in STARTS] + [
    (name, start, times) for times in STRONGER
    for name in ("Swedish-like", "hardly any safety net")
    for start in ("as usual", "after a scandal")] + [
    (name, start, -times) for times in (1, 4, 16)          # minus: all trust has to be earned
    for name in ("Swedish-like", "hardly any safety net")
    for start in ("as usual", "after a scandal")]
YEARS = 30
SEEN = ["trust", "secure", "unwell", "in work", "stays away"]


def years_of(w, years):
    """One row per year, one column per name in SEEN."""
    out = np.zeros((years, len(SEEN)))
    for year in range(years):
        for _ in range(12):
            w.one_month()
            out[year] += [w.trust.mean(), w.secure().mean(), w.unwell.mean(), w.employed.mean(),
                          w.stays_away.mean()]
    return out / 12


def _trap(job):
    """Ten years for trust to settle, then the scandal, or another past, and thirty years."""
    numbers, seed = job
    calm = {name: run_for(World(build(numbers, **more), 1000, seed), 132)
            for name, more in SOCIETIES.items()}
    out, wrong = [], 0.0
    for name, start, times in WAYS:
        w = begin(copy.deepcopy(calm[name]), **{
            k: min(numbers[k] * abs(times), 1.0) for k in LINKS}, trust_earned=times < 0)
        for _ in range(120):
            w.one_month()
        now, own_level = STARTS[start]
        w.trust, w.trust_home = w.trust * (1 - now), w.trust_home * (1 - own_level)
        out.append(years_of(w, YEARS))
        wrong = max(wrong, w.books_error, w.goods_error)
    return np.array(out), wrong


# ---- a long recession ---------------------------------------------------------------------------
ANSWERS = {"no recession": {}, "nobody acts": {}, "two years late": government(24, 0.5)}
CRISES = [(name, answer, matters) for name in ("Swedish-like", "hardly any safety net")
          for answer in ANSWERS for matters in (True, False)]


def _recession(job):
    """Twelve years, once with trust that matters and once with trust that is only measured."""
    numbers, seed = job
    out = []
    calm = {name: run_for(World(build(numbers, jg_for_unwell=False, **SOCIETIES[name]), 2000,
                                seed), 132) for name in ("Swedish-like", "hardly any safety net")}
    for name, answer, matters in CRISES:
        w = begin(copy.deepcopy(calm[name]), **{} if matters else {"stays_away": 0.0})
        for _ in range(60):
            w.one_month()
        w.s = w.s.with_changes(**ANSWERS[answer])
        if answer != "no recession":
            shocks.hit(w, "long recession", None)
        out.append(years_of(w, 12))
    return np.array(out)


# ---- open, vague or hidden ----------------------------------------------------------------------
LIMITS = {"nature_rule": "officials", "limits_by": "quota", "limits_delay": 1,
          "limits_average": True}
ALONE = {"official_watch": 0.0}                            # nobody checks who keeps to them
NEWS = {"nothing said": {}, "open": {"news": "open"}, "vague": {"news": "vague"},
        "hidden": {"news": "hidden"}, "after a scandal": {},
        "unchecked": ALONE, "unchecked, open": {**ALONE, "news": "open"},
        "unchecked, vague": {**ALONE, "news": "vague"},
        "unchecked, hidden": {**ALONE, "news": "hidden"},
        "unchecked, after a scandal": ALONE,
        "no officials": {"nature_rule": "none"}}
TOLD = ["trust", "nature", "secure", "keeps to limits", "goods"]


def _news(job):
    """Fifty years with limits set by officials, and once a year a word about how it goes."""
    numbers, seed = job
    calm = begin(run_for(World(build(numbers), 1000, seed), 132))
    for _ in range(72):                                    # trust settles first
        calm.one_month()
    out = []
    for name, more in NEWS.items():
        w = copy.deepcopy(calm)
        w.s = w.s.with_changes(nature=True, **{**LIMITS, **more})
        nature.start(w)
        if "scandal" in name:
            w.trust = w.trust * 0.5
        years = np.zeros((50, len(TOLD)))
        for year in range(50):
            for _ in range(12):
                w.one_month()
                years[year] += [w.trust[w.users].mean(), w.alive.mean(), w.secure().mean(),
                                (w.keeps_rules | ~w.tempted).mean(), w.output / w.n]
        out.append(years / 12)
    return np.array(out)


SAVED = "v0111_scores.npz"


def run_all(a):
    if not (a.quick or a.keep_numbers):
        search(a.jobs)
    most = 12 if a.quick else 100
    people, places = fitting(most), [x for x in fitting(200, True) if x[0]["nature_room"] < 1]
    traps, wrong = zip(*in_parallel(_trap, people, a.jobs))
    crises = in_parallel(_recession, people, a.jobs)
    news = in_parallel(_news, places[:most], a.jobs)
    np.savez_compressed(
        SAVED, traps=np.array(traps, np.float32), errors=np.array(wrong),
        crises=np.array(crises, np.float32), news=np.array(news, np.float32),
        links=[[x[k] for k in SEARCHED] for x, _ in people],
        news_links=[[x[k] for k in SEARCHED] for x, _ in places[:most]])


# ---- tables and figure --------------------------------------------------------------------------
class Results:
    """Saved results, looked up by name."""
    def __init__(self, z):
        self.traps, self.crises, self.news = z["traps"], z["crises"], z["news"]
        self.watch_links = z["news_links"][:, SEARCHED.index("trust_rules")]

    def trap(self, society, start, times, what="trust"):
        """Year by year, one row per combination."""
        return self.traps[:, WAYS.index((society, start, times)), :, SEEN.index(what)]

    def gap_left(self, society, start, times, year):
        """Of the trust that was lost at the start, how much is still missing?"""
        gap = self.trap(society, "as usual", times) - self.trap(society, start, times)
        return gap[:, year - 1] / np.maximum(gap[:, 0], 0.02)

    def crisis(self, society, answer, matters, what):
        return self.crises[:, CRISES.index((society, answer, matters)), :, SEEN.index(what)]

    def harm(self, society, answer, matters):
        """Insecure people, of a hundred, that the recession brings, on average over 12 years."""
        return 100 * (self.crisis(society, "no recession", matters, "secure")
                      - self.crisis(society, answer, matters, "secure")).mean(axis=1)

    def told(self, news, what, first=40, last=50):
        return self.news[:, list(NEWS).index(news), first:last, TOLD.index(what)].mean(axis=1)


def strength(times):
    return ("earned, " if times < 0 else "") + ("as found" if abs(times) == 1
                                                else f"{abs(times)} times as strong")


def report(z, checks, out=print):
    r = Results(z)
    out("Coupling model v0.11.1: trust\n"
        f"{len(r.traps)} combinations that fit Sweden and what is known about trust; for nature "
        f"{len(r.news)} where we\ntake more than it gives. Simulated. Medians, middle 90% in "
        "brackets. Trust goes from 0 to 100.\n")
    out("CHECKS")
    for line in checks:
        out(line)
    out(f"  in these societies: books and goods balance to {z['errors'].max():.0e}")
    out("\nDOES THIS TRUST RESEMBLE REAL TRUST?")
    for name, (found, low, high, source) in EVIDENCE.items():
        ours = middle(np.array([x["= " + name] for x in rows(200)]), 1, "{:.3f}")
        out(f"  {name:<32}{ours:<26}found {found:g} (we accept {low:g} to {high:g})\n"
            f"  {'':<32}{source}")

    out("\nIS THERE A TRAP? Half of all trust is lost at once, and nothing else changes")
    out(f"  {'':<24}{'links':<28}{'trust, usual':<14}{'still missing after':<30}{'most in'}")
    out(f"  {'':<24}{'':<28}{'':<14}{'5 years':<10}{'10 years':<10}{'30 years':<10}any case")
    for society, start, times in WAYS:
        if start != "after a scandal":
            continue
        left = [r.gap_left(society, start, times, y) for y in (5, 10, 30)]
        out(f"  {society:<24}{strength(times):<28}"
            f"{100 * np.median(r.trap(society, 'as usual', times)[:, -10:]):<14.0f}"
            + "".join(f"{np.median(x):<10.0%}" for x in left) + f"{left[-1].max():.0%}")
    out("  still missing: % of the trust lost in the scandal; most in any case: after 30 years")

    out("\nTHE SAME RULES, ANOTHER HISTORY. People's own level of trust is half as high")
    out(f"  {'':<24}{'trust, last ten years':<34}{'secure, last ten years':<34}fewer secure")
    for society in SOCIETIES:
        def late(start, what):
            return 100 * r.trap(society, start, 1, what)[:, -10:].mean(axis=1)
        out(f"  {society:<24}" + "".join(
            f"{np.median(late('as usual', what)):.1f} against "
            f"{np.median(late('another history', what)):<20.1f}" for what in ("trust", "secure"))
            + middle(late("as usual", "secure") - late("another history", "secure"), 1, "{:.1f}"))
    out("  which rules go with more trust, for the same people? difference from Swedish-like, "
        "points")
    usual = 100 * r.trap("Swedish-like", "as usual", 1)[:, -10:].mean(axis=1)
    for society in list(SOCIETIES)[1:]:
        there = 100 * r.trap(society, "as usual", 1)[:, -10:].mean(axis=1)
        out(f"    {society:<24}{middle(there - usual, 1, '{:+.1f}')}")

    out("\nA LONG RECESSION, with trust that matters and with trust that does nothing")
    for society in ("Swedish-like", "hardly any safety net"):
        for answer in ("nobody acts", "two years late"):
            harm, without = r.harm(society, answer, True), r.harm(society, answer, False)
            more = (harm - without) / np.median(without)
            out(f"  {society:<24}{answer:<16}insecurity {middle(harm, 1, '{:.1f}')}"
                f"   more because of trust {middle(more, 100, '{:+.0f}')}%")
    for what in ("trust", "in work", "secure"):
        out(f"  {what}: change from no recession, Swedish-like, nobody acts, points, year 1 to 12")
        gap = 100 * (r.crisis("Swedish-like", "nobody acts", True, what)
                     - r.crisis("Swedish-like", "no recession", True, what))
        out("    " + "".join(f"{x:>6.1f}" for x in np.median(gap, axis=0)))

    out("\nOPEN, VAGUE OR HIDDEN? Limits on nature set by officials, last ten of fifty years")
    out(f"  {'':<28}{'trust of users':<22}{'nature alive, %':<22}{'worn down':<11}"
        f"{'keep to limits, year 1-10':<27}")
    for news in NEWS:
        out(f"  {news:<28}{middle(r.told(news, 'trust'), 100, '{:.0f}'):<22}"
            f"{middle(r.told(news, 'nature'), 100, '{:.0f}'):<22}"
            f"{(r.told(news, 'nature') < 0.3).mean():<11.0%}"
            f"{100 * np.median(r.told(news, 'keeps to limits', 0, 10)):.0f}%")
    for case in ("", "unchecked, "):
        for a, b in (("open", "vague"), ("open", "nothing said"), ("open", "hidden")):
            b = case + b if b != "nothing said" or not case else "unchecked"
            gap = 100 * (r.told(case + a, "nature") - r.told(b, "nature"))
            strong = r.watch_links > np.median(r.watch_links)
            out(f"    {case + a} against {b:<20} nature {middle(gap, 1, '{:+.1f}')}; if trust "
                f"matters much for rules {np.median(gap[strong]):+.1f}")


def draw(z, path):
    """The figure for the site."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "xtick.labelsize": 7.5,
                         "ytick.labelsize": 7.5, "axes.titlelocation": "left",
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
    blue, red, orange, grey = "#257de0", "#b93c07", "#c98500", "#6b6b6b"
    r = Results(z)
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.2))
    year = np.arange(1, YEARS + 1)
    ax = axes[0, 0]
    for start, text, color in (("as usual", "As usual", grey),
                               ("after a scandal", "After a scandal", blue),
                               ("another history", "Another history", red)):
        ax.plot(year, 100 * np.median(r.trap("Swedish-like", start, 1), axis=0), color=color,
                lw=1.8, label=text)
    for start, color in (("as usual", grey), ("after a scandal", orange)):
        ax.plot(year, 100 * np.median(r.trap("Swedish-like", start, 16), axis=0), color=color,
                ls="--", lw=1.4, label="... with 16 times\nstronger links"
                if start == "after a scandal" else None)
    ax.set(ylim=(0, 72), xlim=(0, 30), xlabel="years", ylabel="average, 0 to 100")
    ax.legend(frameon=False, fontsize=7, loc="lower right", ncol=2)
    ax.set_title("a  Trust, with the same rules")
    ax = axes[0, 1]
    names = ["Swedish-\nstyle rules", "Stricter\nrules", "Hardly any\nsafety net",
             "Basic\nincome"]
    for shift, start, text, color in ((-0.2, "as usual", "As usual", grey),
                                      (0.2, "another history", "Another history", red)):
        for i, society in enumerate(SOCIETIES):
            value = 100 - 100 * np.median(
                r.trap(society, start, 1, "secure")[:, -10:].mean(axis=1))
            ax.bar(i + shift, value, 0.36, color=color, label=text if i == 0 else None)
            ax.text(i + shift, value + 0.6, f"{value:.1f}" if value < 10 else f"{value:.0f}",
                    ha="center", va="bottom", fontsize=7)
    ax.set(xticks=range(4), xticklabels=names, ylabel="% of people", ylim=(0, 52))
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    ax.set_title("b  Insecure, by rules and history")
    ax = axes[1, 0]
    years = np.arange(1, 13)
    for what, text, color in (("in work", "In work", blue), ("trust", "Trust", red)):
        gap = 100 * (r.crisis("Swedish-like", "nobody acts", True, what)
                     - r.crisis("Swedish-like", "no recession", True, what))
        ax.plot(years, np.median(gap, axis=0), color=color, lw=1.8, label=text)
    ax.axhline(0, color=grey, lw=0.8, ls=":")
    ax.set(xlabel="years after the recession began", ylabel="change, points of 100",
           xlim=(1, 12), xticks=range(2, 13, 2))
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    ax.set_title("c  A long recession")
    ax = axes[1, 1]
    shown = {"unchecked": "Nothing\nsaid", "unchecked, open": "Open",
             "unchecked, vague": "Vague", "unchecked, hidden": "Hidden"}
    for shift, what, text, color in ((-0.2, "trust", "Trust of users", red),
                                     (0.2, "nature", "Nature alive", blue)):
        for i, news in enumerate(shown):
            value = 100 * np.median(r.told(news, what))
            ax.bar(i + shift, value, 0.36, color=color, label=text if i == 0 else None)
            ax.text(i + shift, value + 1, f"{value:.0f}", ha="center", va="bottom", fontsize=7)
    ax.set(xticks=range(4), xticklabels=list(shown.values()), ylabel="0 to 100", ylim=(0, 85))
    ax.legend(frameon=False, fontsize=7, loc="upper left", ncol=2)
    ax.set_title("d  Bad news about nature, limits unchecked")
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
    p.add_argument("--keep-numbers", action="store_true",
                   help="use trust_numbers.csv as it is, without a new search")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        run_all(a)
    checks, _ = check.run_all(quiet=True)
    saved = np.load(SAVED)
    with open("v0111_results.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(saved, checks, both)
        both()
        paper_thirteen_again.report(both)
    draw(saved, "v0111_trust.png")
