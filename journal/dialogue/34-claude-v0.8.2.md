v0.8.2 as planned, then: Housing First, and the slow loop from poor homes to poor health. Evidence first. For the model, the key questions are whether poorer homes in Sweden really go with lower incomes, and how much a bad home matters.

Numbers for both parts are in. One more look for what poor homes do to health and sleep, then I build.

Evidence is enough now. Let me look at the money code and speed, then build.

Meanwhile, the report and figure code.

207 combinations fit all the evidence. Now the twenty-year runs.

`--quick` and `--keep-numbers` need a file I'd left out of the package, so I'm fixing that. One explanation in the texts also went further than the numbers do.

v0.8.2 is done, and it went against two of our expectations.

- **Housing First works, for homes.** In real trials 75 of 100 people had a stable home after two years, against 37 with ordinary services ([Baxter et al. 2019](https://doi.org/10.1136/jech-2018-210981), via PubMed). The model gives 80 and 39, and homelessness more than halves.
- **We had overestimated how much a home heals.** The model promised about seven times more health improvement than the trials found. I lowered the harm we had tied to homelessness itself; the model is still a little optimistic.
- **The slow loop is real but small.** Poor homes account for roughly one in twenty of those who are unwell, and they hardly push anyone back into low income. Sick pay is probably why, but I haven't tested that.
- **Support that reacts to crises misses less than we thought.** Only 17% of those made unwell by a poor home had gone a year without a visible crisis.
- **The biggest health gains weren't about housing.** Keeping your support for a year after getting well did about seven times more than making all poor homes good.

**Limits:** the size of the harm rests on British data on adults' mental health, and I read that study through an automatic summary. The Swedish housing figures come from Eurostat via another site. Costs aren't counted. Children in crowded or damp homes aren't included either, and that could make the loop much larger across generations, so I've noted it for v0.9 Care.

All checks pass, and the zip has the model, results, log and site texts in both languages. The whiteboard is updated too. To run it from `model/`:

```
python3 housing.py --quick          # about a minute
python3 housing.py --keep-numbers   # full run, no new search
```

Commit message: `v0.8.2: Housing First and housing quality, tested against trials`

v0.8.3 is next, with the deeper questions: what being judged does to people, who decides what counts, and what people on their own path give back.
