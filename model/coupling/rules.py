"""The institutions, written as rules anyone can read.

Each rule follows Elinor Ostrom's grammar: WHO may/must do WHAT, WHEN, or ELSE what.
The text is for people; the small functions after it do the same thing to the simulation.
`python3 run.py --rules` prints the rules of every society.

To try a new institution, write a function that returns a Rule and add it in `rules_for`.
"""
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

from . import together
from .care import kin_time_off
from .people import SEEKING
from .settings import RENT


def everyone(w):
    return np.ones(w.n, bool)


@dataclass
class Rule:
    name: str
    who: str
    may_or_must: str
    what: str
    when: str
    otherwise: str
    applies_to: Callable                # which people the rule is about
    condition: Callable                 # who among them meets the condition
    effect: Callable                    # what happens to those who do
    else_effect: Optional[Callable] = None     # and to those who don't
    paperwork: float = 0.0              # 0 = automatic, 1 = very demanding

    def apply(self, w, only=None):
        people = self.applies_to(w)
        if only is not None:            # these rules are only for some (see changeover.py)
            people = people & only
        if self.paperwork > 0:          # some never get through the paperwork
            burden = w.form_trouble * self.paperwork * w.s.paperwork_burden
            people = people & (w.luck.paperwork >= burden)
        if self.paperwork > 0.1:        # some never ask, since they do not trust those who decide
            people = people & ~w.stays_away
        meets = self.condition(w)
        self.effect(w, people & meets)
        if self.else_effect is not None:
            self.else_effect(w, people & ~meets)

    def __str__(self):
        when = "" if self.when == "always" else f", if {self.when}"
        otherwise = "" if self.otherwise == "-" else f" Otherwise {self.otherwise}."
        return f"{self.name}: {self.who} {self.may_or_must} {self.what}{when}.{otherwise}"


# ---- support in money ----------------------------------------------------------------------
def fill_up(w, amount):
    """If a basic income comes first, other support only pays what is lacking."""
    return np.maximum(0, amount - w.basic) if w.s.guarantee_first is True else amount


def benefit(s):
    """Support for people without a job, with up to five conditions. With none of them left it
    is an income guarantee."""
    def entitled(w):
        out_of_work = ~w.employed & ~w.in_jg
        waited = w.jobless_months > s.benefit_wait
        return (np.where(out_of_work, waited, s.benefit_in_work)
                & (together.purse(w) < s.savings_limit * w.price) & (w.sanctioned == 0))

    def meets_requirements(w):
        return w.complied | w.employed | w.in_jg       # only the jobless have to search

    def pay(w, who):
        paid = np.maximum(0, together.lacks(w, s.benefit * w.need_indexed - w.earnings
                                            - w.support - w.fund_part)[who])
        w.support[who] += paid
        w.on_benefit[who] = paid > 0

    def sanction(w, who):
        w.sanctioned[who] = s.sanction_months

    who = "people out of work" + (f" for more than {s.benefit_wait} month" * (s.benefit_wait > 0))
    who = "everyone" if s.benefit_in_work and s.benefit_wait == 0 else who
    who += " or on low pay" if s.benefit_in_work and s.benefit_wait > 0 else ""
    if np.isfinite(s.savings_limit):
        who += f" with savings below {s.savings_limit:g} month of need"
    return Rule("Benefit", who, "may",
                f"receive {s.benefit:.0%} of need" + ", minus earnings" * s.benefit_in_work,
                ("they meet the job-search requirements" + " or are unwell" * s.exempt_unwell
                 + " or have a plan of their own" * s.other_ways_count)
                if s.must_search else "always",
                (f"it is withdrawn for {s.sanction_months} months" if s.sanction_months else
                 "it is not paid that month") if s.must_search else "-",
                applies_to=entitled,
                condition=meets_requirements if s.must_search else everyone,
                effect=pay, else_effect=sanction if s.must_search else None,
                paperwork=s.benefit_paperwork)


def insurance(s):
    """Part of the last pay, for members who have worked long enough. It falls with time."""
    def pay(w, who):
        rate = np.zeros(w.n)
        for month, share in reversed(s.insurance):
            rate[w.insurance_used < month] = share
        rate[w.insurance_used >= w.insurance_length] = 0
        amount = np.minimum(rate * w.last_pay, s.insurance_cap * w.price)
        amount = np.maximum(amount, s.insurance_after * w.need_indexed)
        w.support[who] += fill_up(w, amount)[who]
        w.insurance_used[who] += 1
    steps = ", then ".join(f"{share:.0%}" for _, share in s.insurance)
    return Rule("Unemployment insurance", "members who have lost a job", "may",
                f"receive {steps} of their last pay for up to {s.insurance[-1][0]} months, "
                f"and {s.insurance_after:.0%} of need after that",
                f"they had worked for {s.insurance_work} months", "-",
                applies_to=lambda w: (w.insured & ~w.employed & ~w.in_jg & (w.path == SEEKING)
                                      & ~w.on_sick_pay),
                condition=lambda w: w.insurance_length > 0, effect=pay)


def sick_pay(s):
    """For people without a job who are ill or exhausted. It ends when they are well again."""
    def pay(w, who):
        amount = np.minimum(s.sick_pay * w.last_pay, s.insurance_cap * w.price)
        w.support[who] += fill_up(w, np.maximum(amount, s.sick_floor * w.need_indexed))[who]
        w.on_sick_pay[who] = True
    until = f" or were so in the last {s.grace_months} months" if s.grace_months else ""
    return Rule("Sick pay", "people without a job who are ill or exhausted" + until, "may",
                f"receive {s.sick_pay:.0%} of their last pay, at least {s.sick_floor:.0%} of need",
                "always", "-", condition=everyone, effect=pay,
                applies_to=lambda w: (~w.employed & ~w.in_jg & (w.unwell | (w.grace_left > 0))
                                      & (w.not_ill_enough == 0)))


def absence_pay(s):
    def pay(w, who):
        amount = np.minimum(s.absence_pay * w.sick_leave_pay * (1 - w.tax),
                            s.insurance_cap * w.price)
        w.support[who] += amount[who]
    return Rule("Sick leave", "people with a job who are ill or exhausted", "may",
                f"stay at home with {s.absence_pay:.0%} of the pay they lose", "always", "-",
                applies_to=lambda w: w.absent > 0, condition=everyone, effect=pay)


def leave_pay(s):
    def pay(w, who):
        amount = np.minimum(s.leave_pay * w.last_pay, s.insurance_cap * w.price)
        w.support[who] += fill_up(w, amount)[who]
    return Rule("Parental leave", "parents during a child's first year", "may",
                f"stay at home with {s.leave_pay:.0%} of their pay and keep the job", "always",
                "-", applies_to=lambda w: w.on_leave, condition=everyone, effect=pay)


def child_benefit(s):
    def pay(w, who):
        w.support[who] += (s.child_benefit * w.kids * w.price_indexed)[who]
    return Rule("Child benefit", "parents of children under 20", "may",
                f"receive {s.child_benefit:.0%} of a grown-up's need for each child", "always",
                "-", applies_to=lambda w: w.kids > 0, condition=everyone, effect=pay)


def kin_pay(s):
    def pay(w, who):
        full = np.minimum(w.wage * w.wage_level * (1 - w.tax), s.insurance_cap * w.price)
        w.support[who] += (s.kin_pay * full * kin_time_off(w, w.hours))[who]
    return Rule("Care leave", "people who care for a relative", "may",
                f"receive {s.kin_pay:.0%} of their pay for the time it takes", "always", "-",
                applies_to=lambda w: w.kin_load > 0, condition=everyone, effect=pay)


def care_bonus(s):
    def pay(w, who):
        w.support[who] += (s.care_bonus * w.price_indexed * (w.care_load + w.given))[who]
    return Rule("Care bonus", "people who care for others without pay", "may",
                f"receive {s.care_bonus:.0%} of need for each full-time week of it", "always", "-",
                applies_to=lambda w: w.care_load + w.given > 0, condition=everyone, effect=pay)


def last_resort(s):
    def pay(w, who):
        w.support[who] += s.last_resort * w.need_indexed[who]
    return Rule("Last-resort support", "people without work and nearly without savings", "may",
                f"receive {s.last_resort:.0%} of need", "always", "-",
                applies_to=lambda w: ~w.employed & ~w.in_jg & (together.purse(w) < 0.5 * w.price),
                condition=everyone, effect=pay, paperwork=0.4)


def income_floor(s):
    def pay(w, who):
        w.support[who] += np.maximum(0, s.income_floor * w.need_indexed[who] - w.earnings[who])
    return Rule("Income floor", "everyone", "may",
                f"have their income topped up to {s.income_floor:.0%} of need", "always", "-",
                applies_to=everyone, condition=everyone, effect=pay, paperwork=0.05)


def housing_allowance(s):
    def gap(w):
        return np.maximum(0, w.need_cost - w.earnings - w.support)

    def pay(w, who):
        w.support[who] += np.minimum(RENT * w.price, gap(w))[who]
    return Rule("Housing allowance", "everyone", "may", "have the rent covered",
                "their income is below need", "-", applies_to=everyone,
                condition=lambda w: w.earnings + w.support < w.need_cost, effect=pay,
                paperwork=0.25)


def housing_provided(s):
    def give(w, who):
        w.support[who] += RENT * w.price
    return Rule("Housing provided", "everyone", "may", "live in provided housing", "always",
                "-", applies_to=everyone, condition=everyone, effect=give)


def guarantee(s):
    def pay(w, who):
        amount = np.maximum(0, s.guarantee * w.need_alike - s.withdrawal * w.earnings)
        w.basic = amount
        if s.fund_pays:                      # people already have this part as owners
            w.fund_part = min(w.for_all, float(amount.min()))
            amount = amount - w.fund_part
        w.support[who] += amount[who]
    if s.withdrawal == 0:
        name, what, forms = "Basic income", "whatever they earn", 0.0
    else:
        name, what, forms = "Income guarantee", f"minus {s.withdrawal:.0%} of earnings", 0.15
    return Rule(name, "everyone", "may", f"receive {s.guarantee:.0%} of need, {what}",
                "always", "-", applies_to=everyone, condition=everyone, effect=pay,
                paperwork=forms)


# ---- help within the family -------------------------------------------------------------------
def kin_duty(s):
    def share(w, who):
        gap = np.maximum(0, w.need_cost - w.earnings - w.support)
        surplus = np.maximum(0, w.earnings + w.support - w.need_cost)
        can_give = np.where(gap > 0, 0, 0.6 * surplus + 0.2 * w.savings)
        pool = np.bincount(w.family, can_give, minlength=w.n_families)
        needed = np.bincount(w.family, gap, minlength=w.n_families)
        moved = np.minimum(pool, needed)
        part_met = np.divide(moved, needed, out=np.zeros_like(moved), where=needed > 0)
        part_given = np.divide(moved, pool, out=np.zeros_like(moved), where=pool > 0)
        given = can_give * part_given[w.family]
        from_income = np.minimum(given, 0.6 * surplus)
        w.savings -= given - from_income
        w.gifts_from_savings += float((given - from_income).sum())
        w.from_kin += gap * part_met[w.family]
        w.to_kin += from_income
        w.caring += 0.5 * given             # helping takes its toll
    return Rule("Family duty", "relatives", "must", "help those in need",
                "they have a surplus", "the need stays unmet", applies_to=everyone,
                condition=everyone, effect=share)


# ---- housing and health -------------------------------------------------------------------------
def rent(s):
    def paid(w, who):
        w.rent_debt[who] = np.maximum(0, w.rent_debt[who] - 1)

    def unpaid(w, who):
        w.rent_debt[who] += 1
        if np.isfinite(s.evict_after):
            out = who & (w.rent_debt >= s.evict_after) & (w.luck.evict < s.evict_risk)
            w.homeless |= out
            w.rent_debt[out] = 0
    return Rule("Rent", "everyone with a home", "must", "pay the rent",
                "they can afford it", f"they are evicted after {s.evict_after:g} months"
                if np.isfinite(s.evict_after) else "the debt grows, but nobody is evicted",
                applies_to=lambda w: ~w.homeless,
                condition=lambda w: together.of_both(w, w.money_gap) <= s.rent_trouble * w.price,
                effect=paid, else_effect=unpaid)


def health_care(s):
    def treat(w, who):
        w.has_care[who] = True
    return Rule("Health care", "everyone", "may", "get health care",
                "always" if s.care_for_all else "they have a job",
                "-" if s.care_for_all else "they heal more slowly", applies_to=everyone,
                condition=everyone if s.care_for_all else (lambda w: w.has_job), effect=treat)


def rules_for(s):
    """The rules of this society, in the order they are applied each month."""
    support = [leave_pay(s)] if s.care_needs and s.leave_pay > 0 else []
    if s.generations and s.child_benefit > 0:
        support.append(child_benefit(s))
    if s.care_needs and s.kin_pay > 0:
        support.append(kin_pay(s))
    if s.sick_leave and s.absence_pay > 0:
        support.append(absence_pay(s))
    if s.sick_floor > 0:
        support.append(sick_pay(s))
    if s.insurance:
        support.append(insurance(s))
    if s.benefit > 0:
        support.append(benefit(s))
    if s.last_resort > 0:
        support.append(last_resort(s))
    if s.income_floor > 0:
        support.append(income_floor(s))
    if s.housing_allowance:
        support.append(housing_allowance(s))
    if s.housing_provided:
        support.append(housing_provided(s))
    if s.care_bonus > 0:
        support.append(care_bonus(s))
    if s.guarantee > 0:
        support.insert(0 if s.guarantee_first else len(support), guarantee(s))
    return {"support": support, "family": [kin_duty(s)] if s.kin_duty else [],
            "housing": [rent(s)], "health": [health_care(s)]}
