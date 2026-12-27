# Predictions for v0.20, written before the full run (27 December 2026)

I had seen a rough look at 8 of the 96 combinations, so these are not blind guesses. After it I
changed one thing: a noisy, damp or crowded home no longer counts as trouble with the home, since
that is common (30% of people) and says little about setbacks. Only homelessness does. The formulas
in `measure_coupling.py` were first tested on made-up tables where the answer is known.

"Spread" is months of trouble in other areas for each month in the area where it began. "Total" is
all extra months of trouble, for each person, in five years.

**Where trouble spreads**

1. Losing the home gives the largest total in all ten societies, and a care need spreads the least.
2. The loops are weakest with a full basic income and strongest with hardly any safety net. They are
   below 1 everywhere, so trouble dies out by itself.
3. There are two ways to protect. The job guarantee makes the first trouble after a lost job short, at
   most a third of that in the Swedish-like society, but each month of it spreads more. The full basic
   income does not make it shorter, but takes away most of the spread.
4. Housing First makes homelessness shorter, by about a third, without making each month spread less.
5. Hearts to carers change no spread by more than 0.1, except for a bill.
6. Without sick pay, illness spreads about twice as much as in the Swedish-like society.

**Who carries it, and for how long**

7. Those with little money in the bank get at least 15% more trouble from a lost job than the average,
   in all societies but the full basic income.
8. Others than those it happened to carry little: less than 15% of the total either way. When someone
   loses a job, others get a little less trouble in most societies, since someone else gets a job.
9. Half of the trouble after an illness is over within a year everywhere except where there is no sick
   pay or hardly any safety net.

**Does the measure hold?**

10. Two setbacks at once are worse than the sum of each alone for a lost job with an illness (at least
    10% worse in most societies), but not for an illness with a care need.
11. From the table alone one can tell what happens if one area is kept out of it: on average within 10%
    for the home and within 15% for health, when the setback begins somewhere else than at home. For a
    lost home it says far too much trouble when health is kept out.

**Can one see it without an experiment?**

12. Interviews once a year give about the right spread in the Swedish-like society (within 0.2 on average)
    but too much where there is hardly any safety net, since the same people are hit again and again.
13. A register for every month does worse than the interviews, although it holds more information.
14. Neither gets the ranking of the ten societies right for all five beginnings.

## How it went (90 combinations; 6 left out, where somewhere nobody was doing well enough to be hit)

Nine right, two half right, three wrong.

1. **Right.** Losing the home gives 19 to 39 months in all. A care need spreads at most 0.08.
2. **Right.** 0.09 with a full basic income, 0.69 with hardly any safety net.
3. **Right.** The job guarantee: 1.5 months without work instead of 7.7, but each spreads 1.14 instead
   of 0.52. The full basic income: 8.3 months, and each spreads 0.02.
4. **Right.** 8.1 months instead of 12.2, and each spreads as much as before (1.35 against 1.27).
5. **Right.** At most 0.03.
6. **Right.** 0.70 against 0.34.
7. **Wrong**, for one of nine: 13% more where there is hardly any safety net. In the others 16 to 33%.
8. **Wrong.** Others get neither more nor less when someone loses a job, in most societies. And with a
   full basic income others gain a lot when someone leaves work to care for a relative.
9. **Half right.** Also without sick pay half is over within a year, after 11 months.
10. **Right.** At least 12% worse in nine of ten societies, and nothing extra for illness and care.
11. **Half right.** For the home within 4%, except for a bill, where it is a quarter off. For health it
    is 13% off for a lost job and more than half off for a bill. For a lost home it is twice as much
    as it should be, as I had said.
12. **Right.** 0.15 off on average in the Swedish-like society, and 0.22 too much with hardly any
    safety net.
13. **Wrong.** At first the register looked worse. But I had compared two years in the register with
    five years in the right answer. For the same two years it is better than the interviews for a
    lost job (0.07 off), and it puts the ten societies in nearly the right order.
14. **Right.** The register does it for a lost job (0.99, where 1 is the same order), not for the rest.
