I'll build v0.2.1 as a new file alongside v0.2. I'll start by checking the palette's diverging colours for the signed heatmaps.

Now the design log.

I've built and run v0.2.1 (about 40 seconds on two cores). Running it on your Ryzen with `--jobs 16` should take only a few seconds. `DESIGN_LOG.md` lists every assumption with an ID, what it stands for, and what would show it to be wrong, so all three of us can refer to the same thing.

During the run I found a bug in my own housing-allowance test (the one that pays the cash but judges rent as if there were no allowance). It first made the allowance look harmful. It's fixed and recorded in the log.

**What v0.2.1 shows** (synthetic parameters throughout; the confidence intervals only cover random variation between runs, not uncertainty about the parameters themselves)

1. **The housing allowance's effect comes almost entirely from it being cash.**
   - With only the cash part kept, it cuts deprivation by 70%, almost the full 72%. Paying the landlord without easing anything else gets only 31–36%.
   - So in this model, its success comes from being the one piece of unconditional money that reaches people who are sanctioned or fail the savings test, not from being about housing.
   - The lever that is specifically about housing is rapid rehousing. It removes 91% of the harm from losing a home, and about a third of the harm from losing a job.
2. **The two shock standards separate two things.**
   - Under Conditional, losing a job causes about 49 extra deprivation-months. A single month of income deprivation with the job kept causes about 6.
   - So most of the harm comes from how long the job loss lasts and how it's handled, more than from life domains being tightly linked once one falls.
   - Under Universal, a deprivation stays in the domain where it lands and clears in about a month: the diagonal reads exactly 1.0.
3. **Living conditions and resilience point the same way here.** Without any shock, the Conditional population already accumulates about 12 deprivation-months per household over five years, against about 1 for Universal and 2 for Family. With a more fragile population, Universal's baseline rises to 8.7, but the harm caused by the shock stays small (1.9).
4. **The test of conditionality's legitimate aim gives a clear answer within the model.**
   - Voluntary job-search support, with no compliance requirement, leads to less shock-caused deprivation than compulsory activation of the same strength: 62 vs 81. It even beats compulsory activation twice as strong (70).
   - It costs more in transfers (+9 months of need per shocked household).
   - It also assumes everyone takes up the support and that there's no competition for jobs.
5. **Rules overlap and reinforce each other in ways you can't see one rule at a time.**
   - Rapid rehousing plus a housing allowance overlap heavily: −21 deprivation-months compared with adding up their separate effects.
   - Removing sanctions alongside a housing allowance reinforces it: +15.
   - "No eviction" plus "rapid rehousing" overlap completely, as they logically must. That's a useful sanity check.
6. **Family protection depends heavily on savings:** shock-caused harm ranges from 28 to 62 deprivation-months across the savings levels tested. Universal doesn't depend on savings at all.

**Files**
- `structural_coupling_v021.py` is the model. Run it with `python3 structural_coupling_v021.py`. `--quick` gives a smaller, faster run, and `--jobs N` sets how many processor cores to use.
- `DESIGN_LOG.md` is the assumptions log.
- `v021_results.txt` has every table.
- `v021_causal_matrices.png` shows where shocks spread.
- `v021_rule_isolation.png` shows the one-rule-at-a-time results.

v0.3 (limited job vacancies) is now the clear next step. Point 4, and every result involving activation, depends on whether one person's success costs someone else their job.
