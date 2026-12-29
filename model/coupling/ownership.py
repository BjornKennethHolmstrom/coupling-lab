"""Who owns the homes, who pays rent to whom, and who is in debt. (v0.13)

A home has two costs. Keeping it up takes work and materials: that is part of everyone's needs.
The rest is what a place on earth is worth, and that is no work at all: tenants pay it to whoever
owns the home, owners pay interest on what they have borrowed, and whoever owns outright keeps it.
People who run out of money can borrow, too. If they cannot pay back, what they earn above a
minimum is taken from them, until the debt is paid or written off."""
import numpy as np

from . import abroad, companies
from .settings import NEED, RENT

UPKEEP = 0.5                            # the part of the usual rent that is work and materials
LATE = 4                                # months of too small payments before debts are enforced


def start(w):
    s, n = w.s, w.n
    r = w.random_owning = np.random.default_rng(290_000 + w.seed)
    w.owns_home = np.zeros(n, bool)
    w.plot, w.plot_let = np.ones(n), 1.0     # what each one's place gives in rent, 1 = the average
    w.worth = w.plot                         # ... and its price: the same, if all of it is taxed
    w.would_buy = r.random(n) < s.would_own  # the others prefer to rent, or never get the chance
    w.lets = np.zeros(n)                     # homes that each person owns and lets to others
    w.mortgage, w.owed = np.zeros(n), np.zeros(n)     # borrowed for the home, and for living
    w.late, w.enforced = np.zeros(n, int), np.zeros(n, bool)
    w.enforced_months = np.zeros(n, int)
    w.plan_left = np.zeros(n, int)           # months left of a plan that ends in debt relief
    w.home_cost = np.zeros(n)
    w.land_need = 0.0                        # part of the usual need that is not work
    w.rent_level, w.land_value = 1.0, 0.0
    w.tenants_usual = None                   # what tenants had when we began to look
    w.rent_pot = 0.0                         # rents on their way to the landlords
    w.bank = 0.0                             # what lenders have earned and not yet handed out
    w.home_paid = w.new_loans = w.public_rent = w.debts_paid = 0.0
    w.rent_income, w.land_share_out = np.zeros(n), 0.0
    w.real_income = np.nan
    w.rate_gap = w.rate_gap_long = 0.0       # how far interest is from the usual, now and lately
    w.saves = w.save_rate                    # share of any surplus that is saved this month
    w.total_before, w.money_error = None, 0.0
    w.must_sell = np.zeros(n, bool)          # estates that have to be sold to pay the tax on them
    w.estates_now = w.estates = 0.0          # what people leave above the limit, now and lately
    w.estate_due = w.estate_paid = 0.0       # the tax on them, before and after it is counted
    w.random_moves = np.random.default_rng(300_000 + w.seed)
    w.from_before, w.lets_before = np.zeros(n, bool), np.zeros(n)   # owned since before the tax
    w.land_bill = np.zeros(n)                # what each owner pays in land tax for the home
    w.land_capped = np.zeros(n, bool)        # is it less than it would be, since they have little?
    w.moves_made = w.moves_missed = 0        # owners who moved to another home, or stayed instead
    if not s.ownership:
        return
    w.land_need = (1 - UPKEEP) * RENT
    places(w)
    # at the start the better paid and the older own; it takes some decades to forget this
    place = np.argsort(np.argsort(w.wage * (0.5 + w.life / 552) * r.lognormal(0, 0.5, n))) / n
    w.owns_home = (place > 0.2) & w.would_buy
    w.land_value = value(w)
    w.mortgage = np.where(w.owns_home, 0.7 * w.land_value * np.clip(1 - w.life / 480, 0, 1), 0.0)
    w.mortgage = w.mortgage * w.plot
    w.savings = w.savings + w.mortgage.sum() / n      # what was borrowed is somebody's money
    give_out(w, private_homes(w))


def private_homes(w):
    return (~w.owns_home).sum() * (1 - public_part(w))


def public_part(w):
    """Homes let at cost belong to nobody who gains from them, like the public ones."""
    return 1.0 if w.s.rents == "cost" else w.s.public_homes


def give_out(w, homes):
    """The homes to let belong to the best-paid tenth, some more than others."""
    lot = w.owner * w.random_owning.lognormal(0, 1, w.n)
    w.lets = homes * lot / lot.sum()


def places(w):
    """Those who earn more live in dearer places. A home changes with those who live in it."""
    if w.s.home_follows > 0:
        pay = np.where(w.alone, w.wage, (w.wage + w.wage[w.mate]) / 2)
        likes = pay ** w.s.home_follows
        w.plot = likes / likes.mean()
        rents = ~w.owns_home
        w.plot_let = float(w.plot[rents].mean()) if rents.any() else 1.0


def value(w):
    """What an average place is worth: its yearly rent, after land tax, compared with what else one
    can get for one's money. When interest has been high for some time, homes become cheaper."""
    wanted = max(0.01, w.s.home_yield + 0.5 * w.rate_gap_long)
    return 12 * w.s.place_rent * w.rent_level * w.price * (1 - land_tax(w, wanted)) / wanted


def land_tax(w, wanted):
    """The tax on land that buyers count on: today's, and what they know that it will rise to."""
    tax = w.s.land_tax
    if w.s.land_tax_goal > tax:
        tax += (w.s.land_tax_goal - tax) * companies.soon(wanted, w.s.taxes_grow)
    return tax * w.s.land_noticed


def taxable(w):
    """What a home's place gives, above the part that is free of tax."""
    return np.maximum(0, w.plot - w.s.land_free) if w.s.land_free > 0 else w.plot


def worth(w):
    """If the first part of each place is free of tax, homes in cheap places keep their price."""
    if w.s.land_free <= 0:
        return w.plot
    tax = land_tax(w, max(0.01, w.s.home_yield + 0.5 * w.rate_gap_long))
    return (w.plot - tax * taxable(w)) / (1 - tax)


def spared(w):
    """Whose homes are not taxed yet? With `land_spares` a tax on land starts for each home when it
    gets a new owner (v0.24). Then the same for homes to let, as a part of them."""
    if not w.s.land_spares:
        return np.zeros(w.n, bool), 0.0
    homes = w.lets.sum()
    part = w.lets_before.sum() / homes if w.s.land_spares_lets and homes > 0 else 0.0
    return w.from_before & w.owns_home, min(1.0, part)


def taxed_land(w):
    """How many average places are taxed? Public homes already belong to everyone."""
    free, part = spared(w)
    homes = float(taxable(w)[w.owns_home & ~free].sum())
    if w.s.land_cap > 0 and w.s.land_tax > 0:            # what they paid last month
        homes = float(w.land_bill.sum()) / (w.s.land_tax * w.s.place_rent * w.rent_level * w.price)
    return homes + (1 - part) * private_homes(w) * w.plot_let


def bills(w, place):
    """The tax on the land under each home that people own. It can be capped for those who earn
    little, as a part of what the household has to live on."""
    s = w.s
    free, _ = spared(w)
    bill = s.land_tax * (place * taxable(w)) * ~free
    if s.land_cap > 0 and s.land_tax > 0:
        has = w.earnings + w.support + w.other_income
        has = np.where(w.alone, has, (has + has[w.mate]) / 2)
        most = s.land_cap * np.maximum(0, has)
        w.land_capped = most < bill
        bill = np.minimum(bill, most)
    return bill


def rate(w, usual):
    """Monthly interest: a usual rate above expected inflation, and what the central bank adds."""
    return max(0.0, (usual + w.rate_gap) / 12 + max(0.0, w.expected_inflation))


def set_interest(w):
    """A central bank raises interest when prices rise too fast, and lowers it when they do not.
    Dear loans make people save more and spend less. The rate cannot go below zero."""
    s = w.s
    if s.trade > 0 and s.krona == "fixed":
        w.rate_gap = abroad.interest(w)
        w.rate_gap_long += (w.rate_gap - w.rate_gap_long) / 24
        w.saves = np.clip(w.save_rate + s.rate_power * w.rate_gap * (1 - w.save_rate), 0, 0.95)
    elif s.central_bank and w.month >= s.rule_from:
        demand, inflation = w.known_economy   # as late as the government sees them
        w.rate_gap += (0.03 * 12 * (inflation - s.inflation_target)
                       + 0.02 * float(np.clip(demand, -0.1, 0.1)))
        lowest = max(-0.02, -s.mortgage_rate - 12 * max(0.0, w.expected_inflation))
        w.rate_gap = float(np.clip(w.rate_gap, lowest, 0.15))
        w.rate_gap_long += (w.rate_gap - w.rate_gap_long) / 24
        w.saves = np.clip(w.save_rate + s.rate_power * w.rate_gap * (1 - w.save_rate), 0, 0.95)


def saving_for(w):
    """Tenants who could own save for a first payment instead of spending."""
    if not w.s.ownership:
        return 0.0
    goal = w.s.down_payment * w.land_value * w.worth + 2 * w.price
    return np.where(w.owns_home | w.enforced | ~w.would_buy, 0.0, goal)


def costs(w):
    """What people have to pay for their homes this month, beyond upkeep."""
    s = w.s
    if not s.ownership:
        return
    w.total_before = total(w)
    w.estate_paid, w.estate_due = w.estate_due, 0.0
    if s.rents == "market" and np.isfinite(w.real_income):
        goal = np.clip(w.real_income / s.usual_income, 0.3, 4) ** s.rent_follows
        w.rent_level += (goal - w.rent_level) / 24        # it takes a couple of years
    if s.rents_take > 0:
        landlords_take(w)
    places(w)
    w.land_value, w.worth = value(w), worth(w)
    land = s.place_rent * w.rent_level * w.price * w.plot
    rent = 0.0 if s.rents == "cost" else land
    set_interest(w)
    w.interest_due = w.mortgage * rate(w, s.mortgage_rate)
    pays_off = np.where(w.mortgage > 0, np.minimum(w.mortgage, 0.0015 * w.mortgage + 0.02
                                                   * w.price), 0.0)
    w.land_bill = bills(w, s.place_rent * w.rent_level * w.price)
    w.home_cost = np.where(w.owns_home, w.interest_due + w.land_bill, rent)
    w.pays_off = pays_off * w.owns_home


def landlords_take(w):
    """A rival idea (v0.19): a part of all that tenants get more than before ends up as rent."""
    rents = ~w.owns_home
    if not rents.any() or w.month == 1:      # nobody has been paid yet
        return
    now = float((w.earnings + w.support + w.other_income)[rents].mean()) / w.price
    w.tenants_usual = now if w.tenants_usual is None else w.tenants_usual
    goal = 1 + w.s.rents_take * (now - w.tenants_usual) / w.s.place_rent
    w.rent_level += (np.clip(goal, 0.5, 3) - w.rent_level) / 24


def need_alike(w):
    """A basic income is the same whether one rents or owns, and does not follow the rents up."""
    s = w.s
    if not s.ownership and not s.live_together:
        return w.need_indexed
    alike = w.auto_prices * (NEED - w.land_need + w.child_need - w.commons_given)
    if s.ownership:
        alike = alike + s.place_rent
    if s.live_together and s.guarantee_by_need:
        alike = alike * w.need_scale
    return alike * w.price_indexed


def hand_out(w):
    """Last month's rents reach the owners, interest the savers, and the land tax everyone."""
    s = w.s
    if not s.ownership:
        return
    homes = w.lets.sum()
    w.rent_income = w.rent_pot * w.lets / homes if homes > 0 else np.zeros(w.n)
    w.rent_pot -= w.rent_income.sum()
    profit = max(0.0, 0.1 * w.bank)                       # lenders keep something for bad times
    w.bank -= profit
    w.rent_income = w.rent_income + profit * w.savings / max(w.savings.sum(), 1e-9)
    w.land_share_out = 0.0
    if s.land_tax > 0:
        w.land_share_out = s.land_tax * s.place_rent * w.rent_level * w.price * s.land_to_all
        if s.land_spares or s.land_cap > 0 or s.land_free > 0:   # not everyone pays all of it
            usual = s.land_tax * s.place_rent * w.rent_level * w.price
            lost = (w.owns_home * (usual * w.plot - w.land_bill)).sum() / usual
            lost += spared(w)[1] * private_homes(w) * w.plot_let
            w.land_share_out *= 1 - float(lost) / w.n


def pay_debts(w):
    """Debts are paid from what is left when the needs are covered. The law protects a minimum."""
    s = w.s
    if not s.ownership:
        return
    grows = w.owed * rate(w, s.loan_rate) * (w.plan_left == 0) * (w.owed < 60 * w.price)
    w.owed += grows
    w.bank += grows.sum()
    left = np.maximum(0, w.income - w.need_cost)
    due = np.minimum(w.owed, 0.04 * w.owed + 0.02 * w.price * (w.owed > 0))
    pays = np.where(w.enforced, np.minimum(w.owed, s.garnish * left), np.minimum(due, left))
    w.owed -= pays
    off = np.minimum(np.minimum(w.pays_off, w.mortgage), np.maximum(0, left - pays)) * ~w.enforced
    w.mortgage -= off
    w.income = w.income - pays - off
    w.debts_paid = pays.sum() + off.sum()
    w.late = np.where((w.owed > 0) & (pays < 0.5 * due), w.late + 1, 0)
    w.enforced |= (w.late >= LATE) & (w.owed > 0.5 * w.price)
    done = w.owed <= 1e-9 * w.price
    w.owed[done] = 0
    w.enforced &= ~done
    w.enforced_months = np.where(w.enforced, w.enforced_months + 1, 0)
    # debt relief: some years on a minimum, then the rest is written off
    begins = (w.enforced & (w.plan_left == 0) & (w.enforced_months >= 12)
              & (w.random_owning.random(w.n) < s.relief_chance))
    ends = w.plan_left == 1
    w.plan_left = np.where(begins, s.relief_months, np.maximum(0, w.plan_left - 1))
    w.bank -= w.owed[ends].sum()             # the lenders carry the loss
    w.owed[ends], w.enforced[ends] = 0, False


def borrow(w):
    """Those who cannot cover their needs borrow, as long as anyone will lend to them."""
    s = w.s
    if not s.ownership:
        return
    room = np.maximum(0, s.credit_limit * w.price - w.owed) * ~w.enforced
    loan = np.minimum(w.money_gap, room)
    w.owed += loan
    w.money_gap = w.money_gap - loan
    w.new_loans = loan.sum()
    # what was paid for homes goes to owners and lenders, not to those who make goods
    paid = w.home_cost * np.clip(1 - w.money_gap / np.maximum(w.need_cost, 1e-12), 0, 1)
    to_lenders = np.minimum(paid, w.interest_due) * w.owns_home
    rents = float(paid[~w.owns_home].sum())
    public = public_part(w) * rents
    land_tax = s.land_tax * (1 - spared(w)[1])
    tax = float((paid - to_lenders)[w.owns_home].sum()) + land_tax * (rents - public)
    w.public_rent = public + tax
    w.rent_pot += rents - public - land_tax * (rents - public)
    w.bank += to_lenders.sum()
    w.home_paid = paid.sum()


def total(w):
    """All money and what lenders have earned, minus all debt. This must never change."""
    return (w.savings.sum() + w.firm_cash + w.rent_pot + w.bank
            - w.mortgage.sum() - w.owed.sum() - w.debt + w.outside)


def month(w):
    """Homes change hands. Then: does all the money come from somewhere?"""
    s = w.s
    if not s.ownership:
        return
    w.estates += (w.estates_now / w.price - w.estates) / 120
    w.estates_now = 0.0
    forced_sales(w)
    buy(w)
    landlords_follow(w)
    owners_move(w)
    if not w.owns_home.all():                # what those who rent can pay
        income = float((w.earnings + w.support + w.land_share_out)[~w.owns_home].mean()) / w.price
        w.real_income = income if not np.isfinite(w.real_income) \
            else 0.95 * w.real_income + 0.05 * income
    w.money_error = max(w.money_error,
                        abs(total(w) - w.total_before) / max(1.0, w.n * w.price))


def sell(w, who):
    """Owners sell to those who have the most money. Those who still live there become tenants."""
    if not who.any():
        return
    price = w.land_value * w.worth
    rich = np.where(who, 0.0, np.maximum(0, w.savings - 6 * w.price))
    cost = w.land_value * w.worth[who].sum()
    part = min(1.0, rich.sum() / cost) if cost > 0 else 0.0      # few buyers: a low price
    if part > 0:
        w.savings -= rich * (cost * part / rich.sum())
        w.lets += (1 - public_part(w)) * who.sum() * rich / rich.sum()
    gets = price * part * who
    off = np.minimum(w.mortgage, gets)
    w.savings += gets - off
    w.mortgage -= off
    w.owed += w.mortgage * who               # what the sale did not cover is still owed
    w.mortgage[who], w.owns_home[who] = 0, False


def forced_sales(w):
    """Owners who cannot pay lose the home, but get what is left after the loan."""
    lost = w.owns_home & (w.homeless | (w.rent_debt >= 3))
    sell(w, lost)
    w.rent_debt[lost], w.homeless[lost] = 0, False


def buy(w):
    """Tenants who have saved enough, and can pay the interest, may buy the home they live in."""
    s = w.s
    if w.land_value <= 0:
        return
    price = w.land_value * w.worth
    down = s.down_payment * price
    interest = (price - down) * rate(w, s.mortgage_rate)
    able = (w.would_buy & ~w.owns_home & ~w.homeless & ~w.enforced & (w.owed == 0) & w.employed
            & (w.savings > down + w.price) & (w.income > w.need_cost + 1.2 * interest))
    who = able & (w.random_owning.random(w.n) < s.buy_rate)
    if not who.any():
        return
    paid = w.land_value * w.worth[who].sum()
    w.savings[who] -= down[who]
    w.mortgage[who] = (price - down)[who]
    w.owns_home[who] = True
    homes = w.lets.sum()                     # the landlords get the money, and own fewer homes
    public = public_part(w) if homes > 0 else 1.0
    if homes > 0:
        w.savings += (1 - public) * paid * w.lets / homes
    w.firm_cash += public * paid             # ... public ones build new homes for it


def landlords_follow(w):
    """Homes to let = homes that nobody lives in as an owner."""
    homes, want = w.lets.sum(), private_homes(w)
    if homes > 0:
        w.lets *= want / homes
        w.lets_before *= want / homes
    elif want > 0:
        give_out(w, want)


def owners_move(w):
    """Some owners sell and buy another home. What they get and pay is about the same, so no money
    is needed. But where a tax starts with the next owner they lose what spared them, and some stay
    where they are instead. Then: who has owned their home since before the tax?"""
    s = w.s
    if s.land_tax <= 0 and s.land_tax_goal <= 0:
        w.from_before, w.lets_before = w.owns_home.copy(), w.lets.copy()
    w.from_before = w.from_before & w.owns_home
    if s.owners_move <= 0:
        return
    lot = w.random_moves.random(w.n)
    here = np.arange(w.n)
    lot = np.where(w.alone, lot, lot[np.minimum(here, w.mate)])      # couples move together
    wants = w.owns_home & (lot < s.owners_move / 12)
    stays = wants & (lot < s.owners_move / 12 * s.land_locks * s.land_tax) & spared(w)[0]
    w.moves_missed += int(stays.sum())
    w.moves_made += int((wants & ~stays).sum())
    if s.land_tax > 0:
        w.from_before = w.from_before & ~(wants & ~stays)


def leave(w, leaves):
    """At 66 the estate is settled: homes go to children who rent, or are sold; debts are paid."""
    if not w.s.ownership:
        return
    abroad.bring_home(w, leaves)
    due = estate_tax(w, leaves)
    heirs_too = w.s.land_spares == "heirs"     # are those who inherit a home spared, too?
    if w.s.inheritance == "children":
        keeps = leaves & ~w.must_sell
        for i in np.nonzero(keeps & w.owns_home)[0]:       # a child who rents takes over the home
            heirs = np.nonzero((w.parents_place == i // 2) & ~leaves & ~w.owns_home)[0]
            if len(heirs):
                w.owns_home[heirs[0]], w.mortgage[heirs[0]] = True, w.mortgage[i]
                w.from_before[heirs[0]] = w.from_before[i] and heirs_too
                w.owns_home[i], w.mortgage[i] = False, 0.0
        for i in np.nonzero(keeps & (w.lets > 0))[0]:
            heirs = np.nonzero((w.parents_place == i // 2) & ~leaves)[0]
            if len(heirs):
                w.lets[heirs] += w.lets[i] / len(heirs)
                w.lets_before[heirs] += heirs_too * w.lets_before[i] / len(heirs)
                w.lets[i] = 0.0
    sell(w, leaves & w.owns_home)
    held = w.lets * leaves                   # homes to let that no child takes over
    if held.sum() > 0:
        rich = np.where(leaves, 0.0, np.maximum(0, w.savings - 6 * w.price))
        if rich.sum() > 0:
            worth = w.land_value * w.plot_let
            pays = min(1.0, rich.sum() / (worth * held.sum())) * worth
            w.savings += held * pays - rich * (held.sum() * pays / rich.sum())
            w.lets = w.lets * ~leaves + held.sum() * rich / rich.sum()
    w.from_before[leaves], w.lets_before[leaves] = False, 0.0
    companies.leave(w, leaves)
    debt = w.owed * leaves                   # debts are paid as far as the money goes
    pay = np.minimum(debt, w.savings)
    w.savings -= pay
    w.bank -= (debt - pay).sum()
    w.owed[leaves] = 0
    for old in (w.late, w.enforced_months, w.plan_left):
        old[leaves] = 0
    w.enforced[leaves] = False
    paid = np.minimum(due, w.savings)        # the rest goes to the children, see childhood.py
    if paid.any():
        w.savings -= paid
        w.debt -= paid.sum()
        w.beside -= paid.sum()
        w.estate_due += float(paid.sum())


def estate_tax(w, leaves):
    """What is due for those who leave. If the money is not enough, a child who takes over the
    home can borrow on it. Otherwise everything is sold to pay the tax."""
    s = w.s
    above = np.maximum(0, net_wealth(w) - s.estate_free) * w.price * leaves
    w.estates_now += above.sum()
    due = s.estate_tax * above
    short = np.maximum(0, due - w.savings)
    for i in np.nonzero((short > 0) & w.owns_home)[0]:
        takes_over = (w.parents_place == i // 2) & ~leaves & ~w.owns_home
        room = (1 - s.down_payment) * w.land_value * w.worth[i] - w.mortgage[i]
        if s.inheritance == "children" and takes_over.any() and short[i] <= room:
            w.mortgage[i] += short[i]
            w.savings[i] += short[i]
            short[i] = 0.0
    w.must_sell = short > 0
    return due


def net_wealth(w):
    return (w.savings + (w.owns_home * w.worth + w.lets * w.plot_let) * w.land_value
            + w.shares * companies.value(w)
            - w.mortgage - w.owed) / w.price + w.away * w.weak


def kept(w, net):
    """What people can keep of their pay when debts are taken from it."""
    if not w.s.ownership:
        return net
    above = np.maximum(0, net - w.need_cost)
    return net - w.s.garnish * above * w.enforced
