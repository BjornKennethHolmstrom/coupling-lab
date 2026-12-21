I'll build v0.2 as a new file and keep v0.1 as it is. It will add:

- one-rule-at-a-time switches, plus tests of how pairs of rules interact
- a twin-run causal matrix
- shocks that start in each of the four domains
- a parameter for the activation effect, the legitimate aim of conditionality

I've built and run v0.2 (about 10 seconds for everything). v0.1 is unchanged.

**What's new in v0.2**
- **Twin runs.** Each world is copied after a settling-in period, and only one copy is disturbed. Both copies draw the same random numbers, so every difference between them is caused by the disturbance.
- **Shocks can start in any domain:** job loss, losing a tenancy, illness, or a capacity shock such as bereavement or burnout. Ill health, low capacity or eviction can now also cost someone their job, so a shock can travel back into income.
- **Rules are switches,** so the experiments can flip one at a time and also test pairs.
- **Conditionality's stated purpose is a parameter:** an "activation boost" raises the chance of finding a job for people who comply with job-search requirements.
- Kin transfers now happen after the state budget is rationed (a v0.1 simplification fixed).

**What it shows** (still synthetic parameters, so these are hypotheses, not findings)

1. **The same shock spreads very differently** (`v02_causal_matrix.png`).
   - Under Conditional, a job loss causes about 47 extra deprivation-months per household over five years, and three quarters of that lands outside income.
   - Under Universal, shocks mostly stay in the domain where they start: 96% of a health shock stays in health.
   - Under Family, the shocked household suffers little itself, but the "others" column shows the harm moving to kin. Almost as many deprivation-months land on relatives who weren't hit as on the household that was. That's burden displacement, now measured as cause and effect rather than inferred.
2. **The housing allowance is the biggest single lever** (71% less deprivation), more than raising the benefit to 95% of need. In the model, it's the one support that still reaches people who are sanctioned or fail the savings test, and it cuts the link from rent arrears to eviction.
3. **My earlier caveat only partly holds up.** When the shock starts with illness instead of job loss, the same income and housing rules still come out on top. But universal health care looks weak only because the model's health care just speeds up recovery. There are no medical bills or medical debt, so the test is inconclusive.
4. **Rules don't simply add up.** Removing sanctions *together with* a housing allowance does about 14 deprivation-months better than the sum of each alone. Dropping the savings test plus adding a housing allowance does about 11 worse, because the two overlap. Designs have to be judged as whole configurations.
5. **The legitimate purpose of conditionality, tested.** If complying with job-search requirements raises the chance of finding work by 50%, the conditional system matches simply dropping the requirement (79 vs 79 deprivation-months) at about a ninth of the extra state cost (1.6 vs 13.9). So that disagreement comes down to one empirical number, plus a question the model can't answer yet: in a regional crisis with few vacancies, one person's activation mostly takes a job from someone else. The model has no competition for jobs, so it overstates that benefit.

**Files and how to run them**
- `structural_coupling_v02.py` is the model. Run it with `python3 structural_coupling_v02.py`. Add `--quick` for a smaller, faster run, or `--rules` to print every rule in plain language.
- `v02_results.txt` holds all the tables.
- `v02_causal_matrix.png` and `v02_rule_isolation.png` are the two figures.

Point 5 suggests the next priority: before the person-level layer, add competition for a limited number of jobs. Many of the most contested policy questions depend on it. After that comes the person-level layer: friction with paperwork, how well the available jobs fit the person, different responses to security, and whether a way back is still open.
