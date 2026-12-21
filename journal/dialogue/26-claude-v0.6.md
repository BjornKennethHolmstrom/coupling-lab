I'll build v0.6 and do the self-review again. This one needs extra care: monetary models fail quietly, by mixing nominal and real units. Alongside the usual regression test, I'll add two checks:

- **A price-neutrality test:** doubling every nominal value at the start must leave every real outcome *exactly* unchanged.
- **A stock-flow consistency check:** household and firm money must change exactly by the government's deficit.

The design:

- **Money and prices.** A price level and nominal wages, with inflation driven by demand relative to output plus cost pressure from shortages. Expectations adapt, wages follow prices with a lag, and savers spend some of their wealth.
- **Hiring follows demand.** Jobs expand when demand exceeds output and contract when it falls short, so a deficit can mobilise idle workers, or just raise prices if there are none.
- **Four fiscal regimes:**
  - **balanced budget:** taxes rise when there's a deficit;
  - **countercyclical:** a fixed tax, with deficits allowed in downturns;
  - **functional finance (MMT-inspired):** taxes respond to inflation, not to the deficit;
  - **functional finance plus a job guarantee:** a public job at a living wage for anyone who wants one, producing public essentials.
- **Two macro shocks:** a demand slump (people suddenly save more for a year), and a supply shock (essential production capacity falls by a quarter for a year).

I've finished v0.6, which adds money: prices, nominal wages, inflation, fiscal regimes, a job guarantee, and a demand slump and a supply shock. All five checks pass: both regression tests against earlier versions, price neutrality (doubling every starting money value changes no real outcome), stock-flow consistency (money changes only through the government deficit) and goods conservation.

**What it shows**
- **The lean economy can't pay for guarantees, whatever the fiscal rule.** It doesn't produce enough to cover Top-up or Basic income. Every regime ends in hyperinflation: prices roughly double each year, which is the ceiling I built in. Nobody stays physically secure. Money can't create goods that aren't there.
- **The job guarantee is the clearest improvement.** It lifts Conditional from 89% to 99% physically secure in both economies and leaves nobody seeking work with no job at all. It also halves the security loss in a slump: 3.0 → 1.5 points in the affluent economy and 1.4 → 0.2 in the lean one. Its own output partly pays for itself, so the deficit it needs stays modest.
- **The supply shock hits every regime about equally**, costing 19–20 points of security. No fiscal rule fixes a lack of goods. The demand slump is different: there the regime matters.
- **Functional finance makes things worse for affluent Basic income** (6% inflation per year, peaks of 28–31% in shocks). Part of that comes from how I tuned the rule rather than from the idea itself, and the design log says so.

**What changed during tuning**
- I weakened the supply shock at first: it barely bound. It now caps private essential production at 75% of its pre-shock level for 12 months.
- The functional-finance tax rule now responds mainly to the demand gap, with inflation as a second signal. The first version reacted only to inflation and overshot.

**Limits:** no interest, credit, private investment or imports, and the price mechanism is simple. The design log covers these as assumptions A49–A55 and checks M28–M29, plus the six bugs found along the way.

**To run:** put `structural_coupling_v022.py` and `structural_coupling_v052.py` in the same folder, then:

```
python3 structural_coupling_v06.py --jobs 16
```

`--quick` gives a fast test, and `--replot` redraws the figure from the cache.

Files:
- structural_coupling_v06.py
- DESIGN_LOG.md
- v06_results.txt
- v06_money.png

A natural next step would be v0.6.1: send job-guarantee work into the commons, which links the v0.5 and v0.6 layers.
