"""The model behind the page "Try it yourself" on the website. (v0.14.1, more choices in v0.15)

    python3 browser.py            run every society on the page (about 90 minutes)
    python3 browser.py --quick    a rough look, saved nowhere

The page shows saved results at once, for every combination of the choices below. It can also run
this very file in the visitor's own browser, with new people: `live` is what the page calls.
Nothing in the model is new here. Numbers, companies and slumps are those of slumps.py, and the
base that is filled up and mixed ownership those of sharing.py.
"""
import argparse
import copy
import itertools
import json
import os

import numpy as np

import sharing
import slumps
from coupling import shocks
from coupling.world import World
from slumps import ALL, BARE, FULL, JOBS, SLUMPS, WORKERS

# what a visitor can choose. The first letter of each choice gives a society its name: "snfkb"
CHOICES = {
    "support": {"sweden": {}, "little": BARE, "half": sharing.ON_TOP, "full": FULL,
                "base": {**sharing.FILLED, "fund_pays": True}},
    "jobs": {"none": {}, "guarantee": JOBS},
    "owners": {"few": {}, "workers": WORKERS, "all": ALL, "mixed": sharing.MIXED},
    "hours": {"keep": {}, "share": {"short_work": 0.5}},
    "money": {"budget": "by budget", "resources": "by resources"},
}
EVENTS = {"calm": None, **{k[:4]: v for k, v in SLUMPS.items()}}      # "like" 2009, or "deep"
SEEN = ["secure", "in work", "richest tenth", "poor left", "enforced", "inflation"]
SETTLE, BEFORE, AFTER = 50, 2, 10        # years: to settle, then what we see, around the event
VERSIONS, PEOPLE = 12, 2000
SAVED = "try-results.json"


def name(choice):
    return "".join(choice[k][0] for k in CHOICES)


def build(numbers, choice, **changes):
    rules = {}
    for k in ("support", "jobs", "owners", "hours"):
        rules.update(CHOICES[k][choice[k]])
    if "guarantee" in changes and "guarantee" not in rules:
        changes.pop("guarantee")         # only for societies with a basic income
    return slumps.build(numbers, CHOICES["money"][choice["money"]], **{**rules, **changes})


def year(w):
    """Live through a year. How was it, on average?"""
    k = [slumps.SEEN.index(x) for x in SEEN]
    return np.nanmean([(w.one_month(), np.array(slumps.now(w))[k])[1] for _ in range(12)], axis=0)


def begin(w, event, worry=1.0):
    """The event begins. `worry` makes a slump deeper or milder."""
    if EVENTS[event] is not None:
        size, months = EVENTS[event]
        w.s = w.s.with_changes(slump_size=worry * size * w.s.slump_size)
        shocks.hit(w, "slump", None)
        w.slump_months = w.slump_length = months
    return w


def one(job):
    """One society with one version of the numbers, and all three events. One row per year."""
    choice, numbers, seed, people = job
    w = World(build(numbers, choice), people, seed)
    for _ in range(SETTLE):
        year(w)
    first = [year(w) for _ in range(BEFORE)]
    rows = []
    for event in EVENTS:
        twin = begin(copy.deepcopy(w), event)
        rows.append(first + [year(twin) for _ in range(AFTER)])
    return np.array(rows)


def live(choice, event, version, seed, people=1000, worry=1.0, **changes):
    """The same for one event, a little at a time: gives how far it has come (0 to 1), and at last
    the rows. The page calls it with a seed of its own, so the people are new."""
    numbers = slumps.fitting(VERSIONS)[0][version % VERSIONS]
    w = World(build(numbers, choice, **changes), people, seed)
    rows, total = [], SETTLE + BEFORE + AFTER
    for i in range(total):
        if i == SETTLE + BEFORE:
            begin(w, event, worry)
        rows.append(year(w))
        yield (i + 1) / total
    yield np.array(rows[SETTLE:])


def whole(x):
    """Tenths of a percent (or thousandths of a month's need), to keep the file small."""
    return np.nan_to_num(np.round(1000 * x), nan=0, posinf=0, neginf=0).astype(int).tolist()


def summary(rows):
    """`rows`: versions x years x what we see. The middle, the lowest and highest but one, and
    each version's average over the years after the event."""
    in_order = np.sort(rows, axis=0)
    edge = 1 if len(rows) > 4 else 0
    return {"mid": whole(np.median(rows, axis=0).T), "low": whole(in_order[edge].T),
            "high": whole(in_order[-1 - edge].T), "each": whole(rows[:, BEFORE:].mean(axis=1).T)}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--quick", action="store_true")
    p.add_argument("--jobs", type=int, default=os.cpu_count())
    a = p.parse_args()
    versions, people = (2, 500) if a.quick else (VERSIONS, PEOPLE)
    sets = slumps.fitting(versions)[0]
    choices = [dict(zip(CHOICES, x)) for x in itertools.product(*CHOICES.values())]
    if a.quick:
        choices = choices[::7]
    found = slumps.in_parallel(one, [(c, x, i, people) for c in choices
                                     for i, x in enumerate(sets)], a.jobs)
    found = np.array(found).reshape(len(choices), len(sets), len(EVENTS), BEFORE + AFTER, -1)
    if a.quick:
        for c, x in zip(choices, found):
            print(name(c), dict(zip(SEEN, np.round(x[:, 0].mean(axis=(0, 1)), 3).tolist())))
        return
    results = {name(c): {e: summary(x[:, k]) for k, e in enumerate(EVENTS)}
               for c, x in zip(choices, found)}
    with open(SAVED, "w") as f:
        json.dump({"seen": SEEN, "versions": len(sets), "people": people, "before": BEFORE,
                   "societies": results}, f, separators=(",", ":"))
    print(f"{len(results)} societies saved in {SAVED}; copy it to site/src/lib/")


if __name__ == "__main__":
    main()
