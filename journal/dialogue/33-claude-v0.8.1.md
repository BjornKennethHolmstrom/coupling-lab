I'll start with the evidence on how people actually respond to money without conditions, since that was the biggest gap in v0.8.

Old results still hold exactly. Next I'll build the trials into the calibration.

v0.8.1 is done. **In the model, there is room for a third way, and it takes less than a full basic income to open it.** Everything hinges on who decides what counts.

I looked at people with a calling outside paid work: care, study, art, contemplation or shared work. This is how many of them live securely in the way they would choose:

| Society | Living as they'd choose | Change in share of everyone in work |
|---|---|---|
| Swedish-style rules | 54% | – |
| Own plans count instead of job search | 74% | −5 points |
| ...but half the plans are refused | 63% | −2 |
| Job guarantee alone | 56% | +12 |
| Job guarantee, own plans and safe recovery | 75% | +6 |
| Full basic income | 81% | −12 (−37 to −2) |

- **The weak point is the gatekeeper.** Refusing half the plans removes half the gain. A basic income avoids this, because nobody has to approve your life.
- **Making recovery safe is nearly free.** Here people keep their support for a year after getting well. Fewer are ill, and as many work.
- **A small basic income barely helps this group** (55%), because it isn't enough to live on.

**The model passed a real test.** I repeated real trials of money without conditions inside it, and 84% of the versions that fit Sweden also gave similar answers. In Finland, for example, the first-year effect was about 1.5 extra days in work, too small to tell from zero.

**What to be careful with**

- **I built some of this in.** That support tied to illness slows recovery, that unfitting job search wears people down, and that one person in seven has such a calling are assumptions. The model shows what follows if they are true.
- **The trials were small and temporary**, so the effect of a full basic income on work is still very uncertain. In at least 5% of versions it breaks down.
- **The job guarantee is still flattered**, since running it costs nothing in the model.
- **What people on their own path give others** is hardly counted yet.

**Install** from the folder that contains `coupling-lab/`:

```
unzip -o v081_update.zip
cd coupling-lab/model && python3 check.py
cd .. && git add -A && git commit -m "v0.8.1: trials repeated in the model; room for people who are neither job-seekers nor ill"
```

The log, the site texts in both languages and the journal describe this in general terms only, with nothing about you. Before you commit, check that your new dialogue entry leaves out the personal part.

**Next:** v0.8.2 is planned as Housing First and housing quality. I could instead go deeper here first: what being judged does to people, and what those on their own path give back. Which do you want?

Coverage: I read the trial papers as automatic summaries, so check exact numbers before quoting them. The main ones are [Verho et al. 2022](https://doi.org/10.1257/pol.20200143) (working paper version), [Vivalt et al.](https://doi.org/10.3386/w32719) and [Cesarini et al. 2017](https://doi.org/10.1257/aer.20151589); the rest are in the log.
