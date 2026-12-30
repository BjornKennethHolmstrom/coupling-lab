"""Money: wages, taxes, support, household budgets, prices and public debt."""
import numpy as np

from . import changeover, childhood, companies, government, hearts, leaves, ownership
from . import people as p
from .settings import NEED


def start(w):
    w.price = 1.0 * w.price_at_start         # price level
    w.wage_level = w.price                   # wages follow prices with a lag
    w.need_alike = 0.0                       # what a basic income is based on, set every month
    w.price_indexed = w.price                # the price level benefits were last adjusted to
    w.inflation = w.expected_inflation = 0.0       # per month
    w.tax = w.s.tax
    w.debt = 0.0                             # public debt
    w.deficit = 0.0
    w.deficit_trend = w.deficit_long = 0.0
    w.support_level = 1.0                    # support left after cuts to keep to a budget
    w.known_economy = (0.0, 0.0)             # demand and inflation, as those who decide see them
    w.past = []                              # what a late government will see
    w.excess_demand = 0.0                    # demand / output - 1
    w.output_value = 0.0
    w.firm_cash = 0.0
    w.books_error = 0.0                      # should stay (almost) zero, see balance_books
    w.fund_part, w.on_benefit = 0.0, np.zeros(w.n, bool)
    w.other_income = np.zeros(w.n)           # profits, dividends and interest


def update_need(w):
    """What a month's needs cost now, after what the commons provide for free."""
    ownership.costs(w)
    w.need_cost = (w.auto_prices * w.price * (NEED * w.need_scale - w.land_need + w.child_need
                                              - w.commons_given) + w.home_cost)
    if w.month % w.s.index_every == 0:
        w.price_indexed = w.price
    w.need_indexed = w.need_cost * (w.price_indexed / w.price)     # what benefits are based on
    w.need_alike = ownership.need_alike(w)   # what a basic income is based on


def pay_people(w):
    """Wages, job guarantee, profits, interest, taxes and support."""
    s, n = w.s, w.n
    # public jobs: for everyone who seeks work and has none (a job guarantee), or as many as
    # the government has opened
    seeking = ~w.employed & (w.path == p.SEEKING) & (s.jg_for_unwell | ~w.unwell)
    opened = government.month(w, seeking & ~w.stays_away)     # it only counts those who come
    w.in_jg = seeking & ~w.stays_away if s.job_guarantee else opened
    w.has_job = w.employed | (w.in_jg & s.jg_is_a_job)
    jg_pay = np.where(w.in_jg, s.jg_wage * w.price_indexed * s.jg_hours, 0.0)
    w.jg_cost = float(jg_pay.sum())
    w.services_wanted += s.jg_running * float(jg_pay.sum()) / w.price
    w.services_cost = 0.0
    w.jg_essentials = s.jg_output * s.jg_hours * (1.0 - s.jg_commons - s.jg_care) \
        * float(w.in_jg.sum())
    w.jg_shared_time = np.where(w.in_jg, s.jg_hours * s.jg_commons, 0.0)

    pay = w.wage * w.auto_wages * w.wage_level * w.hours
    w.private_wages = float(pay.sum())
    pay = pay + jg_pay
    w.tax_income = w.tax * pay.sum()
    w.earnings = pay * (1 - w.tax)
    if s.top_tax > 0:                        # higher pay is taxed more
        extra = top_tax(w, pay)
        w.tax_income += extra.sum()
        w.earnings = w.earnings - extra

    # owners (the best-paid tenth) receive the gains of automation, if they own them,
    # and half of any cash that firms hold
    w.auto_gain = w.auto_level * float((w.wage * w.hours).sum()) * w.wage_level
    if s.gains > 0:                          # all of it is in the pay already
        w.auto_gain = 0.0
    w.profits = np.zeros(n)
    dividend = np.zeros(n)
    if s.automation_to == "owners" and w.auto_gain > 0:
        w.profits = w.owner * (w.auto_gain / w.owner.sum())
    elif s.automation_to == "dividend" and w.auto_gain > 0:
        dividend[:] = w.auto_gain / n
    payout = s.firm_payout * max(0.0, w.firm_cash)
    w.firm_cash -= payout
    if s.companies:
        profits, shared = companies.share_profits(w, payout)
        w.profits, dividend = w.profits + profits, dividend + shared
        w.shared_profit = float(shared.sum())
        w.tax_income += w.profit_tax
    elif payout > 0:
        w.profits = w.profits + w.owner * (payout / w.owner.sum())
    w.other_income = w.profits + dividend

    # interest on public debt goes to savers, in proportion to what they have saved
    w.interest_cost, interest = 0.0, np.zeros(n)
    savings = float(w.savings.sum())
    if s.interest is not None and savings > 0:
        rate = max(0.0, (s.interest + w.rate_gap) / 12 + w.expected_inflation)
        w.interest_cost = rate * max(0.0, w.debt)
        interest = w.savings * (w.interest_cost / savings)
        w.other_income = w.other_income + interest
    ownership.hand_out(w)                    # rents, what lenders earn, and the land tax
    w.other_income = w.other_income + w.rent_income + w.land_share_out

    # who has just lost a job, and what did they earn? (for unemployment insurance)
    out_now = w.worked_last_month & ~w.employed & (w.months_worked >= s.insurance_work)
    w.insurance_used[out_now] = 0
    w.insurance_length[out_now] = (s.insurance[-1][0] if s.insurance else 0) \
        * w.months_worked[out_now] / 12
    w.last_pay = np.where(w.employed & ~w.on_leave & (w.absent == 0), w.earnings, w.last_pay)
    w.months_worked = np.where(w.employed, np.minimum(12, w.months_worked + 1),
                               np.maximum(0, w.months_worked - 1))
    w.worked_last_month = w.employed.copy()

    # support, by the rules of this society
    w.support = np.zeros(n)
    w.on_sick_pay, w.on_benefit = np.zeros(n, bool), np.zeros(n, bool)
    w.basic, w.fund_part = np.zeros(n), 0.0  # basic income, and what all get as owners towards it
    changeover.apply(w, "support")
    if w.trial_pay.any():                    # a trial of money without conditions, for some
        trial = w.trial_pay * w.need_indexed
        w.support = trial + (w.support if w.trial_on_top else np.maximum(0, w.support - trial))
    hearts.pay(w)                            # helpers paid by the care currency
    leaves.pay(w)                            # rewards for sparing nature, and shares of charges
    # who has support that depends on being unwell, and nothing safe to fall back on?
    w.locked = locked(w)
    w.support[w.barred_months > 0] = 0
    w.barred_months = np.maximum(0, w.barred_months - 1)
    if w.support_level < 1:
        w.support = w.support * w.support_level
    w.support_cost = w.support.sum()

    w.from_kin, w.to_kin, w.caring = np.zeros(n), np.zeros(n), np.zeros(n)
    w.gifts_from_savings = 0.0
    for rule in w.rules["family"]:
        rule.apply(w)
    if s.generations or (s.live_together and s.share_money):
        childhood.couples_share(w)
    changeover.volunteers(w)                 # help from people who are not relatives
    w.income = (w.earnings + w.hearts_pay + w.support + w.from_kin - w.to_kin + w.profits
                + dividend + interest + w.nature_income + w.rent_income + w.land_share_out)
    w.income_seen = (w.earnings + w.support) / w.wage_level      # for studies of incomes
    ownership.pay_debts(w)


def high_pay(w, pay):
    """The part of each person's pay that is above the limit for high pay."""
    return np.maximum(0, pay - w.s.top_from * float(w.wage.mean()) * w.wage_level)


def top_tax(w, pay):
    return min(w.s.top_tax, max(0.0, 0.9 - w.tax)) * high_pay(w, pay)


@changeover.by_rules
def locked(w):
    """Would they lose their support by getting well?"""
    s = w.s
    by_illness = w.on_sick_pay | (s.must_search and s.exempt_unwell and s.benefit > 0)
    return (~w.employed & ~w.in_jg & w.unwell & (w.support > 0) & by_illness
            & ~p.safe_without_job(w) & (s.grace_months == 0))


def balance_budgets(w):
    """Households cover their needs from income, then savings; part of any surplus is saved."""
    w.savings_before = float(w.savings.sum())
    gap = w.need_cost - w.income
    from_savings = np.minimum(np.clip(gap, 0, None), w.savings)
    w.savings += w.saves * np.clip(-gap, 0, None) - from_savings
    w.money_gap = np.clip(gap - from_savings, 0, None)       # needs they cannot pay for
    ownership.borrow(w)


def balance_books(w):
    """Every krona must come from somewhere: households + firms gain what the state spends."""
    saved = float(w.savings.sum()) - w.savings_before
    spent = float(w.income.sum()) - saved + w.new_loans
    firms = (spent + w.materials_cost - w.private_wages - float(w.profits.sum())
             - w.charge_paid - w.home_paid - w.shared_profit - w.profit_tax)
    w.firm_cash += spent + w.materials_cost - w.private_wages - w.charge_paid - w.home_paid
    w.deficit = (w.support_cost + w.jg_cost + w.hearts_money_cost - w.tax_income
                 + w.materials_cost + w.interest_cost + w.nature_cost - w.charge_paid
                 + w.land_share_out * w.n - w.public_rent)
    # what passes between people by way of rents and loans is neither made nor lost
    between = (w.new_loans - w.home_paid - w.debts_paid + float(w.rent_income.sum())
               + w.public_rent)
    size = max(1.0, abs(w.deficit), w.n * w.price)
    households = saved - w.gifts_from_savings        # gifts to relatives are no new money
    w.books_error = max(w.books_error, abs(households + firms - w.deficit - between) / size)
    w.debt += w.deficit
    if w.beside != 0:                        # shares bought for all, or taxes on estates: in the
        w.deficit += w.beside                # debt already, but the budget has to count them, too
        w.beside = 0.0


def update_prices(w):
    """Prices rise when demand exceeds output, when essentials ran short last month, and by
    habit: people expect prices to go on as they have."""
    s = w.s
    w.excess_demand = w.demand / max(w.output, 1e-9) - 1
    habit = (1 - s.expect_anchor) * w.expected_inflation + s.expect_anchor * s.inflation_target
    push = s.price_demand * float(np.clip(w.excess_demand, -0.3, 0.3))
    if s.sticky and push < 0:                # prices rise more easily than they fall
        push *= s.price_down
    inflation = (habit + push
                 + s.price_shortage * (1 - w.essentials_met_before))
    w.inflation = float(np.clip(inflation, -s.price_floor, s.price_ceiling))
    w.expected_inflation = ((1 - s.expect_speed) * w.expected_inflation
                            + s.expect_speed * w.inflation)
    w.price *= 1 + w.inflation
    raises = 1 + (1 - s.wage_lag) * w.inflation + s.wage_lag * w.expected_inflation
    w.wage_level *= max(1.0, raises) if s.sticky else raises             # pay is hardly ever cut
    if s.pay_follows > 0:                    # some years after people got more or fewer machines
        w.wage_level *= np.exp(companies.pay_gap(w) / 36)


def update_tax(w):
    """The tax stays fixed, follows the public budget, or follows the economy."""
    s = w.s
    w.output_value = max(w.output, 1e-9) * w.price
    w.deficit_trend = 0.9 * w.deficit_trend + 0.1 * w.deficit / max(w.output_value, 1e-9)
    w.known_economy = (w.excess_demand, w.expected_inflation)
    if s.tax_delay > 0:                      # a government sees the economy as it was
        w.past.append(w.known_economy)
        w.known_economy = w.past[max(0, len(w.past) - 1 - s.tax_delay)]
    rule = s.tax_rule if w.month >= s.rule_from else "functional"
    if rule == "balanced":
        w.tax += s.rule_deficit * w.deficit_trend
    elif rule == "cycle":                    # balance over some years, and debt near an anchor
        w.deficit_long += (w.deficit / max(w.output_value, 1e-9) - w.deficit_long) / 60
        years = w.debt / max(12 * w.output_value, 1e-9)
        more = (0.02 * w.deficit_long + 0.01 * w.deficit_trend
                + 0.002 * float(np.clip(years - s.debt_anchor, 0, 1)))
        if s.budget_cuts > 0:                # part of the sum is taken from support instead
            before = w.support_level
            share = w.support_cost / max(w.output_value * before, 1e-9)
            w.support_level = float(np.clip(before - s.budget_cuts * more / max(share, 0.05),
                                            s.support_floor, 1.0))
            more -= (before - w.support_level) * share
        w.tax += more
    elif rule == "functional":               # cool the economy when it overheats, and vice versa
        w.tax += s.tax_steps * (s.rule_demand * float(np.clip(w.known_economy[0], -0.3, 0.3))
                                + s.rule_inflation * (w.known_economy[1] - s.inflation_target))
    w.tax = float(np.clip(w.tax, 0.0, max(s.tax_max, s.tax)))
