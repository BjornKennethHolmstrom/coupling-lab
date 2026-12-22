I'll build v0.6.2 with the three parts from the roadmap: commons work that needs materials, a smooth shortfall measure everywhere, and interest on public debt. First I'm re-reading the v0.6.1 code these touch.

Every check passes, and the pattern is clear. The correction depends on how strongly people cut their hours when taxed, so I'm adding a sensitivity test for that, then the figure and the full run.

v0.6.2 is done and all six checks pass. It also overturns two things I told you earlier, and both are on your website.

**What I had wrong**
- **"A lean economy can't carry a basic income" (v0.6) was wrong.** All those runs started at an 80% tax, and the tax rule then pushed it as high as 95%, until people stopped working. At fixed taxes of 0–40%, 96–97% of people are secure. Prices still race at every tax level, and I haven't found a way around that.
- **"Commons work is the only thing that helps there" (v0.6.1) was wrong too.** It held only with that extreme tax and with commons work that needs no materials.

**What's new**
- **Commons still pay when they need materials.** Under means-tested support, job-guarantee workers still build about 1.7–1.8 times as much commons as when they produce essentials. Inflation is about 0.4–1 point a year higher.
- **Interest on public debt is manageable if taxes respond.** It then costs about 1–2% of output. With a fixed tax near zero it feeds itself: in the lean economy, inflation goes from about 9% to 56% a year.
- **The shape of the guarantee matters.** In the lean economy, a top-up guarantee collapses from about 30% tax, because extra work barely pays.
- **Shortages are now measured by depth,** including for the worst-off tenth, not only as secure or not.

**How far to trust the correction:** it depends on how people respond to taxes. If they value their free time strongly, only 73% are secure at a 20% tax and 43% at 40%. Inflation near 100% a year is the model's built-in ceiling, not a measured rate.

**To install:** run this in the `coupling-lab` folder, with v062-update.zip there:

```
unzip -o v062-update.zip
sed -i 's/structural_coupling_v061/structural_coupling_v062/g' README.md site/src/routes/model/*.svelte
```

This adds the model, results and design log. It also replaces `explorations.js` and `journal.js`, so any wording you've edited in those two will be overwritten. Both languages get a v0.6.2 entry, visible corrections on the two older findings, and a journal entry about the mistake.

To run the model yourself: `python3 structural_coupling_v062.py --jobs 16` in `model/`.

This is a good argument for v0.7 next: testing systematically which invented numbers our conclusions rest on. I'd start with how people respond to taxes.
