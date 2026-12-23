"""Why did state management do worst in Paper IV? Its own model, one change at a time. (v0.11)

    python3 paper_four_again.py       (under a minute)

The model is Björn Kenneth Holmström's, from "Governance as Engineering", Paper IV
(paper_iv_commons_requisite_variety.py, MIT licence), rewritten shorter with three switches: how
much each regime allows people to take, how old its information is, and how often it decides.
"""
import numpy as np

PLACES, USERS, MONTHS = 12, 20, 360
FULL, GROWTH = 100.0, 0.08                    # most there can be in a place; growth per month
RUNS = 200


def neighbours():
    """A little moves between places that lie close to each other."""
    apart = np.abs(np.subtract.outer(range(PLACES), range(PLACES)))
    return np.where((apart > 0) & (apart <= 2), 0.02, 0.0)


def allowed(regime, seen, month, r, share):
    """What each user takes, given how much there seems to be. `share`: of the stock, a month."""
    if regime == "open access":
        return np.clip(2.0 * r.uniform(0.8, 1.5, USERS), 0, seen / USERS * 1.8)
    fair = seen * share / USERS
    if regime == "state":                     # not everyone keeps to it
        return fair * (0.7 * r.uniform(0.5, 1.0, USERS) + 0.3 * 1.4)
    if regime == "community":                 # those who take too much are sanctioned
        extra = r.normal(0, 0.15, USERS)
        takes = fair * (1 + extra)
        takes[extra > 0.1] *= 1 - 0.8 * 0.5
        return np.clip(takes, 0.1, fair * 1.5)
    season = 0.7 + 0.3 * np.sin(2 * np.pi * month / 12)              # bioregional
    fair = fair * season
    return np.clip(fair * (1 + r.normal(0, 0.06, USERS)), 0.05, fair * 1.2)


# share of the stock that may be taken each month, and error in what is seen, as in the paper
SHARE = {"open access": 0.0, "state": 0.3, "community": GROWTH * 0.8, "bioregional": GROWTH}
ERROR = {"open access": 8.0, "state": 8.0, "community": 1.0, "bioregional": 1.0}


def thirty_years(regime, seed, share=None, delay=0, every=1, error=None):
    """Returns the average stock and the share of months in collapse (below 20%)."""
    r = np.random.default_rng(seed)
    share = SHARE[regime] if share is None else share
    error = ERROR[regime] if error is None else error
    near, stock, past = neighbours(), np.full(PLACES, 0.7 * FULL), []
    share_left, seen = np.zeros(MONTHS), None
    for month in range(MONTHS):
        room = (FULL + 8 * np.sin(2 * np.pi * month / 12)
                - 20 * np.sin(2 * np.pi * month / 240))              # seasons, and a slow decline
        past.append(stock.sum())
        if month % every == 0:
            seen = max(past[max(0, month - delay)] + r.normal(0, error), 0.1)
        takes = np.maximum(allowed(regime, seen, month, r, share), 0).sum()
        taken = takes * stock / max(stock.sum(), 0.01)
        stock = (stock + GROWTH * stock * (1 - stock / room) + near @ stock
                 - stock * near.sum(axis=1) + r.normal(0, 3, PLACES) - taken)
        stock = np.clip(stock, 0, 1.5 * room)
        share_left[month] = stock.sum() / (PLACES * room)
    return share_left.mean(), (share_left < 0.2).mean()


def average(regime, **changes):
    return np.mean([thirty_years(regime, i, **changes) for i in range(RUNS)], axis=0)


SAME = SHARE["community"]
QUESTIONS = {
    "AS IN THE PAPER": [
        ("open access", {}), ("state", {}), ("community", {}), ("bioregional", {})],
    "DOES THE DELAY EXPLAIN IT? The paper describes 12 months; in its code it has no effect": [
        ("state", {"delay": 12}), ("state", {"delay": 12, "every": 12})],
    "DOES THE SHARE EXPLAIN IT? The state may take what the community takes": [
        ("state", {"share": SAME}), ("state", {"share": SAME, "delay": 12}),
        ("state", {"share": SAME, "delay": 12, "every": 12})],
    "... and the community what the state takes": [("community", {"share": 0.3})],
    "WOULD A MORE CAUTIOUS STATE DO WELL, WITH OLD NEWS?": [
        ("state", {"share": 0.04, "delay": 12, "every": 12}),
        ("state", {"share": 0.04, "delay": 60, "every": 12})],
}


def report(out=print):
    out("Paper IV again: its own model, one change at a time. "
        f"30 years, average of {RUNS} runs with different chance events")
    for title, cases in QUESTIONS.items():
        out(f"\n{title}\n  {'':<84}{'stock left':>10}{'months in collapse':>20}")
        for regime, changes in cases:
            left, collapse = average(regime, **changes)
            words = {"share": "takes {:.1%} of the stock a month", "delay": "{} months late",
                     "every": "decides every {} months"}
            how = ", ".join([regime] + [words[k].format(v) for k, v in changes.items()])
            out(f"  {how:<84}{left:>10.1%}{collapse:>20.1%}")


if __name__ == "__main__":
    report()
