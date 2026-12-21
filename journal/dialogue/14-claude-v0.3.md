I'll build v0.3 as a new file. v0.2.2 stays frozen as the measurement baseline. The core design:

- **Vacancies per region**, filled through a standard matching function. With unlimited vacancies, everyone finds work at their own rate, which reproduces v0.2.2 exactly. When jobs are scarce, one person's better search takes a share from others.
- **Five labour settings:**
  - **unlimited:** the regression test against v0.2.2.
  - **limited:** jobs destroyed by a regional shock never come back.
  - **recovering:** destroyed jobs return gradually. This doubles as the *pessimistic* job-creation scenario.
  - **creation, neutral** and **creation, optimistic:** materially secure, capable people out of work start new activities.
- **Employment support separated from financial entitlement** (ChatGPT's safeguard):
  - Compulsory activation applies only to people actually receiving the benefit.
  - Voluntary support is its own service, with an uptake rate and a cost.
- **For each intervention, under each setting: does it create employment, redistribute it, or protect people without creating jobs?** The displacement share answers this: of the jobs the shocked households gain, how many are taken from others?

Now the design log.

I've built and run v0.3 (about 55 seconds on two cores). **The regression test passes:** with unlimited vacancies, v0.3 reproduces v0.2.2 exactly, so every difference comes from the new mechanisms.

My first displacement test was badly designed: it treated all shocked households, who mostly compete with each other, so it showed no displacement. I replaced it with the half-and-half design used in randomised field studies. That correction and the other new assumptions are recorded in the updated `DESIGN_LOG.md`.

**What v0.3 shows** (synthetic parameters, so these are hypotheses)

1. **Whether support creates jobs or redistributes them depends on the labour market.** The displacement share is how many jobs others lose for every job gained by the people who get support:
   - **Plenty of vacancies:** 0%. Support fills jobs that would otherwise stay open.
   - **Jobs permanently gone:** about 100%. Support only changes *who* gets the few jobs left.
   - **Jobs recovering:** 40–50%.
   
   The opportunity-creation scenarios barely change this. That matches the general finding of randomised displacement studies: job-search help redistributes most in weak labour markets.
2. **When the jobs are gone, only income protection helps.** In the limited setting, no intervention noticeably raises employment, but the housing allowance and the 95% benefit still cut deprivation by 33–40%. There's a further twist: Universal itself breaks down there (153 deprivation-months), because 40% permanent unemployment exceeds the state budget. That's macro-level coupling: the buffer itself gets overwhelmed.
3. **The incentive argument, tested fairly.** I added a work-disincentive effect of benefits and a "scarring" parameter: how much deprivation itself damages a person's job prospects.
   - Generous support still raises employment in every scenario except the extreme corner: maximum disincentive with no scarring.
   - In that corner a real trade-off appears. The 60% floor costs about 1% of employment but cuts deprivation by about 8 deprivation-months per household. Universal ends with slightly less employment than Conditional (48.8 vs 50.4 employment-months per household) but far less deprivation (1.8 vs 37.8).
   - So the long-running debate comes down to two numbers that can be measured empirically: how much benefits reduce job search, and how much deprivation scars job prospects. The incentive side is still under-modelled: there are no reservation wages, no choice of hours, and no tax financing. I've noted it in the log as the next fairness gap to close.
4. **The scarring default is probably too strong.** Under Conditional, unemployment stays around 25% long after jobs have returned, and it's 7.6% even without any shock (Universal: 2.1%). It's now a scenario parameter and flagged in the log.
5. **Compulsory activation helps the most capable more.** Among the shocked, it reduces deprivation by 6.4 months for the highest-capacity third but only 1.5 for the lowest third: those best able to comply gain most. Voluntary support and the floor help the lowest third slightly more than the highest.

**Files**
- `structural_coupling_v03.py` is the model. It needs `structural_coupling_v022.py` in the same folder for the regression test. Run it with `python3 structural_coupling_v03.py`, adding `--jobs 16` on your machine to use more cores.
- `v03_results.txt` holds all the tables.
- `v03_scarcity.png` shows each intervention's effect on deprivation and employment.
- `v03_unemployment.png` shows unemployment over time in each labour setting.

There are two natural next steps. One is v0.4 (people's diversity and agency). The other is to first give the incentive side a proper structural representation and test compound shocks, so the model treats both sides of the welfare debate equally well before adding human diversity on top. I'd lean towards the second.
