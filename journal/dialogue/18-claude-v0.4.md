ChatGPT's two technical issues are both real and cheap to fix inside v0.4:

- **Paired randomness:** each month I'll pre-draw a fixed tie-breaking value for every person, so the twin worlds always consume the same random numbers.
- **Eviction effect:** eviction's effect on losing a job will come under the "retention scarring" switch, so switching scarring off really switches it all off.

v0.4 is the big conceptual step, so I'll keep its additions explicit and switchable. With agency off it reproduces the earlier behaviour.

The legend in the first figure covers bars. I'll move it, then update the design log.

Readable now. Updating the design log.

I've built and run v0.4, the human-agency version (about 30 seconds on two cores). With agency switched off it still reproduces v0.2.2 exactly. I've also checked the syntax for your Python 3.10.

**What's new**
- People differ in preferred paid hours, in how well typical jobs fit them, in how hard paperwork is for them, and in how they respond to security.
- The response types are: search less, search better, be selective, retrain, start something, rest, or take a chosen unpaid path. They're tested under pessimistic, mixed and optimistic assumptions about how common each is.
- Choosing to be out of work is treated differently from being excluded from work.
- A **reversibility test**: 5% of people step out of paid work by choice for a year. Is the way back still open afterwards?
- Results are reported as separate outcomes, with no single score.
- ChatGPT's two fixes (random numbers that stay paired between twins, and eviction under the retention switch) are in.

I found one bug of my own during the run: with agency off, explorers never came back. It's fixed and recorded in the design log.

**What it shows** (synthetic parameters, so these are hypotheses)

1. **Under Conditional, stepping out is nearly a one-way door.**
   - Two years after a year out by choice, only 2–3% of explorers are secure and back in work or on a chosen path. Each explorer suffers about 194 deprivation-months.
   - The chain: not searching means no benefit, then savings run out, then eviction, then scarring.
   - With weak scarring, 75% find their way back, but the cost is still about 100 deprivation-months.
   - Under Universal, about 90% are back, at almost no cost.
   
   This is the pattern from your own story, now appearing as a mechanism rather than an anecdote.
2. **No configuration dominates; Universal gives the most agency and the fewest paid hours.**
   - Universal is best on every dimension except one: 79% of person-months doing what people would choose, versus 54–56% elsewhere, and the least involuntary exclusion.
   - But paid hours fall about a quarter compared with agency switched off, and transfer costs rise about eightfold.
   - The reason is that Universal's floor is a top-up. Up to the floor, working less costs nothing. That's the incentive question in its structural form, and it's now an explicit assumption in the design log.
3. **Freedom uses up the buffer.** Universal's protection against regional job loss falls from about 1 deprivation-month to about 16. Higher everyday transfers leave less room before the budget limit when a correlated shock hits. That links ChatGPT's buffer-saturation finding to agency.
4. **Structure matters more than character.** Pessimistic and optimistic assumptions about how people respond to security barely change the results. What matters is whether rules make people secure and how they shape hours and job fit. Different responses only come into play once someone is secure, which the rules decide.
5. **Paperwork friction:** 18% of eligible months go unclaimed under Conditional (7% with help with paperwork). People most sensitive to friction suffer about 13% more harm.

**Weak points to challenge**
- About 18–20% of work-months are in badly fitting jobs, in every configuration. That's a strong assumption.
- "Agency" is a structural stand-in, not people's own judgement.

**Files**
- `structural_coupling_v04.py` is the model. Run it with `python3 structural_coupling_v04.py --jobs 16`.
- `DESIGN_LOG.md` has the new assumptions, A26–A32.
- `v04_results.txt` holds all the tables.
- `v04_human_conditions.png` compares the outcomes across configurations.
- `v04_reversibility.png` shows the year-out test.

The most direct next experiment: a basic income without a top-up, so working more always pays. It would test whether the trade-off between agency and paid hours comes from the *form* of the guarantee rather than from security itself.
