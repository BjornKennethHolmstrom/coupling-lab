"""Do the conclusions of v0.14 to v0.16 stand when pay follows what people make? (v0.19)

    python3 earlier_again.py            all of it (about an hour and a half on 2 cores)
    python3 earlier_again.py --quick    a rough look
    python3 earlier_again.py --redraw   the tables from saved results

In v0.17.1 we found a fault that was as old as v0.14: when there were fewer machines each person
made less, but their pay stayed the same, so the owners bore every loss. Here the societies behind
the main conclusions live again, with the same people and the same luck, without and with the
correction.
"""
import argparse
import os

import numpy as np

import sharing
import slumps
import way_there
from slumps import SWEDISH
from unpaid_care import in_parallel
from way_there import GAINS, GROUPS
from who_decides import middle

FAULT, RIGHT = "as it was", "pay follows"
OWNERS = ["Swedish-like", "owned by workers", "owned by all", "full basic income"]
SHARED = ["Swedish-like", "60% on top", "60%, filled up", "mixed", "together"]
SLUMP = [(name, purse) for name in ("Swedish-like", "job guarantee") for purse in slumps.BOTH]
CHANGES = ["today", "fund", "base", "fund + flat base", "fund + base by need", "... all at once",
           "... and a job guarantee", "... taxes come later"]
JOBS = ([("owners", x) for x in OWNERS] + [("shared", x) for x in SHARED]
        + [("slump", x) for x in SLUMP] + [("change", "all of them")])
SAVED = "v019_earlier.npz"


def one(job):
    rule, kind, name, numbers, seed = job
    slumps.FIRMS["pay_follows"] = 1.0 if rule == RIGHT else 0.0
    if kind == "owners":
        return slumps.one(((name, SWEDISH), numbers, seed))[0]
    if kind == "shared":
        return sharing.one(((name, SWEDISH), numbers, seed))[0]
    if kind == "slump":
        return slumps.slump((name, numbers, seed))
    way_there.STARTS = {"like Sweden": ({}, SWEDISH, CHANGES)}
    lived = way_there.one(("like Sweden", numbers, seed))
    return [np.array([run[k] for run in lived]) for k in (0, 1)]


def run_all(a, rules=(FAULT, RIGHT)):
    sets, _ = slumps.fitting(2 if a.quick else a.combinations)
    saved = {}
    for rule in rules:
        lived = in_parallel(one, [(rule, *job, x, i) for i, x in enumerate(sets) for job in JOBS],
                            a.jobs)
        for k, (kind, name) in enumerate(JOBS):
            rows = lived[k::len(JOBS)]
            if kind == "change":
                saved[f"{rule}|years"] = np.array([x[0] for x in rows])
                saved[f"{rule}|gained"] = np.array([x[1] for x in rows])
            else:
                name = name if isinstance(name, str) else ", ".join(name)
                saved[f"{rule}|{kind}|{name}"] = np.array(rows)
    return saved


class Results:
    def __init__(self, z, rule):
        self.z, self.rule = z, rule

    def late(self, kind, name, what):
        """The average of the last fifty years, one number per combination"""
        seen = slumps.SEEN if kind == "owners" else sharing.SEEN
        return np.nanmean(self.z[f"{self.rule}|{kind}|{name}"][:, 50:, seen.index(what)], axis=1)

    def stands(self, kind, name):
        return sharing.stands(self.late(kind, name, "secure"), self.late(kind, name, "inflation"))

    def lost(self, name, purse):
        """Years of work lost per 100 people in ten years after a deep slump"""
        met = self.z[f"{self.rule}|slump|{name}, {purse}"]
        size = list(slumps.SLUMPS).index("deep")
        return -100 * met[:, :, size, slumps.MEETS.index("in work")].sum(axis=1)

    def gain(self, way, group, what="both"):
        return self.z[f"{self.rule}|gained"][:, CHANGES.index(way), GROUPS.index(group),
                                             GAINS.index(what)]

    def holds(self, way):
        rows = self.z[f"{self.rule}|years"][:, CHANGES.index(way)]
        secure, prices = (np.array([rows[:, y:y + 10, way_there.SEEN.index(k)].mean(axis=1)
                                    for y in range(1, 42)]) for k in ("secure", "inflation"))
        return sharing.stands(secure, prices).all(axis=0)


# version, what we said, two numbers to compare, and which should be the larger one
CLAIMS = [
    ("v0.14", "The richest tenth own less when all own the companies (% of wealth)",
     lambda r: 100 * r.late("owners", "Swedish-like", "richest tenth"),
     lambda r: 100 * r.late("owners", "owned by all", "richest tenth")),
    ("v0.14", "... or those who work there",
     lambda r: 100 * r.late("owners", "Swedish-like", "richest tenth"),
     lambda r: 100 * r.late("owners", "owned by workers", "richest tenth")),
    ("v0.14", "More are secure when all own them than when a few do (of 100)",
     lambda r: 100 * r.late("owners", "owned by all", "secure"),
     lambda r: 100 * r.late("owners", "Swedish-like", "secure")),
    ("v0.14", "... and fewer when those who work there do",
     lambda r: 100 * r.late("owners", "Swedish-like", "secure"),
     lambda r: 100 * r.late("owners", "owned by workers", "secure")),
    ("v0.14", "A job guarantee saves most work in a deep slump (years of work lost per 100)",
     lambda r: r.lost("Swedish-like", "by budget"), lambda r: r.lost("job guarantee", "by budget")),
    ("v0.14", "Less work is lost by resources than by budget",
     lambda r: r.lost("Swedish-like", "by budget"),
     lambda r: r.lost("Swedish-like", "by resources")),
    ("v0.15", "A base of 60% makes more people secure than today's rules (of 100)",
     lambda r: 100 * r.late("shared", "60%, filled up", "secure"),
     lambda r: 100 * r.late("shared", "Swedish-like", "secure")),
    ("v0.15", "... but fewer are in work",
     lambda r: 100 * r.late("shared", "Swedish-like", "in work"),
     lambda r: 100 * r.late("shared", "60%, filled up", "in work")),
    ("v0.15", "The poorest tenants have more with the base on top of insurance than filled up",
     lambda r: r.late("shared", "60% on top", "poor left"),
     lambda r: r.late("shared", "60%, filled up", "poor left")),
    ("v0.15", "Mixed ownership evens out wealth (the richest tenth, %)",
     lambda r: 100 * r.late("shared", "Swedish-like", "richest tenth"),
     lambda r: 100 * r.late("shared", "mixed", "richest tenth")),
    ("v0.15", "With a base and mixed ownership the tax is lower than with the base alone (%)",
     lambda r: 100 * r.late("shared", "60%, filled up", "tax"),
     lambda r: 100 * r.late("shared", "together", "tax")),
    ("v0.16", "The poorest tenth are without security for fewer months (of 100)",
     lambda r: 100 * r.gain("fund + flat base", "income 1", "insecure before"),
     lambda r: 100 * r.gain("fund + flat base", "income 1", "insecure after")),
    ("v0.16", "The poorest tenth gain from the fund and the base (%)",
     lambda r: 100 * r.gain("fund + flat base", "income 1"), lambda r: 0 * r.gain("fund", "all")),
    ("v0.16", "The best-off tenth lose more than the poorest gain (%)",
     lambda r: -100 * r.gain("fund + flat base", "income 10"),
     lambda r: 100 * r.gain("fund + flat base", "income 1")),
    ("v0.16", "A flat base gives the poorest more than one by need (%)",
     lambda r: 100 * r.gain("fund + flat base", "income 1"),
     lambda r: 100 * r.gain("fund + base by need", "income 1")),
    ("v0.16", "With a job guarantee as well the poorest gain more (%)",
     lambda r: 100 * r.gain("... and a job guarantee", "income 1"),
     lambda r: 100 * r.gain("fund + flat base", "income 1")),
    ("v0.16", "All at once gives the poorest more than step by step (%)",
     lambda r: 100 * r.gain("... all at once", "income 1"),
     lambda r: 100 * r.gain("fund + flat base", "income 1")),
]


def report(z, out=print):
    count = len(z[f"{RIGHT}|years"])
    out(f"Coupling model v0.19: v0.14 to v0.16 again, when pay follows what people make\n{count} "
        "combinations of numbers. Medians (middle 90%). Simulated.\n\n'holds' = the first number "
        "is larger than the second, in this many combinations")
    for version, text, a, b in CLAIMS:
        out(f"\n{version}  {text}")
        for rule in (FAULT, RIGHT):
            r = Results(z, rule)
            x, y = a(r), b(r)
            out(f"   {rule:<12} {middle(x, 1, '{:.1f}'):>22} against {middle(y, 1, '{:.1f}'):>22}"
                f"   holds in {(x > y).sum()} of {count}")
    out("\nHow many hold together?")
    for text, seen in (
            ("v0.14  full basic income", lambda r: r.stands("owners", "full basic income")),
            ("v0.15  60%, filled up", lambda r: r.stands("shared", "60%, filled up")),
            ("v0.15  together", lambda r: r.stands("shared", "together")),
            ("v0.16  fund + flat base", lambda r: r.holds("fund + flat base")),
            ("v0.16  ... all at once", lambda r: r.holds("... all at once")),
            ("v0.16  ... taxes come later", lambda r: r.holds("... taxes come later"))):
        out(f"   {text:<32}" + ", ".join(f"{rule}: {seen(Results(z, rule)).sum()} of {count}"
                                        for rule in (FAULT, RIGHT)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--combinations", type=int, default=24)
    p.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--redraw", action="store_true")
    a = p.parse_args()
    if not a.redraw:
        np.savez_compressed(SAVED, **run_all(a))
    with open("v019_earlier.txt", "w") as f:
        def both(text=""):
            print(text)
            f.write(text + "\n")
        report(np.load(SAVED), both)
