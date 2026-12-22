Let's continue now with v0.7. It will be a bit more work (refactoring) I guess? Let's see if I will be more able to understand the code afterwards.

---

Yes, the most work so far, and probably the most useful. My plan:

1. **Rebuild the model as small, readable files**, one per theme (work, goods, money, commons and so on), with every invented number in one place and explained. Switches we no longer use go. The old versions stay as they are.
2. **Prove nothing changed**: the new model must reproduce v0.6.2 exactly.
3. **Test our conclusions**: vary all the invented numbers at once and see which findings survive.

I'll start with the few parts of the old code I haven't reread.

I have what I need. Now the rebuild. The core idea is that `world.py` should read as a plain list of what happens in a month, and `settings.py` should hold every invented number with its meaning.

Now the proof: a check that runs the new model side by side with v0.6.2, month by month and person by person, across societies, shocks, tax rules and automation.

Two failures, which is what checks are for. The "books" one looks like the check overlooking gifts between relatives paid from savings. I'll locate the first difference from v0.6.2.

Found it, and it's a real ordering point: someone finishing retraining should decide on work with their *new* wage. I had the steps the wrong way round.

The check is sensitive: changing one number from 0.06 to 0.0601 makes it fail. Now the conclusions, each written as a claim that can turn out false.

All twelve claims hold with the default numbers. Now the harder question: do they still hold when all 58 invented numbers vary at once, each between half and double its value?

The sandbox starts Python without the script's own folder on its path; that won't happen on your machine. I'll set the path and start it again.

v0.7 is done, and most of our conclusions hold up. The code is now about 1,100 lines in small files, one per theme, and it gives exactly the same results as v0.6.2.

**What survives when our numbers are wrong**

I varied all 61 invented numbers at once, 300 times (I said 58 earlier; it is 61), and tested twelve conclusions each time.

- **Ten held in 92–100% of the variations.** Job loss spreading through life under means-testing, and the harder way back, held practically every time.
- **Two are fragile.** A lean economy meeting nearly everyone's needs with a basic income held in only 64%. It depends largely on how people value their time against pay. So my v0.6.2 correction was too confident. The related claim, that heavy taxation destroys that security, held in 68%.

This tests our guesses, not the model's structure, so "always holds" does not mean true of the world.

**A surprise: conditions mattered more than the amount**

I changed one thing at a time and counted extra months of insecure housing, poor health or exhaustion after a job loss:

| Support | Extra months |
|---|---|
| 65% of need, with conditions | 42 |
| 95% of need, same conditions | 37 |
| 65% of need, no conditions | 14 |
| 95% of need, no conditions | 0.3 |

"No conditions" bundles several things: no job-search demands or sanctions, no savings limit, no waiting, simpler forms, and support for people on low pay too. This is tested only in the affluent economy with our usual numbers.

**Install** from the folder that contains `coupling-lab/`:

```
unzip -o v07_update.zip
cd coupling-lab && bash upgrade_to_v07.sh && rm upgrade_to_v07.sh
cd model && python3 check.py
```

The script moves the old versions to `model/archive/` and updates the README, the site links and `.gitignore`. The zip also has the design log and the site texts in both languages.

**Reading the code:** start with `model/GUIDE.md`, then the function `one_month` in `coupling/world.py`, which is the whole model on one page. `try_it.py` is there to play with. Tell me where you get stuck, and I'll make that part clearer.

I also marked v0.7 as built on the Whiteboard, so the roadmap image on the site needs a new export.

**Next:** I suggest a small v0.7.1 that finds out which of the conditions does the harm, before v0.8 brings in real data.
