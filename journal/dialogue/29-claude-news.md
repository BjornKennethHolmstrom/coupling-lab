Speaking of coupling, I just watched Swedish news and researcher found noise pollution coupled to diabetes

---

That sounds like the Swedish-Danish study that TV4 has just covered, with researchers from Karolinska Institutet. It's a lovely real-world example of a coupling: the street outside your home reaching into your metabolism.

The study tracked about 142,000 people for some 20 years. Type 2 diabetes risk was about 6% higher per 10 decibels of road noise and 4% higher for rail. That is small for one person, but noise reaches a lot of people. Disturbed sleep and activation of the body are one possible route. The link was clear in people with overweight or obesity, but didn't show up at normal weight.

It's an observational study, so it can't prove that noise causes diabetes. Still, it fits earlier work: a 2024 meta-analysis put road noise at about 7% per 10 decibels.

What strikes me is that our model lacks this door. In it, housing harms health only when you fall behind on rent or get evicted. A home that is secure but noisy, damp or crowded counts as perfectly fine. If cheaper homes tend to be the noisier ones, you get a slow loop: low income → noisier home → worse sleep → worse health → less capacity to earn. Nobody in it ever has a visible crisis, so a safety net built to respond to crises would miss it.

The weight finding looks like coupling too: the same noise seems to matter more where the body is already under strain.

I'd put "housing quality" on the list for v0.8, when we ground the model in real data, because here there are actual measured effect sizes to use. Want me to add it to the design log's plan, and to the Whiteboard?

---

Yes, let's add that to the design log plan and uppdaterad the whiteboard

---

Both are updated.

**Whiteboard:** [Coupling Lab roadmap](https://claude.ai/artifact/373GCDdevWFMr9VCsYTEjq) has a new strip at the bottom left showing the loop to test in v0.8: low income → noisy, damp or crowded home → worse sleep → worse health → less capacity to earn, and back again. The v0.8 block mentions housing quality too. I also moved v0.6.2 to "Built so far", since it's done.

**Design log:** v0.8 now has its own entry under Planned. It covers the gap in the model, the loop as a hypothesis, the noise study as a starting point, what evidence we still need and what would count against the idea. Replace `model/DESIGN_LOG.md` with the DESIGN_LOG.md I just sent.

Reading more about the study turned up two cautions, both in the log:
- **The road noise link is weaker in one check.** Counting only register-identified cases, it fell from about 6% to 3% per 10 decibels.
- **I've only read a news summary.** We should check the paper itself before using its numbers.

The key open question for the model is whether cheaper homes in Sweden really are noisier, damper or more crowded, and by how much. Without that, the loop doesn't close.

The roadmap picture on your website is now out of date. To refresh it, export the board (Share › Export) and save it over `site/static/images/coupling-lab-roadmap.png`.
