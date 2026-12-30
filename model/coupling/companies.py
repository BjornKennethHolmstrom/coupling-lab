"""Companies: machines, investment, profits, and who owns them. (v0.14)

People with machines make more than people without. What is left when wages are paid is profit:
part of it is spent on new machines, and the rest goes to the owners. Companies buy fewer machines
when sales fall or loans are dear, and that is how a small slump can become a large one.
The owners are a few who hold shares, those who work there, everyone alike, or a mix of these.
A fund can also take over a part for all, a little each month. (v0.16)"""
import numpy as np


def start(w):
    s, n = w.s, w.n
    r = w.random_shares = np.random.default_rng(300_000 + w.seed)
    likes = np.exp(s.share_spread * r.normal(size=n))    # some put their savings in shares ...
    w.likes_shares = np.minimum(likes, np.quantile(likes, 0.995))      # ... and most do not
    w.shares = np.zeros(n)                   # part of all companies that each person owns
    w.machines = 1.0                         # compared with what is needed
    w.investment_wanted = w.invested = 0.0
    w.busy = 0.0                             # how well things sell, lately
    w.paid_out, w.profit_tax, w.shared_profit = 0.0, 0.0, 0.0
    w.for_all = 0.0                          # what each person got this month as one of all owners
    w.yearly_profit = 0.0                    # what owners got lately, per year in months of need
    w.shorter_hours = np.zeros(w.n_regions)  # work shared instead of jobs lost
    w.sold, w.usual_output, w.usual_demand = 0.0, 0.0, 1.0
    w.workers_own, w.all_own = {"workers": (1.0, 0.0), "all": (0.0, 1.0),
                                "mixed": (s.workers_part, s.all_part)}.get(s.company_owners,
                                                                          (0.0, 0.0))
    w.beside = 0.0                           # public money spent or taken in beside the budget
    if s.companies:
        likely = w.likes_shares * w.wage * (0.2 + w.life / 552)
        w.shares = likely / likely.sum()


def parts(w):
    """Which part of the companies is owned by a few, by those who work there, and by all?"""
    return max(0.0, 1 - w.workers_own - w.all_own), w.workers_own, w.all_own


def still_to_take(w):
    """How much of the companies is the fund still to take over?"""
    if w.s.fund in ("", "back") or not w.s.companies:
        return 0.0
    return max(0.0, w.s.fund_goal + w.s.fund_workers - w.all_own - w.workers_own)


def take_over(w, part):
    """A part of all companies passes from those who hold shares to the fund and the workers."""
    goal = w.s.fund_goal + w.s.fund_workers
    w.all_own += part * w.s.fund_goal / goal
    w.workers_own += part * w.s.fund_workers / goal


def fund_grows(w):
    """New shares are given to the fund, so that all others own a smaller part; or it buys shares
    from everyone who has some, at what they are worth, with public money."""
    s = w.s
    if s.fund == "back":                     # undone: its shares go back to the other owners
        w.all_own = max(0.0, w.all_own - s.fund_goal / (12 * s.fund_years))
    left = still_to_take(w)
    if left <= 0 or s.fund == "estates":     # estates: see `leave`
        return
    part = min(left, (s.fund_goal + s.fund_workers) / (12 * s.fund_years))
    if s.fund == "bought":
        cost = value(w) * part / max(parts(w)[0], 1e-9)
        w.savings += cost * w.shares
        w.debt += cost
        w.beside += cost
    take_over(w, part)


def make_more(w):
    """What machines add: 1 = nothing."""
    return 1 + w.s.machines_add * w.machines if w.s.companies else 1.0


def pay_gap(w):
    """How far is pay from what it can be, with the machines there are?"""
    made = make_more(w) / (1 + w.s.machines_add) if w.s.companies else 1.0
    return w.s.pay_follows * np.log(made) - np.log(w.wage_level / (w.price * w.richer))


def plan(w, output):
    """How much do companies want to invest this month?"""
    s = w.s
    if not s.companies:
        return 0.0
    # what is needed to keep the machines when everyone who usually works is at work
    if w.month <= 12 or w.usual_output == 0:
        w.usual_output = output
    w.usual_output += (output - w.usual_output) / 120
    mood = 1 + s.invest_swing * w.busy - s.invest_rate * w.rate_gap_long
    if still_to_take(w) > 0:                 # owners who are losing their companies hold back
        mood -= s.fund_scares
    mood -= s.tax_scares * max(0.0, s.profit_tax - 0.3)
    if s.invest_moves > 0 and parts(w)[0] > 0:
        mood -= s.invest_moves * worse_here(w)
    w.investment_wanted = s.invest_share * w.usual_output * float(np.clip(mood, 0.2, 1.8))
    return w.investment_wanted


def after_sales(w, invested, sold):
    """Machines wear out and are replaced; and how well did things sell?"""
    s = w.s
    w.sold = sold
    if not s.companies:
        return
    w.invested = invested
    needed = max(s.invest_share * w.usual_output, 1e-9)
    w.machines += s.wear / 12 * (invested / needed - w.machines)
    now = float(np.clip(w.demand / max(w.output, 1e-9) - 1, -0.3, 0.3))
    w.busy += (now + (w.labour_demand - w.usual_demand) - w.busy) / 3
    w.usual_demand += (w.labour_demand - w.usual_demand) / 60


def share_profits(w, payout):
    """Profits are taxed, and then go to the owners. Returns profits (to those who hold shares)
    and what is shared by workers or by all."""
    s, n = w.s, w.n
    w.profit_tax = s.profit_tax * payout
    net = payout - w.profit_tax
    w.yearly_profit += (12 * net / w.price - w.yearly_profit) / 24
    few, workers, everyone = parts(w)
    w.for_all = net * everyone / n
    if few == 1:
        return net * w.shares / w.shares.sum(), np.zeros(n)
    work = w.wage * w.hours
    work = work if work.sum() > 0 else np.ones(n)
    if workers == 1:
        return np.zeros(n), net * work / work.sum()
    if everyone == 1:
        return np.zeros(n), net * np.ones(n) / n
    return few * net * w.shares / w.shares.sum(), workers * net * work / work.sum() + w.for_all


def soon(wanted, years):
    """Something changes a little each year for some years, and then stays. How much does it count
    today, compared with a change at once, for those who want a return of `wanted` a year?"""
    return (1 - np.exp(-wanted * years)) / (wanted * years) if years > 0 else 1.0


def kept(w):
    """How much of what a share gives today can its owner count on in the years to come? Two parts:
    what the fund leaves, and what coming taxes leave."""
    s, fund, tax, wanted = w.s, 1.0, 1.0, wants(w)
    left = still_to_take(w)
    if s.fund == "new" and left > 0:         # buyers know that each share will soon give less
        years = left * s.fund_years / (s.fund_goal + s.fund_workers)
        fund = 1 - left / parts(w)[0] * soon(wanted, years)
    if s.profit_tax_goal > s.profit_tax:     # ... or that the tax on profits will rise
        tax = 1 - ((s.profit_tax_goal - s.profit_tax) / (1 - s.profit_tax)
                   * soon(wanted, s.taxes_grow))
    return fund, tax


def wants(w):
    """The return that owners of shares want: more when interest is high, or when they worry."""
    return max(0.02, w.s.share_yield + 0.5 * w.rate_gap_long + w.s.fear)


def worse_here(w):
    """How much less can owners keep of what a new machine gives, compared with abroad?"""
    s = w.s
    if s.together:
        return 0.0
    usual = wants(w) - s.fear
    fund, tax = kept(w)
    return 1 - (1 - s.profit_tax) / (1 - 0.3) * fund * tax * usual / (usual + s.fear)


def value(w):
    """What all shares are worth: what they give a year, compared with what else one can get."""
    few = parts(w)[0]
    if not w.s.companies or few == 0:
        return 0.0
    fund, tax = kept(w)
    return few * w.yearly_profit * w.price * fund * tax / wants(w)


def month(w, leaving=None):
    """Shares change hands: some are always for sale, and those with money to spare buy them."""
    s = w.s
    if not s.companies or parts(w)[0] == 0:
        return
    if leaving is None:
        fund_grows(w)
    total = value(w)
    if total <= 0:
        return
    if leaving is None:
        offered = s.share_turnover * w.shares
        needs_money = w.owed > 0             # those with debts sell to pay them
        offered = np.where(needs_money, np.minimum(w.shares, np.maximum(offered, w.owed / total)),
                           offered)
    else:
        offered = w.shares * leaving
    spare = np.maximum(0, w.savings - 6 * w.price) * w.likes_shares
    if leaving is not None:
        spare = spare * ~leaving
    if spare.sum() <= 0 or offered.sum() <= 0:
        return
    bids = spare / spare.sum() * offered.sum() * total
    bids = np.minimum(bids, np.maximum(0, w.savings - 6 * w.price))      # nobody pays with loans
    paid = bids.sum()                        # too few buyers: some shares are not sold ...
    if leaving is None:
        offered = offered * paid / (offered.sum() * total)
        price = total
    else:                                    # ... but an estate is sold at whatever it fetches
        price = paid / offered.sum()
    w.savings += offered * price - bids
    bought = bids / paid * offered.sum() if paid > 0 else np.zeros(w.n)
    w.shares += bought - offered


def leave(w, leaves):
    """Shares go to the children, or are sold when nobody takes over."""
    s = w.s
    if not s.companies or parts(w)[0] == 0:
        return
    if s.fund == "estates" and still_to_take(w) > 0 and w.shares[leaves].sum() > 0:
        few, held = parts(w)[0], w.shares[leaves].sum()
        gives = min(s.fund_estates, still_to_take(w) / (few * held))     # part of what they leave
        take_over(w, few * held * gives)
        w.shares[leaves] *= 1 - gives
        w.shares /= w.shares.sum()
    if s.inheritance == "children":
        for i in np.nonzero(leaves & (w.shares > 0) & ~w.must_sell)[0]:
            heirs = np.nonzero((w.parents_place == i // 2) & ~leaves)[0]
            if len(heirs):
                w.shares[heirs] += w.shares[i] / len(heirs)
                w.shares[i] = 0.0
    month(w, leaves)


def keep_jobs(w):
    """Part of the jobs that would be lost are kept by working shorter hours."""
    s = w.s
    if s.company_owners == "workers" and s.companies:
        return s.workers_keep
    if (s.company_owners == "mixed" or w.workers_own > 0) and s.companies:
        say = 1 if s.workers_say == "full" else w.workers_own
        return max(s.workers_keep * say, s.short_work)
    return s.short_work


def share_work(w, normal):
    """How many jobs do employers want to keep, when there is work for fewer?"""
    kept = keep_jobs(w)
    gap = max(0.0, 1 - w.labour_demand)
    return kept * gap * normal * w.auto_demand


def shorten(w, work_for, working):
    """When more people have jobs than there is work for, all work shorter hours."""
    if keep_jobs(w) > 0:
        enough = np.divide(work_for, working, out=np.ones(w.n_regions), where=working > 0)
        w.shorter_hours = np.clip(1 - enough, 0, 0.5)
