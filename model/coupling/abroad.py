"""Other countries: trade, what the krona is worth, and money that can leave. (v0.17.1)

Part of what is made is sold abroad, and part of what people buy is made there. Kronor that leave
end up with people in other countries. If they get too many, or can earn more elsewhere, they pay
less for them: the krona gets weaker. Then what comes from abroad gets dearer, and more is sold
there. A weaker krona is the way a country with its own money pays when money wants to leave.

Two kinds of money can move. Savers place some of theirs abroad when it gives more there. And
companies put their new machines where the owners can keep more of what they give."""
import numpy as np

# How trade follows the krona. When it is 1% weaker (IMF 2017): exporters are paid this much more
# in kronor, importers pay this much more, and the amounts change by this much, all in %
PAID_MORE, COSTS_MORE, AMOUNTS = 0.45, 0.60, 0.20
IN_PRICES = 0.12        # and what people buy gets this much dearer, in the end (the Riksbank)
TOO_MANY = 0.5          # kronor abroad worth 1% of a year's production make it 0.5% weaker
RATES = 0.3             # how the krona follows interest, for each unit of `money_moves`
BUFFER = 6              # nobody moves the last six months of needs


def start(w):
    w.weak = 1.0                             # 1 = the usual krona; 1.1 = 10% weaker
    w.outside = 0.0                          # kronor that people in other countries have
    w.away = np.zeros(w.n)                   # what each person has abroad, in goods there
    w.imports = w.exports = 0.0


def trade(w, made, wanted):
    """Goods from abroad minus goods sold there."""
    s = w.s
    if s.trade == 0:
        return 0.0
    # when people here want more than can be made, more comes from abroad and less is sold there
    tight = float(np.clip(wanted / max(made, 1e-9), 0.7, 1.4))
    costs = 1.0
    w.exports = min(0.8 * made, s.trade * made * w.weak ** AMOUNTS / tight ** 0.25)
    w.imports = s.trade * wanted * w.weak ** -AMOUNTS * tight ** 0.5
    if s.nature_whole:                       # dearer to make here, because of nature? Buyers ...
        w.exports *= w.dearer_here ** (-AMOUNTS / (1 - PAID_MORE))   # ... react as when the krona
        w.imports *= w.dearer_here ** (AMOUNTS / COSTS_MORE)         # makes our goods dearer, and
        costs = w.dearer_here                # those who sell abroad ask for what it costs
    left = w.price * (w.imports * w.weak ** COSTS_MORE - w.exports * w.weak ** PAID_MORE * costs
                      + w.raw_abroad * s.nature_work * w.weak ** COSTS_MORE)
    w.firm_cash -= left
    w.outside += left
    return w.imports - w.exports


def month(w):
    """The krona finds its price, and savers move their money."""
    s = w.s
    if s.trade == 0:
        return
    if s.krona == "floats":
        year = 12 * max(w.output, 1e-9) * w.price
        goal = (TOO_MANY * w.outside / year
                + RATES * s.money_moves * (s.fear - w.rate_gap_long))
        before = w.weak
        w.weak *= np.exp((np.clip(goal, -0.7, 0.7) - np.log(w.weak)) / 12)
        push = IN_PRICES * np.log(w.weak / before)
    else:                                    # fixed: only differences in prices change it
        w.weak *= np.exp(s.inflation_target - w.inflation)
        push = 0.0
    w.price *= np.exp(push)
    if s.money_moves > 0:
        better = s.fear - w.rate_gap_long    # what one gets elsewhere, compared with here
        there = w.away * w.weak * w.price
        spare = np.maximum(0, w.savings + there - BUFFER * w.price)
        goes = (np.clip(s.money_moves * better, 0, 0.9) * spare - there) / 12
        move(w, np.minimum(goes, w.savings))


def move(w, kronor):
    """Money leaves (or comes home, if below zero)."""
    w.savings = w.savings - kronor
    w.away = np.maximum(0, w.away + kronor / (w.weak * w.price))
    w.outside += float(kronor.sum())


def bring_home(w, who):
    if w.s.money_moves > 0:
        move(w, -w.away * w.weak * w.price * who)


def interest(w):
    """With a fixed krona interest has to follow other countries, and more if money leaves."""
    year = 12 * max(w.output, 1e-9) * w.price
    return float(np.clip(w.s.fear + 0.05 * w.outside / year, -0.02, 0.15))
