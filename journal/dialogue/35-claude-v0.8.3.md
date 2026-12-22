The pieces are what being judged does to people, who decides what counts, what people on their own path give back, how many they are, and what running a job guarantee costs. Evidence first, as before.

Strong evidence on several points: Dutch trials where people were released from their obligations, the Irish artists' basic income, and Marienthal's running costs. Now building.

v0.8.3 is done. The main finding is that what is hard to show is easy to refuse, and that trusting people has a price.

**Who decides whose path counts** (share of people with a calling who live as they would choose, 58% today):

- **An official:** 68% if the path is easy to show, like a course, but only 59% if it's hard to show.
- **One's own word:** 72–73% for both.
- **People nearby:** nearly as good, but that rests on my assumption that they judge well.

**The price of trust:** 3.5 points fewer people are in work, and support costs 7.7% of output instead of 6.3%. Checking itself costs almost nothing.

**A refusal of sick pay:** in the model, no more people are in work the year after, while 12 points more are ill or exhausted. Refusals strike at random here; in reality, some who are less ill do find work.

**What comes back:** about 17 minutes given or shared per hour less in paid work. That is an undercount, since the model has less giving than Swedish volunteering alone.

**Trials corrected us again.** In the Netherlands, six towns that lifted the job-search duty saw no clear change in how many found work, and in Utrecht health and well-being showed no systematic shift either. Our model had promised better health, so I weakened three assumptions and retested:

- Making it safe to get well still helps, a little less than before.
- Stricter demands still do harm, but a third or less of what we reported in v0.8.

A job guarantee now has running costs, about 2% of output. They're based on an Austrian pilot where roughly a third of the yearly €29,841 per person went to staff, premises and materials.

I read most studies as summaries or abstracts, so check numbers before citing them. All model checks pass, and the site texts, log and whiteboard are updated.

```bash
unzip -o ~/Downloads/v083_update.zip -d ~/Code
cd ~/Code/coupling-lab
git add model results site
git status --short
git commit -m "v0.8.3: who decides whose path counts, tested against trials"
git push
```

To try it, run `python3 who_decides.py --quick` in `model/` (about a minute). Next on the map is v0.9, Care.
