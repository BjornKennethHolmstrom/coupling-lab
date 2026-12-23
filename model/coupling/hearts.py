"""Hearts: a local currency for care, after the design in Global Governance Frameworks (v0.9.1).

One Heart buys one hour of care from someone outside the family. Hearts are handed out, used by
those who have someone to care for, and earned by those who help. Helpers can get part or all of
their pay in ordinary money, which the public then has to find. Like time everywhere in the
model, Hearts are counted in full-time jobs: 0.05 is two hours a week."""
import numpy as np

SHIFT = 0.3                              # those who help for pay do so 12 hours a week


def start(w):
    n = w.n
    r = np.random.default_rng(170_000 + w.seed)
    w.hearts = np.zeros(n)                   # Hearts saved
    w.hearts_will = r.random(n)              # low = easily persuaded to help for pay
    w.hearts_kind = r.random(n)              # low = helps for the sake of it, credit or not
    w.hearts_asks = r.random(n)              # low = finds it easy to accept help
    w.hearts_work = np.zeros(n)              # hours of help given this month
    w.hearts_kindly = np.zeros(n)            # ... by those who would help for credits alone
    w.hearts_relief = np.zeros(n)            # hours of care taken off someone's hands
    w.hearts_pay = np.zeros(n)               # pay in money, after tax
    w.hearts_gross = np.zeros(n)             # ... before tax, in months of need
    w.hearts_issued = w.hearts_used = w.hearts_wanted = w.hearts_money_cost = 0.0
    w.had_support = np.zeros(n, bool)


def month(w):
    s = w.s
    if not s.hearts:
        return
    need = w.child_load + w.kin_load
    w.hearts *= 1 - s.hearts_decay
    _hand_out(w, need)
    wanted, purse = _wanted(w, need)
    offered, for_pay = _offered(w)

    # each Heart meets an hour of help, as far as there are helpers and Hearts to pay them with
    hours = min(wanted.sum(), offered.sum())
    bought = wanted * (hours / max(wanted.sum(), 1e-12))
    w.hearts_work = offered * (hours / max(offered.sum(), 1e-12))
    _spend(w, bought, purse)
    w.hearts_kindly = w.hearts_work * ~for_pay           # ... by those who help anyway
    in_money = np.where(for_pay, s.hearts_money, 0.0)
    w.hearts += w.hearts_work * (1 - in_money)           # the rest of their pay is in Hearts

    w.hearts_relief = s.hearts_quality * bought
    left = 1 - w.hearts_relief / np.maximum(need, 1e-12)
    w.child_load, w.kin_load = w.child_load * left, w.kin_load * left
    w.care_load = w.child_load + w.kin_load + w.ill_load
    w.hearts_gross = s.hearts_rate * w.hearts_work * in_money     # months of need, before tax
    w.hearts_used, w.hearts_wanted = float(bought.sum()), float(wanted.sum())
    # someone has to match people, answer the phone and keep the accounts
    running = s.hearts_running * s.hearts_rate * hours
    w.services_wanted += running
    w.care_wanted += running


def _hand_out(w, need):
    """The same to everyone, or to those with someone to care for in proportion to the hours,
    or only for the hours beyond eleven a week."""
    s = w.s
    if s.hearts_to == "everyone":
        new = np.full(w.n, float(s.hearts_amount))
    else:
        hours = need if s.hearts_to == "carers" else np.maximum(0, need - 11 / 40)
        new = hours * (s.hearts_amount * w.n / max(hours.sum(), 1e-12))
    w.hearts += new
    w.hearts_issued = float(new.sum())
    if s.hearts_gifts > 0:                   # some of what nobody at home needs is passed on
        idle = s.hearts_gifts * w.hearts * ((need + need[w.partner]) == 0)
        w.hearts += need * (idle.sum() / max(need.sum(), 1e-12)) - idle


def _wanted(w, need):
    """Some care can be done by others, and some people accept help from outside the family.
    Couples who live together share their Hearts."""
    s = w.s
    want = s.hand_over * need * (w.hearts_asks < s.asks_for_help)
    purse = np.where(w.apart, w.hearts, w.hearts + w.hearts[w.partner])
    both = np.where(w.apart, want, want + want[w.partner])
    return want * np.minimum(1, purse / np.maximum(both, 1e-12)), purse


def _spend(w, bought, purse):
    both = np.where(w.apart, bought, bought + bought[w.partner])
    w.hearts *= np.clip(1 - both / np.maximum(purse, 1e-12), 0, 1)


def _offered(w):
    """A few help whatever they get for it. Others do if it pays, and if they have the time."""
    s = w.s
    busy = np.where(w.employed, w.hours * w.auto_hours, w.in_jg * s.jg_hours) + w.care_load
    room = np.where(w.unwell | w.on_leave, 0.0, np.maximum(0, 1 - busy))
    # money that is taken back from one's support is worth nothing to oneself
    kept = np.where(s.hearts_count & w.had_support & ~w.employed, 0.0, 1 - w.tax)
    worth = s.hearts_money * kept + (1 - s.hearts_money) * s.hearts_trust
    # credits alone have never made more than a few give an hour or two a week
    for_pay = (w.hearts_will < s.hearts_take * worth) & (s.hearts_money > 0)
    kind = ~for_pay & (w.hearts_kind < s.volunteers)
    return np.minimum(room, SHIFT * for_pay + s.volunteer_hours * kind), for_pay


def pay(w):
    """Helpers' pay in money. Called after wages and support have been worked out."""
    s = w.s
    if not s.hearts:
        return
    gross = w.hearts_gross * w.price_indexed
    w.hearts_pay = gross * (1 - w.tax)
    w.hearts_money_cost = float(gross.sum())
    w.tax_income += w.tax * w.hearts_money_cost
    w.had_support = w.support > 0
    if s.hearts_count:                       # counted as income by those who pay support
        less = np.where(w.employed, 0.0, np.minimum(w.support, w.hearts_pay))
        w.support = w.support - less
