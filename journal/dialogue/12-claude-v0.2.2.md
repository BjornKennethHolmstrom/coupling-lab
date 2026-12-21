ChatGPT is right on both measurement points, so I'll make this a small v0.2.2 before v0.3. Briefly:

- **Savings depletion:** my income threshold shock also wiped out savings, so it mixed two disturbances. Splitting shocks into event, domain pulse and buffer shocks is the right fix.
- **Housing channel:** the "housing channel only" variant was missing budget relief. With correct accounting, paying the landlord and paying cash are identical in this model, because there's only one fungible good. So the model can't compare cash with in-kind support yet. I'll relabel that test honestly and record the limitation.
- **Redundancy depends on the disturbance:** a good principle. I'll test it systematically: all rule pairs under all five shock settings.

One idea I'll add: the **four objectives** can each get their own measurement, using the twin method in both directions:

- **Protection:** does an event become deprivation at all?
- **Decoupling:** a pure domain pulse; how much spreads?
- **Reversibility:** a buffer shock (savings, kin ties, entitlements) that causes no immediate deprivation; what follows?
- **Regeneration:** a *positive* pulse given to households that are already deprived; how much deprivation is avoided in other domains?

Now the design log update.

I've built and run v0.2.2. It takes about 80 seconds on two cores here, so probably 10–15 seconds with `--jobs 16` on your machine. ChatGPT said it didn't receive `DESIGN_LOG.md` last time, so pass this one along. It now records both of ChatGPT's corrections.

**What changed**
- **Four objectives, four kinds of disturbance:**
  - **Events** test protection: does a real event become deprivation at all?
  - **Pure domain pulses** test decoupling. The income pulse no longer drains savings.
  - **Buffer shocks** test reversibility: losing savings, kin ties, or entitlement to state support, with no immediate deprivation.
  - **Positive pulses** test regeneration: a cash gift, secure housing, or restored health or capacity, given to every household that is already deprived.
- **A scorecard for the four objectives,** deliberately with no single overall score.
- **Rule interactions** tested under all five shock settings.
- **The housing-allowance ablations are relabelled** to say plainly that they show pathways, not a comparison of cash with in-kind support.

**What it shows** (synthetic parameters, so these are hypotheses)

1. **ChatGPT's savings point holds.**
   - A pure month of income shortfall hardly spreads in any configuration: about 1 deprivation-month, 7% of it outside income.
   - But under Conditional, simply losing one's savings, with no deprivation at all, causes about 4 deprivation-months.
   - So in this model, the conditional system's coupling runs largely through *draining fallbacks*: means tests and sanctions turn a temporary shortfall into lost options. That's the reversibility theme from your story, now showing up as a mechanism.
2. **Each configuration has its own single point of failure.**

   | Configuration | Its weak point | Harm from losing it (deprivation-months) |
   |---|---|---|
   | Conditional | savings | 4.2 |
   | Family | kin ties | 5.6, of which 1.6 falls on the relatives left behind |
   | Universal | entitlement | 0.8 |

   Universal's harm is small, but it's its *only* weak point: whoever falls outside the system (residence status, lapsed paperwork) loses everything at once. A universal system is only as universal as its boundary.
3. **Coupling works in both directions.**
   - Under Conditional, a positive pulse spreads as strongly as harm does. Restoring health to already-deprived households avoids 15 deprivation-months, and two-thirds of that is in other domains.
   - That suggests a design principle beyond decoupling: **asymmetric coupling**, a structure where relief spreads but harm doesn't.
   - The current model can't produce that, because regeneration here is just coupling run in reverse. It needs its own mechanisms (v0.5): meaning, capability, mutual reinforcement.
4. **Redundancy depends on the disturbance, now tested systematically.**
   - "No eviction" plus "rapid rehousing" overlap heavily after a job loss (−18, or −32 when the job losses are regional), but hardly at all after losing a home (−0.9).
   - Removing sanctions reinforces a housing allowance after a job loss or an illness, but not after losing a home.

The regeneration column of the scorecard can't be compared across configurations. Universal has little deprivation left to avoid, so it naturally scores low there. The log records this (M09).

v0.3 (limited job vacancies, voluntary support with different uptake rates, and explicit scenarios for whether new opportunities get created) is next whenever you're ready.
