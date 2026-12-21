I'll build v0.5.1 and do the reviewer's job myself. That means more explicit verification than usual: two regression tests (against v0.2.2, and against v0.5 with the new mechanisms switched off), plus a check that the automation gains are fully accounted for.

What v0.5.1 adds, kept bounded:

- **Production and prices:** a price for essentials, with labour productivity that automation raises gradually (+50% over ten years).
- **Who gets the automation gain.** Five scenarios: owners (concentrated, saved more, so demand and jobs fall), higher wages, lower prices, a public dividend, or shorter working hours.
- **Ecological accounting:** material throughput from market essentials, commons (low-intensity) and discretionary consumption, against a ceiling. Overshoot depletes resources and raises the price of essentials, so ecological limits feed back into deprivation. Automation is tested with "rebound" (throughput grows with output) and "efficient" (partly decoupled).
- **Necessary labour now uses actual productivity,** so automation shows up in it.

The regression against v0.5 is exact (zero difference) with automation and ecology switched off. Now the experiments, report and figures.

The legend in the "materially secure" panel covers bars. I'll move it, and while I'm at it I'll save results to a cache file, so figures can be redrawn without rerunning the simulations (`--replot`).

I've built and run v0.5.1. It takes about 3 minutes on two cores here, so about a minute with `--jobs 16`.

**Checks in place of ChatGPT's review.** All three pass:
- reproduces v0.2.2 exactly;
- reproduces v0.5 exactly with automation and ecology switched off;
- the cash paid out from automation equals the gain it generates, to rounding error.

**What v0.5.1 adds**
- **Automation:** productivity rises by half over ten years.
- **Five ways the gain can go:** to owners (the top 10%, who save much of it, so demand and jobs fall), to wages, into lower prices, as a public dividend, or as shorter working hours.
- **Ecological accounting:** a throughput ceiling. Going over it depletes resources and raises the price of essentials.

**What it shows** (lean economy; synthetic parameters)

1. **Necessary labour falls about 20% whoever gets the gain.** What people actually experience depends on the distribution.
2. **To owners:** the top-10% income share doubles (15% → 29%). Under Conditional, more people are out of work (16% → 19%), because owners' saving shrinks demand. Security and agency don't improve.
3. **To wages:** the guarantees become self-financing (Top-up at a 17% tax, Basic income at 58%), and paid work rises. But consumption grows past the ecological ceiling (Conditional: 72% of months over it), and depletion raises the price of essentials 5–17% by year ten. The ecology takes back part of the gain.
4. **Into prices:** the guarantees become nearly self-financing, because monetary need falls. Under Conditional, it overshoots the ceiling about as much as the wages route.
5. **As a dividend:** this helps Conditional slightly but doesn't finance the guarantees. The dividend isn't part of the earnings tax base, and it reduces paid work.
6. **As shorter hours:** the only route that stays under the ecological ceiling in every configuration.
   - Free time in Conditional doubles (15% → 32%).
   - The commons grow, from 9% to 15% of basic need.
   - The guarantees come close to financing themselves (deficits of 0.017 and −0.002 per household-month).
   
   It closes v0.5's loop: time freed by automation keeps the commons alive. If automation is "efficient" (less material use per unit of output), the other routes also stay under the ceiling in the lean economy.
7. **The affluent economy overshoots the ceiling even without automation.** Essentials prices rise 67–156% in ten years, and every route makes it worse, hours least.

**Limits to keep in mind**
- That affluent overshoot partly reflects where I set the ceiling (relative to the lean economy), and the strength of the price feedback is invented.
- Profits and dividends escape the earnings tax.
- There's one price index.
- The link from demand to jobs is crude.

An external review is still worth having when ChatGPT is available again.

**Files**
- `structural_coupling_v051.py` is the model. It needs `structural_coupling_v022.py` and `structural_coupling_v05.py` in the same folder. Run it with `python3 structural_coupling_v051.py --jobs 16`. `--replot` redraws the figure from the saved results without rerunning the simulations.
- `DESIGN_LOG.md` has the new entries A40–A43, M22 and M23.
- `v051_results.txt` holds all the tables.
- `v051_automation.png` shows the six scenarios side by side.

Next on the roadmap is v0.6, monetary regimes, where MMT can be tested properly against the production and price side now in place.
