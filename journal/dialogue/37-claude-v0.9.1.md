I'll read the framework files first, then pick what looks most worth testing.

The evidence is useful, and sobering in places: in Japan very few saved credits were ever used, and in St. Gallen volunteers gave about 45 minutes a week. Now building it into the model.

I read the parts of the frameworks that deal with Hearts and Leaves, and built and tested Hearts as v0.9.1. In the model Hearts help, but less than one would hope. The most promising version isn't the one in the drafts.

**What the model says**

- **Helpers are missing, not Hearts.** With 48 minutes' worth a week handed to every adult, only 23 are used.
- **Public care reaches those who carry most.** For about the same money, those who help a relative much get 7.1 hours of relief a week from more elder care, against 1.5 from Hearts to everyone. Parents gain more from Hearts, and the two work well together.
- **30% of a basic income in Hearts works mostly like a cut.** 96.4% have their basic needs securely met, against 99.6% all in money and 95.6% if the 30% is simply removed. Your own rule in AUBI §5.1.2 would stop it here.
- **The 30% reserve doesn't make care cheaper.** Once the number of Hearts is steady, every Heart exchanged costs its full value in money. This is arithmetic, not simulation.

**The version I'd take further:** give Hearts to those who carry most, on top of their money. Pay helpers in ordinary money, skip the decay, and build it beside public care.

**Main limits**

- Nothing about Hearts could be fitted to data, so I guessed wide ranges. How many people would help matters most.
- Public care never lacks staff in the model, which favours it.
- The Love Ledger, being seen and thanked without money, may matter most, and the model can't see it.

Leaves are planned as v0.10.1, once v0.10 gives them a living nature to act on. The log, site texts and whiteboard are updated. The site text calls the frameworks "our own drafts", so change that if you'd rather word it differently.

**Install** (assuming the zip is in `~/Downloads`):

```
cd ~/Code
unzip -o ~/Downloads/v091_update.zip
cd coupling-lab/model && python3 check.py
```

**Commit:**

```
cd ~/Code/coupling-lab
git add model results site
git commit -m "v0.9.1: Hearts, a local currency for care, put to the test"
git push
```

I checked it in a fresh copy: the seven checks pass, and v0.9 gives the same numbers as before. I haven't built the site itself.
