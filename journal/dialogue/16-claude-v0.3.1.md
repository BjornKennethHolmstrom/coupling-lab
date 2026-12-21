I'll follow ChatGPT's path, with one concession: it's right that incentives belong inside v0.4's model of human agency, not before it. Reservation wages and different responses to security *are* human diversity. So this is a bounded v0.3.1:

- **Vacancy fix:** hiring capped by actual vacancies, plus a job-stock conservation test that runs before and after the fix.
- **Verification:** all displacement probes rerun on the corrected labour market.
- **Fiscal-buffer sensitivity:** varying the state budget to locate the saturation threshold.
- **Compound shocks:** job loss, illness, eviction and loss of entitlement, alone and in pairs.
- **Two separate scarring effects:** damage to *finding* a job and damage to *keeping* one, varied independently, so the strongest incentive test is clean.

The fiscal threshold and the compound shocks look meaningful, but the conservation test still fails after the fix: there's still a slot excess. I'll debug it before trusting anything.

Good. Updating the design log, then delivering.

I've built and run v0.3.1 (about 80 seconds on two cores). I agree with ChatGPT's point on sequencing: incentives now belong inside v0.4, and the design log says so.

**The vacancy fix works.** My conservation test reproduces ChatGPT's count of extra job slots in v0.3 exactly (37.5, 81.5 and 84.5 per 4,000 households), and v0.3.1 brings it to zero. While debugging I found a second accounting slip of my own: the shock also reduced the sustainable job stock for people who already had no job. It's fixed and recorded in the log.

**What the corrected run shows** (synthetic parameters, so these are hypotheses)

1. **Displacement is higher than v0.3 suggested.**
   - Jobs permanently gone: about 73–82% (not over 100%; that came from the vacancy bug).
   - Jobs recovering: about 62%.
   - Opportunity-creation scenarios: about 50–58%.
   
   ChatGPT's principle gets stronger: helping someone compete for a scarce resource is not the same as meeting the need.
2. **The fiscal buffer has a sharp threshold.** When 40% of people are permanently out of work, the Universal configuration goes from collapse (162 deprivation-months at a 30% budget) to near-complete protection (1.8 at 40%). The buffer works once it's large enough to cover the *correlated* shock, not the average one. As ChatGPT stressed, this is a money limit in the model, not a measure of real productive capacity.
3. **Each configuration has its own dangerous pair of shocks:**
   - **Universal:** job loss plus losing entitlement. Each alone does almost nothing (0.3 and 0.8 deprivation-months); together they cause 21.7.
   - **Conditional:** job loss plus illness (+47 beyond the sum of the parts), because health care is tied to the job.
   - **Family:** job loss plus eviction (+18). Kin can cover income, but not a lost home.
   
   In every case, the worst pair is one shock plus the failure of that configuration's main protection. That's ChatGPT's redundancy principle, now visible across all three.
4. **The clean incentive test now shows a real trade-off.** With a strong disincentive and *both* kinds of scarring switched off:
   - Generous rules cost about 1–2% of employment, and Universal ends with about 6% less employment than Conditional.
   - Deprivation still falls by roughly half, and Universal's is far lower (1.8 vs 32.5 deprivation-months per household).
   
   So under incentive-friendly assumptions, the choice becomes a genuine value trade-off rather than one side being simply right. Under the default assumptions there was no trade-off at all. Which world we're in comes down to those two measurable effects.

**Files**
- `structural_coupling_v031.py` is the model. It still needs `structural_coupling_v022.py` alongside it for the regression test, which passes. Run it with `python3 structural_coupling_v031.py`.
- `DESIGN_LOG.md` is the updated assumptions log.
- `v031_results.txt` holds all the tables.
- `v031_buffers_compound.png` shows the budget threshold and the compound shocks.
- `v031_scarcity.png` shows each intervention's effect by labour setting.

I'd freeze v0.3.1 here. v0.4 (human agency, including the different ways people respond to security that ChatGPT listed) is the natural next step.
