I agree with almost all of ChatGPT's comments, and its version path makes sense. Some reactions, then a concrete plan for v0.2.1.

**Where ChatGPT moves things forward**

- **Rapid rehousing** is the most important new finding. Which rule matters most depends on where a shock starts. That makes "local, broad or complementary protection" a good addition to the library of recurring patterns.
- **Absolute conditions versus resilience** is an essential distinction, and it's cheap to add: the undisturbed twin already holds the absolute levels.
- **Its two corrections to my reading of your story are right.** Friction with paperwork comes from the meeting of a person, a procedure and the support available, not from the person alone. That fits ADICO well: each rule can carry its own burden. And meaning and recovery feeding each other, rather than security coming first and meaning after, is a better description.
- **Separating voluntary job-search support from mandatory compliance** is a sharp move. It tests whether the legitimate aim of conditionality actually requires conditionality.

**Where I'd add or adjust**

1. **Make the housing allowance pay rent directly.** Right now it works as an unconditional cash top-up capped at the rent. To tell whether the success comes from securing housing or just from unconditional money, pay it straight to the landlord: it only covers rent and arrears, and the rest of the household's shortfall stays unmet.
2. **Standardise shocks in two ways, because they answer different questions.**
   - **Event shocks** (job loss, eviction, illness, bereavement) are realistic. They measure whether an institution stops the event from becoming deprivation at all, *plus* how far it spreads.
   - **Threshold shocks** push the entry domain just below its deprivation threshold. Every matrix row then means the same thing: what follows from one life domain falling into deprivation. That measures how tightly the domains are linked, and it's the clean version of the "reproduction number" I first wanted.
   
   The difference between the two is itself informative: it shows how much of a configuration's protection comes from preventing deprivation, and how much from stopping it spreading.
3. **Use paired statistics.** Every configuration uses the same people and the same random numbers, so comparisons can use paired differences with confidence intervals. Ten seeds instead of three only costs about 30 seconds.
4. **Keep "opportunity generation" in v0.3 as an explicitly varied scenario,** run under pessimistic, neutral and optimistic assumptions. It's the mechanism where our hopes would most easily slip in as assumptions. A result that holds under the pessimistic version is worth much more.
5. **Keep a running log of design decisions.** Three AIs are now reviewing and extending the model. A short versioned list of assumptions, with what each one was chosen to represent and what would falsify it, keeps the shared object stable. ChatGPT's own sanctions mislabel shows why that matters.

**Proposed v0.2.1** (measurement only, no new social mechanisms)

- Absolute levels next to every twin-run effect.
- Event shocks and threshold shocks both reported, as two matrices for each configuration.
- Rule isolation for all four starting points, with rapid rehousing and a rent-paid-to-landlord housing allowance added.
- 10 seeds with paired confidence intervals.
- Spillovers kept signed, so they can show up as harmful or beneficial.
- Sensitivity to the starting state, such as savings levels.
- A `DESIGN_LOG.md` listing the assumptions.

Should I build it?
