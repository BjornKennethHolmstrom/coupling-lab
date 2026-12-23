I'll start with what the frameworks actually say about Leaves, and with your latest version of the repo.

Old results are reproduced exactly when Leaves are off, and v0.10 is too. Now the experiment itself, which first repeats the Uganda trial inside the model.

The figure works. Now the log, guide, site texts and roadmap.

All the tests pass in the fresh copy, so I'm sending it.

v0.10.1 is ready, and Leaves do better in the model than I expected. I tested the design in your drafts: a charge on using nature pays the people whose places recover.

**Risk that nature is worn down after 50 years** (simulated)

| What society does | Risk |
|---|---|
| Nothing | 34% |
| Pay for promises to take less, or for results | 23% |
| Charge on use, shared out to all | 16% |
| Leaves (charge and reward) | 6% |
| Limits | 2% |
| Limits and Leaves | 0% |

**What's behind it**

- **The charge does most of the work.** Where limits already exist, the reward adds almost nothing.
- **Yearly rewards mostly pay for measuring errors.** Forests change so slowly that only 6% of the money goes to real recovery. Measured every ten years, it's 46%. This backs your frameworks' rule that slow matters need slow decisions, though I haven't tested whether people would act on a reward that rare.
- **Starting 25 years late helps little,** with Leaves (27%), gentle limits (25%) or both (20%).

**What it suggests for the frameworks:** set limits first, then a charge on use shared out to everyone. Keep Leaves as a slow, careful record, with money only where nature needs help or people can't agree on limits.

**Fitted to real studies**

- **Uganda:** villages where forest owners were paid lost 4.2% of their tree cover, against 9.1% elsewhere. But the clearing started again when the money stopped.
- **Carbon credits:** fewer than 16% stood for real cuts in emissions.

How much a reward for results motivates people, and how large the measuring errors are, are my guesses. I read the studies through summaries, so check the numbers before quoting them. The model also can't see what it means to be thanked for tending a place without any money, which may be the best part of the idea.

**Install**

```bash
cd ~/Code
unzip -o ~/Downloads/v0101_update.zip
cd coupling-lab
git add model results site
git commit -m "v0.10.1: Leaves, charges and limits compared"
git push
```

To run it yourself, use `python3 paying_for_nature.py` in `model/` (about 35 minutes on two cores), or add `--quick`.

The whiteboard is updated. Next is v0.11, institutions that change: trust, crises, and the way from one system to another.
