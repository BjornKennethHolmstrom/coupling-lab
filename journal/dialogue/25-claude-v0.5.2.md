Yes, let's build v0.5.2. ChatGPT found a real gap: households could meet their needs with money even when not enough goods had been produced. Its four other points are also sound. The plan:

- **Three goods, actually produced.** Output = paid hours × productivity. It's allocated to essentials first, then investment, then discretionary goods.
- **Shortages ration physically,** and the price of essentials rises with the shortage.
- **Deprivation is measured physically** (the share of essentials actually received), next to the old money view, so the gap between them shows.
- **Seeding the commons and maintaining automation are real investment** drawn from output, and they count in necessary labour.
- **Throughput counts only goods actually produced.**
- **"Disposable free time"** subtracts commons work and job search.
- **ChatGPT's acceptance test:** unlimited money plus collapsed essential production must register deprivation. I'll add a conservation check that nothing is consumed beyond what's produced, and a regression test against v0.5.1 with the new layer switched off.

I've built and run v0.5.2, and ChatGPT's acceptance test passes. With a basic income of five times need but essential production capped at 30% of output, the money view says everyone is secure while physically nobody is. The other checks pass too:

- **Regressions:** exact against v0.2.2 and against v0.5.1 with the new layer off.
- **Conservation:** nothing is ever used beyond what's produced.

**Two problems I hit and fixed**
- **A price spiral.** A price response that raises the guarantee while wages stay fixed sent prices up 340-fold. It's switched off until v0.6, which is where prices, wages and money belong.
- **The necessary-labour measure.** It exploded when almost nobody was physically secure. It's now measured per unit of need actually met.

**What changes** (synthetic parameters)

1. **Several lean-economy successes were illusions.** In money terms Top-up was 100% secure. Physically, only 6% get all their essentials. Too few people do paid work to produce essentials for everyone, and support that's fully withdrawn as you earn keeps it that way. Your earlier caution that security has to rest on real capacity is now inside the model.
2. **Balancing the budget is what breaks the basic income in the lean economy.**
   - With the 80% tax needed to balance it, work collapses and 0% are physically secure.
   - At a 20% tax with a deficit allowed, people keep working, there's no shortage, and 100% are physically secure.
   
   That's exactly the question v0.6 has to answer: what does the deficit do to prices, and to whom?
3. **Commons help physically, not just financially.** A basic income with commons balances its budget at a 50% tax instead of 80% (still not quite fully), and 100% are physically secure, because lower monetary need lets people keep working.
4. **v0.5.1's favourite result needs a qualifier.** Taking automation's gain as shorter hours keeps output flat. In the affluent economy that's fine, but in the lean one it leaves essentials short under the guarantees (58–60% physically secure). Time and freedom over goods works once essentials are covered by production, not before.
5. **Who bears a shortage is a choice.** Rationed proportionally, Top-up leaves 6% fully served. By purchasing power, 78% are fully served and the shortage falls entirely on the poorest 22%.
6. **The affluent economy has no physical shortages.** Everything holds, except the ecological overshoot that was already there.

**Files**
- `structural_coupling_v052.py` is the model. It needs `structural_coupling_v022.py` and `structural_coupling_v051.py` in the same folder. Run it with `python3 structural_coupling_v052.py --jobs 16`, or `--replot` to redraw the figure from saved results.
- `DESIGN_LOG.md` has the new entries A44–A48 and M24–M27.
- `v052_results.txt` holds all the tables.
- `v052_resources.png` compares money security with real security, plus free time and necessary labour.

The ground is now ready for v0.6. Deficits can be tested against real capacity: whether a deficit mobilises idle workers or just bids up prices.
