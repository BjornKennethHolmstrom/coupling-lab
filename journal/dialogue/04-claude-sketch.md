I'll write it as a single Python script with rules in Ostrom's ADICO form, three contrasting configurations, and two shock types. Then I'll run it to check the results make sense.

I've built the model and run it. It's in `structural_coupling.py` (one file, needs only numpy and matplotlib, about 2 seconds per full run). `structural_coupling.png` shows the first run.

**How it's built**
- **Households:** 4,000 of them, with different wages, savings, health and starting capacity. Each is tracked across four life domains: income, housing, health and recovery capacity. They sit in kin groups of four, and the kin groups sit in regions of 100 households.
- **Rules:** every institution is written as a rule in Ostrom's ADICO form (who, may/must, what, on what condition, or else what), and the rules actually drive the simulation. `--rules` prints them in plain language.
- **Three configurations:**
  - **Conditional:** a means-tested benefit with sanctions, eviction after 2 months of arrears, and health care tied to a job.
  - **Universal:** an unconditional income floor plus a housing allowance, and no eviction into homelessness.
  - **Family:** a minimal state floor, kin who must share any surplus, and the caring cost falling on the givers.
- **Shocks:** the same job loss each time, either to 5% of households at random or to about 40% clustered by region (so kin are hit together and local jobs dry up).
- **Measures:** how long deprivation lasts, how many domains it spreads to, recovery time, and where the burden ends up (state, kin, care, unmet need, and spillover onto households that weren't hit). There's also a rough estimate of the "reproduction number of disadvantage": how many further deprivations tend to follow one deprivation within six months.

**What the first run shows**

These numbers come from parameters I chose, so treat them as a check that the setup works, not as findings.

| | Deprivation-months per shocked household | Still stuck after 5 years | Burden lands on |
|---|---|---|---|
| Conditional, random shock | 44 | 20% | the household (unmet need) |
| Conditional, regional shock | 88 | 39% | the household |
| Universal, either shock | 1–2 | 1–2% | the state |
| Family, random shock | 1 | 1% | kin (giving money and caring) |
| Family, regional shock | 37 | 12% | kin, plus 2% of households that weren't hit |

The pattern I find most interesting: **the family buffer works well for one-off shocks and breaks down when the shock is shared**, because the givers are hit too. That's the polycrisis point appearing on its own, without being built in. With a tighter state budget (`--fiscal 0.15`), the universal buffer starts to give way under the regional shock as well.

**Known simplifications** (the first things to challenge)
- The reproduction-number estimate counts what *follows* a deprivation, not what it *caused*. With only four domains it also can't climb very high.
- Kin transfers are worked out before the state budget is rationed.
- Many parameters are invented, and the three configurations differ in several rules at once. So the run can't yet say *which* rule produces which effect.

**Running it**
- `python3 structural_coupling.py` runs everything and saves the figure.
- `--rules` prints the rule sets.
- `--fiscal 0.15` tightens the state budget.
- `--n 8000 --seeds 5` gives larger runs.
- New configurations are just new lists of rules in `make_configs()`.

The most useful next step would be a test that switches one rule at a time (for example, Conditional with only the sanctions removed). That would show which rules actually create the coupling, and it's the first real step towards "how do rules switch the patterns on and off?"
