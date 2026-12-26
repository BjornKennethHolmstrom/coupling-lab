# Predictions for v0.17.1: what is left when owners can leave?

Written on 25 December 2026, before anyone had looked at any change of rules in a society with trade.

Seen beforehand, so not predictions: how a society with rules like Sweden's lives with trade when nothing changes. The first versions fell apart, since sales abroad stayed high when prices ran away at home. How strongly trade follows demand at home was then chosen so that these societies still resemble Sweden. In them the krona, prices and interest are calm.

What is compared: the changes of v0.17 (a base of 60%, a fund with new shares, paid for by work, or also by profits, land or all four) in different worlds. *Alone*: as before. *Trade*: goods cross the border, but not money. *Owners can leave*: savers place 10% of what they can spare abroad for each point of extra interest there, and companies invest 0.7% less when owners keep 1% less than in other countries. *Easily*: three and two times as much. *Afraid*: owners want 2 points of extra return when the change begins, which fades in ten years. *All do the same*: other countries change in the same way. *Fixed krona*: as with the euro. *By resources*: taxes follow prices and demand, not a budget.

1. **Trade alone changes little**: the gain for the poorest tenth when work pays differs by less than 1.5 points from when the country is alone.
2. **When owners can leave, the fund costs more on the way**: when work pays, companies have at least 10% fewer machines in years 23 to 27 than when nothing changes, and 3 to 8% less is made. In years 41 to 50 most of it has come back.
3. **The poorest tenth still gain when work pays**, but at most half as much as when the country is alone.
4. **The base without the fund hardly notices the border**: less than 1 point of difference for the poorest tenth.
5. **A higher tax on profits becomes the worst way to pay**: at least 5% less is made in years 41 to 50 than when only work pays, and the poorest tenth lose.
6. **Land holds**: what the land tax brings in changes by less than 1 point of all pay, and land is now better for the poorest tenth than profits.
7. **The krona weakens** when the change begins: by at least 3% in the first ten years when owners can leave, and by at least 10% if they are afraid.
8. **If owners are afraid, prices rise faster**: at least 1 point more a year in the first ten years than if they are not. The poorest tenth gain nothing in those years.
9. **If all countries do the same, nearly all of the loss disappears**: the difference from trade alone is less than 1 point for the poorest tenth.
10. **A fixed krona is worse when owners are afraid**: interest has to rise, and at least 2% less is made in the first ten years than with a floating one.
11. **Easily**: the loss of machines in years 23 to 27 is at least twice as large as when owners can leave.
12. **By resources holds when owners can leave**: it falls apart in at most 2 of 24. If they are afraid, prices rise more than under a budget, by at least 1 point a year in the first ten years.
13. **The wealthiest lose less when they can leave** than when the country is alone, by at least 2 points.

# Seen before the full run

After the predictions were written, two combinations of numbers were run in all worlds to find errors, and I looked at society as a whole (what is made, machines, taxes, prices, interest and the krona), not at who gains and loses. The krona moved less than I had predicted, and companies had clearly fewer machines when profits were taxed more. So 2, 5, 7, 8, 10, 11 and 12 are weaker tests than the others. Nothing was changed.

# Changed after the first full run

In the first run half of the machines were gone after 50 years when profits were taxed and owners could leave. Still the poorest hardly noticed. The reason was a fault in the model that has been there since v0.14: pay for an hour of work stayed the same whether people had many machines or few, so the owners bore the whole loss, and in v0.17 nobody who works gained from the machines that the land tax brought. That is not how it is. In Germany workers have been found to bear about half of a tax on companies (Fuest, Peichl and Siegloch 2018). Two things were changed:

- Pay follows what each person makes with the machines there are, so that the share that goes to pay stays about the same. It does so in all worlds, also when the country is alone. This means that the results of v0.17 are tested again.
- Companies react less: 0.25% (easily: 0.5%) less investment when owners keep 1% less, instead of 0.7 and 1.4. The higher of the new values corresponds to what theory gives when money can move without any hindrance. The old values went beyond that.

Two ways of paying were added, a milder tax on low pay and a tax on estates, to test v0.17 again.

**Prediction 14:** when owners can leave easily, the poorest tenth do worse when profits are taxed more than when only work pays.

**Prediction 15:** when the country is alone, the land tax looks better for the poorest tenth than in v0.17, by at least 2 points compared with when work pays, but they still do worse than when work pays.

# What happened (added afterwards)

Four right, six half right and five wrong. Medians of 24 combinations, from the second full run. Most of the errors go the same way: I expected owners who can leave to matter more than they do here.

1. **Right.** Trade alone: the gain for the poorest tenth differs by 0.1 points.
2. **Wrong.** When work pays, companies have 3% fewer machines in years 23 to 27, not 10. 5% less is made, against 3% when the country is alone. Little of it has come back after 50 years. (In the first run, with stronger reactions, it was 12% fewer machines and 7% less made.)
3. **Half right.** The poorest tenth still gain (2.3% against 2.6), but much more than half is left.
4. **Right.** Without the fund the poorest tenth gain as much whether owners can leave or not (0.3 points of difference).
5. **Wrong.** With a higher tax on profits 8% less is made in years 41 to 50, against 6% when only work pays, and the poorest tenth still gain 3%.
6. **Half right.** The land tax brings in as much as before (10.9% of all pay against 10.5). But profits are better for the poorest than land.
7. **Wrong.** The krona hardly moves: 0.1% weaker in the first ten years, and 1.6% if owners are afraid.
8. **Wrong.** If they are afraid, prices rise by 0.2 to 0.3 points more a year, and the poorest gain in those years, too.
9. **Right.** If all countries do the same, the poorest tenth do as with trade alone (2.1% against 2.0).
10. **Half right.** With a fixed krona and owners who are afraid 2.6% less is made in the first ten years, against 1.7 with a floating one. The difference is 1 point and not 2.
11. **Right.** Easily: 7% fewer machines in years 23 to 27, against 3%.
12. **Half right.** By resources holds in all 24. But if owners are afraid, prices rise no more than under a budget.
13. **Half right.** The wealthiest tenth lose 2 points less when they can leave and work pays, and 10 points less when profits are taxed and it is easy. But the first of these differs so much between combinations (-6 to +8) that it says little.
14. **Wrong.** When owners can leave easily, the poorest tenth do 1 point better when profits are taxed more, not worse.
15. **Half right.** The poorest tenth still do worse with the land tax than when work pays. But it does not look better than in v0.17: 7.2 points worse, against 6.7.
