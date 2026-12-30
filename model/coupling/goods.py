"""Real goods: what is produced, and who gets it. Money cannot buy what was never made."""
import numpy as np

from . import abroad, companies, leaves, nature, ownership, shocks, wants
from .settings import NEED


def start(w):
    w.essentials = 0.0                       # essentials produced this month
    w.normal_essentials = 0.0                # private essentials before a supply shock
    w.shortfall = np.zeros(w.n)              # share of needs not met, per person
    w.output = w.demand = 0.0
    w.essentials_met = w.essentials_met_before = 1.0      # this month and last month
    w.made_lately = 0.0                      # goods made here that take from nature, per month
    w.goods_error = 0.0                      # goods used minus goods made: never above zero


def share_out(w):
    """Output goes first to essentials, then to materials and upkeep, then to everything else."""
    s = w.s
    # what people want and can pay for
    need = NEED * w.need_scale - w.land_need + w.child_need - w.commons_given
    can_pay = np.clip(1 - w.money_gap / np.maximum(w.need_cost, 1e-12), 0, 1)
    want_essentials = need * can_pay
    want_extras = _extra_spending(w) / (w.auto_prices * w.price)
    order = _materials_order(w)
    want_materials = float(order.sum())
    want_upkeep = 0.2 * w.auto_gain          # machines need looking after

    # what is produced
    private = (float((w.wage * w.hours).sum()) * (1 + w.auto_level) * w.auto_hours
               * companies.make_more(w))
    output = (private + w.jg_essentials) / w.goods_cost
    want_machines = companies.plan(w, output)
    if s.nature:                             # is there a limit on what we use?
        may, part = nature.room(w, want_essentials, want_extras,
                                want_upkeep + want_materials + want_machines)
        want_machines, want_upkeep = want_machines * part, want_upkeep * part
        w.cut = want_extras * (1 - may) * w.auto_prices * w.price
        want_extras = want_extras * may
    want_investment = want_upkeep + want_materials + w.services_wanted + want_machines
    most_essentials = (1.0 * private + w.jg_essentials) / w.goods_cost
    if w.supply_months > 0:
        most_essentials = min(most_essentials, (1 - s.supply_cut) * w.normal_essentials
                              + w.jg_essentials)
    if want_materials > 0 and s.materials_first > 0:
        most_essentials = min(most_essentials,
                              output - min(want_materials, s.materials_first * output))

    wanted = float(want_essentials.sum())
    extras_wanted = float(want_extras.sum())
    could_make = output
    goods = min(wanted + extras_wanted, output)
    if s.nature_whole:                       # machines, materials and what is sold abroad as well
        all_wanted = wanted + extras_wanted + want_investment - w.services_wanted
        goods = min(all_wanted + w.exports - w.imports, output)
        w.made_lately += (goods - w.made_lately) / min(12, w.month)
    if s.nature:                             # is there enough nature for it?
        enough = nature.take(w, goods)
        most_essentials = min(most_essentials, enough)
        output -= goods - enough

    # employers do not hire for goods that nature cannot give
    w.nature_gap = (could_make - output) / max(could_make, 1e-9)
    made = output                            # goods from abroad come in, and others are sold there
    net = abroad.trade(w, made, wanted + want_investment + extras_wanted)
    output, most_essentials = output + net, most_essentials + net
    if s.nature and s.nature_whole:
        nature.made_abroad(w)
        if nature.abroad_too(w):
            leaves.at_the_border(w)

    # who gets it, in order of priority
    essentials = min(wanted, most_essentials)
    met = essentials / wanted if wanted > 0 else 1.0
    left = output - essentials
    investment = min(want_investment, left)
    left -= investment
    extras = min(extras_wanted, left)
    extras_met = extras / extras_wanted if extras_wanted > 0 else 1.0

    received = _ration(w, want_essentials, essentials, met)
    w.shortfall = np.where(need > 0, 1 - received / np.maximum(need, 1e-12), 0.0)
    w.extra_goods = want_extras * extras_met
    w.goods_each = received + w.extra_goods       # goods, in months of basic needs
    # money for goods that were not there goes back into savings
    w.savings += ((want_essentials - received) * w.auto_prices
                  + want_extras * (1 - extras_met) * w.auto_prices) * w.price
    if s.nature:
        w.savings += w.cut                   # ... and for goods that nobody may buy
    _deliver_materials(w, order, want_materials, investment, want_investment)
    if w.services_wanted > 0:                # staff, premises and materials, paid by the state
        w.services_cost = investment * w.services_wanted / want_investment * w.price
        w.materials_cost += w.services_cost
        w.care_cost = w.services_cost * w.care_wanted / w.services_wanted

    w.essentials_met_before = w.essentials_met
    w.essentials, w.essentials_met = essentials, met
    w.output, w.demand = made, wanted + want_investment + extras_wanted - net
    companies.after_sales(w, investment * want_machines / max(want_investment, 1e-9),
                          essentials + investment + extras - net)
    w.goods_error = max(w.goods_error, essentials + investment + extras - output,
                        float(received.sum()) - essentials)
    w.productive_work = (essentials + investment) / (float(w.wage.mean()) * (1 + w.auto_level))
    w.nature_use = (essentials + extras + investment) / w.n + 0.3 * float(w.commons_given.mean())


def _extra_spending(w):
    """Money spent beyond basic needs: from this month's surplus, profits and large savings."""
    s = w.s
    slump = w.slump_months > 0
    worry = shocks.worry(w)
    save_rate = np.minimum(0.9, w.saves + s.slump_saving * worry) if slump else w.saves
    from_profits = np.maximum(0, w.profits) * (1 - s.owner_saving)
    spending = (np.maximum(0, (w.income - w.profits) - w.need_cost) * (1 - save_rate)
                + from_profits)
    share = s.wealth_spend * (1 - 0.5 * worry)
    keeps = np.maximum(s.wealth_buffer * w.need_cost, ownership.saving_for(w))
    from_wealth = share * np.maximum(0, w.savings - keeps)
    w.savings -= from_wealth
    if w.enough is not None:
        return wants.spend(w, spending + from_wealth)
    return spending + from_wealth


def _ration(w, wanted, available, met):
    """A shortage is shared equally, or falls on those with the least money."""
    if met == 1 or w.s.rationing == "equal":
        return wanted * met
    queue = np.argsort(-(w.income - w.need_cost))
    before = np.cumsum(wanted[queue]) - wanted[queue]
    received = np.empty(w.n)
    received[queue] = np.clip(available - before, 0, wanted[queue])
    return received


def _materials_order(w):
    """Regions order materials for the commons work they expect (as much as last month)."""
    s = w.s
    if not s.commons or s.materials == 0:
        return np.zeros(w.n_regions)
    planned = np.bincount(w.region, w.shared_work, minlength=w.n_regions)
    return np.maximum(0, s.materials_stock * s.materials * planned - w.materials)


def _deliver_materials(w, order, wanted, investment, want_investment):
    w.materials_cost = 0.0
    if wanted > 0:
        delivered = investment * wanted / want_investment
        w.materials += order * (delivered / wanted)
        w.materials_bought += delivered
        w.materials_cost = delivered * w.price        # paid by the state
