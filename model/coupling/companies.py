"""Companies: machines, investment, profits, and who owns them. (v0.14)

People with machines make more than people without. What is left when wages are paid is profit:
part of it is spent on new machines, and the rest goes to the owners. Companies buy fewer machines
when sales fall or loans are dear, and that is how a small slump can become a large one.
The owners are a few who hold shares, those who work there, everyone alike, or a mix of these."""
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
    if s.companies:
        likely = w.likes_shares * w.wage * (0.2 + w.life / 552)
        w.shares = likely / likely.sum()


def parts(s):
    """Which part of the companies is owned by a few, by those who work there, and by all?"""
    if s.company_owners == "mixed":
        return max(0.0, 1 - s.workers_part - s.all_part), s.workers_part, s.all_part
    return tuple(float(s.company_owners == who) for who in ("few", "workers", "all"))


def make_more(w):
    """What machines add: 1 = nothing."""
    return 1 + w.s.machines_add * w.machines if w.s.companies else 1.0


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
    few, workers, everyone = parts(s)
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


def value(w):
    """What all shares are worth: what they give a year, compared with what else one can get."""
    s = w.s
    if not s.companies or parts(s)[0] == 0:
        return 0.0
    gives = parts(s)[0] * w.yearly_profit * w.price
    return gives / max(0.02, s.share_yield + 0.5 * w.rate_gap_long)


def month(w, leaving=None):
    """Shares change hands: some are always for sale, and those with money to spare buy them."""
    s = w.s
    if not s.companies or parts(s)[0] == 0:
        return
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
    if not s.companies or parts(s)[0] == 0:
        return
    if s.inheritance == "children":
        for i in np.nonzero(leaves & (w.shares > 0))[0]:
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
    if s.company_owners == "mixed" and s.companies:
        say = 1 if s.workers_say == "full" else s.workers_part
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
