I'll start v0.10, living ecology. First I'll reread the plan and how the model handles nature today.

He has already pushed v0.9.3. I'll sync to his version and read the parts nature will touch.

The economy holds steady over 60 years, and a run takes only a second or two. Now the nature module itself.

The rough run holds together, so I'm sharpening the measures before the full one: how many users are tempted to break the rules and how many do, and how often security collapses altogether.

The full run takes about 40 minutes. Meanwhile I'll write the figure.

The medians hide the story, and the labels collide. I'm redrawing it so the risks show.

That was the old picture, because the redraw hadn't finished yet.

Clear now. One label pair in panel d still collides, so I'll fix that and write the log, guide and site texts.

The figure is nearly there. I'll split the last two labels over three lines, show "–" where nature is off, and then package and test in a fresh copy.

v0.10 is ready. Nature in the model is now alive: waters, pastures, forests and soils that can be worn down and can recover. Four societies lived with it for 50 years.

**What it shows** (simulated, in the 91 of 200 versions where we take more than nature can give)

- **Limits work like insurance.** Without them, nature ends up worn down in 34% of the versions. With limits from the start, set by officials or by officials and neighbours together, that never happens. Neighbours alone: 2%.
- **They cost little.** There are about 3% fewer goods in the first ten years, and no difference after twenty.
- **Being late is what hurts people.** This is the risk that far fewer people are secure:
  - no limits: 7%
  - strict limits 25 years late: 16%
  - gentle limits 25 years late: 9%, though nature then recovers less
- **The safety net matters too.** With hardly any, nature does better, but only because people have a fifth fewer goods, and just two in three live securely. With a basic income nature also does better than under Swedish-style rules, and nearly everyone is secure.

**How it compares with real studies**

- **Fitted:** fishing pressure is about three times higher where management is weak, and fish are half as plentiful. In Nepal, letting communities run their forests cut deforestation by 37%, though poorer areas gained less.
- **Not matched:** cooperation matters much less in the model than it did among forest groups in Ethiopia.

**Keep in mind:** nature counts here only as a source of goods. Its own worth, our health, the climate and the many species are missing, so the case for limits looks weaker than it is. I read the studies partly through automatic summaries, so check the numbers before quoting them.

**Install**

```bash
cd ~/Code
unzip -o ~/Downloads/v010_update.zip
cd coupling-lab
git add model results site
git commit -m "v0.10: living nature, and which limits protect both people and nature"
git push
```

To run it yourself, use `python3 living_nature.py` in `model/` (about an hour on two cores), or add `--quick` for a few minutes. `try_it.py` now has a living-nature example too.

The whiteboard is updated. Next is v0.10.1, Leaves. A review of 400 studies found that active restoration was no faster than simply ending the damage, so that's the first thing I'd test the reward against.
