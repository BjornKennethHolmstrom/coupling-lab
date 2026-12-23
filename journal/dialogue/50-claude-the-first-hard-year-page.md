I'll make it a page on the lab site, in both languages, so it has its own link to share. First a look at how the other pages are built.

The clone is synced with what you pushed. Writing the page now: six questions, one small chart, and five real reforms where readers decide before they see what happened.

The page is ready, in English and Swedish: **The first hard year** / **Det första svåra året**. It has:

- **A small chart** of the dilemma: as a failure gets clearer, the chance to turn back shrinks.
- **Six questions**, three before a reform starts and three during its first hard year. Each says whether it rests on simulations, real reforms or our best guess.
- **Five real reforms** as they looked early on. Readers choose to keep going, change it or turn back, and then see what happened, with sources.
- **How sure is this?** The page answers "Not very", and invites people to send reforms that don't fit.

**I also found a mistake of mine in v0.11.3.** The Kansas losses of $231 and $803 million, which I gave you as outcomes, were forecasts the state made in 2012. What was actually observed is that income tax revenue ended up about 25% below a comparison built from other states in the first budget year, and almost 50% below in the next two. The case still counts as "got worse", so the conclusions stand. The zip corrects the site, the case list, the results file and the log.

```
cd ~/Code/coupling-lab
unzip -o ~/Downloads/coupling-lab-first-year.zip -d ..
git add -A
git commit -m "Add page: the first hard year. Correct the Kansas figures"
git push
```

Once it's published, you can share it with the language already chosen:

- https://bjornkennethholmstrom.github.io/coupling-lab/first-year?lang=en
- https://bjornkennethholmstrom.github.io/coupling-lab/first-year?lang=sv

Shared links also get a preview picture, in English only. The page is in the menu and linked from the front page.

Before you share it widely, I'd check every figure in the other cases against the full sources, since Kansas slipped through because I had only read a search excerpt. I've read more than excerpts for Mexico and Mongolia, but not for all seventeen. Shall I do that next, before children and generations?
