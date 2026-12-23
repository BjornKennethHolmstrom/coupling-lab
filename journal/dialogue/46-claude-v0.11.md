I stopped when you interrupted. v0.11 is half done and nothing has been delivered. The predictions, the new code and the experiment script are written, and the old results are unchanged with the new parts off. The full run (about 75 minutes) hasn't started.

There is an early result on Paper IV's claim that state limits do worse than none. It comes from a quick scan of 91 versions of the model where we take more than nature gives. The scan has only nature and its users, without the society around them, so the numbers will change in the full run.

**Share of versions where nature is worn down after 50 years**

| Limits set by officials | Nature as today | Nature slowly shrinking |
|---|---|---|
| No limits | 57% | 95% |
| Last year's survey | 0% | 8% |
| Ten-year-old survey | 0% | 15% |
| Averaged, too hopeful and set too high | 2% | 40% |
| Everything goes wrong | 93% | 100% |

- **Old information alone does little harm here.** That goes against my own prediction. It starts to matter when nature itself is changing.
- **Hopeful figures and limits set above the advice do more harm than delay.** Both are documented in real fisheries.
- **Paper IV's result can happen, but only in the extreme case.** With very old and very hopeful figures, limits set far too high and every quota used up, limits did worse than none in 51% of versions (33% when nature shrinks).

The recession part works, but I've only tried it on two societies, which is too few to conclude anything.

Shall I carry on with the full run, or do you want to change something first?

---

Hope it was find to interrupt, just wanted to give you this, if it is helpful, the code behind the papers

---

Interrupting was fine, and this is just what I was missing: now I can see how Paper IV gets its result instead of guessing. I'll read the code first, then carry on with v0.11.

The answer is clear, and it's worth telling you before I go on. I'll also check that the paper's published table comes out when the code is run exactly as it stands.

Your code settled the Paper IV question. "State management is worse than open access" doesn't come from late or narrow information:

- **The delay has no effect in the code.** The 12-month lag is calculated (`t_obs` in `observe_resource`) but never used. Setting it to 0 or 120 months gives exactly the same numbers.
- **The state is given a much bigger catch.** It may take 30% of the stock every month, while the resource grows by at most 8% a month. The community takes about 6%. If the two swap shares, the community collapses just as often (99%).

The idea behind the paper survives, though. With the delay switched on and a more reasonable share, late information does harm: months in collapse rise from 28% to 46%.

I'm carrying on with v0.11 and including this test in it.

Old results are still identical. Starting the full run (about 55 minutes), and I'll write the documentation meanwhile.

The run is going. I'll wait for it before writing anything about what it shows.

The figure reads well. Now the log, guide and site texts.

Everything passes in a fresh copy. Last checks: the pages on a phone-sized screen, and the whiteboard.

v0.11 is ready, and three of my five predictions were wrong.

**Nature**
- **Old information does little harm by itself.** With no limits, nature is worn down in 34% of the versions. With limits it's 0%, even when the survey is ten years old. If nature itself slowly shrinks, it's 58% without limits and 7% with ten-year-old surveys.
- **Hope does more harm than delay.** Averaged and too-hopeful figures, with limits set above the advice, give 18% when nature shrinks. Both errors are real: across 230 fisheries, scientists had counted about 11.5% too many fish, and EU ministers allowed catches averaging a fifth more than researchers recommended.

**A long recession**
- **A right to a public job** holds unemployment down from the first month, but prevents only 23% of the insecurity over twelve years.
- **A government two years late** prevents 55%, with a third more public work. It does nothing in the first three years, when things are worst.
- **Why late did better:** hardship comes after unemployment, and the right closes while many are still in trouble. A right that closes slowly prevents 34%.
- **Main caveat:** if people in public jobs look half as much for ordinary work, the gains roughly halve. The model also leaves out that Swedish programmes in the 1990s probably cost some ordinary jobs.

**Paper IV**
- The gap between community (30% collapse) and bioregional (4%) was also chance. Over 100 runs they are about equal, at 8% and 7%.
- The site entry and one journal entry say openly that the paper's delay was never used. Please read them before you push, since it's your paper. The paper probably needs a correction too, and I can draft one.

```
cd ~/Code/coupling-lab
unzip -o ~/Downloads/coupling-lab-v0.11.zip -d ..
git add -A
git commit -m "v0.11: institutions that see late"
git push
```

To run it: `python3 seeing_late.py` in `model/` (about 35 minutes, or `--quick`). `python3 paper_four_again.py` repeats the Paper IV test in under a minute. I've updated the whiteboard too.

Next is v0.11.1, trust. Paper XIII's code comments say the trust trap only appeared once the system was made unstable on its own, so I'd first ask whether anything in our model behaves like that.
