v0.8 is big, so I'll start with the part everything else depends on: removing the poverty trap by making one of our societies look like Sweden, measured against Swedish figures, and then retesting the main conclusions. Housing quality, Housing First and the Finnish trial come after that. First I'll gather the real figures.

Meanwhile I'll write the figure code.

547 combinations now match all nine figures. I'll do a small trial before the full retest.

v0.8 is done, and **our dramatic results shrink a lot once the model has to look like Sweden.** This version covers fixing the trap and retesting. Finland's basic income trial, Housing First and housing quality are still to come.

**What I did**

I built a society with Swedish-style rules: unemployment insurance, last-resort assistance and health care for all. Then I tried 7,754 combinations of our invented numbers and kept the 547 that matched nine real figures; the retest uses 200 of them. For example, 28.1% of Sweden's unemployed find work within a quarter; the model gives 27.7%. Homelessness is now 0.3%, as in Sweden.

**Extra months of trouble after a job loss** (typical value; trouble means insecure housing, poor health or exhaustion)

| Society | Months |
|---|---|
| Swedish-style rules | 2.2 (0.6 to 4.8) |
| No job-search requirement | 1.0 |
| No unemployment insurance | 3.7 |
| Stricter: ill people must search too, longer penalties | 9.7 |
| Support without conditions | 0.1 |
| Our old means-tested society | 26.5 |

**What this changes**

- **We had been comparing the guarantee with a caricature.** It still protects best, but its lead over Swedish-style rules is about 2 months, not 40.
- **The protections in the Swedish-style rules do real work**, above all not demanding job search from people who are ill.
- **There is a price we hadn't seen.** Without conditions, 71% are in work instead of 87.5%. The drop could be anything from 8 to 40 percentage points, because Swedish statistics don't show how people respond to unconditional support.
- **A job guarantee looks almost too good:** 0.2 months at little cost. In the model anyone can take and keep such a job, even when ill, so don't trust that yet.

**Weak spots:** the model has too much long-term unemployment (59%, against 36–44% in Sweden) and too few people without savings. It also has no partners' incomes, sick pay or children.

**Install** from the folder that contains `coupling-lab/`:

```
unzip -o v08_update.zip
cd coupling-lab/model && python3 check.py
cd .. && git add -A && git commit -m "v0.8: Swedish-like society matched to nine real figures, conclusions retested"
```

`try_it.py` now starts from the numbers that fit Sweden best, so it's a good place to play. The log, the site texts in both languages and the Whiteboard are updated.

**Next:** I suggest v0.8.1 on the biggest gap, how people respond to support without conditions, using the Finnish trial.

Coverage: I read the Statistics Sweden (SCB) reports as automatic summaries, so check exact figures before quoting them. The health comparison uses [Paul and Moser 2009](https://doi.org/10.1016/j.jvb.2009.01.001) (not read in full). The effect of sanctions comes from the working-paper version of [van den Berg and Vikström 2014](https://doi.org/10.1111/sjoe.12051).
