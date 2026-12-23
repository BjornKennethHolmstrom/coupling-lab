v0.11.1 is about trust. As agreed, I'll collect evidence from outside the papers first, then write down predictions, and only then build. I'm also checking where trust could act in our model.

The evidence is rich, and some of it cuts against the trap idea: six long studies find that people's trust tends to return to its own level. I'm fetching the numbers I need to fit the model to.

Now 10% fit, which is plenty. Next, the actual questions: the search for the trap (with links up to 16 times as strong), a recession, and open, vague or hidden bad news about nature.

While the full run goes (about an hour), I'm writing the report and figure code.

The results are in and all checks pass. Before documenting, I'm turning the Paper XIII test into a small script of its own, so that anyone can repeat it.

The shorter version agrees with the original code. Now the log, guide and site.

Picking up where it stopped: trust could only begin in a society that was already running, not in a new one. I'm fixing that without touching the results.

The saved results reproduce exactly. Now the site texts, in both languages.

v0.11.1 is ready. I didn't find a trust trap, but I did find something that looks like one. Three of my six predictions held and three were mostly wrong.

**No trap**
- A scandal takes away half of all trust, and after ten years only 10% of the loss is left.
- Making the links up to 16 times as strong lowers trust for everyone, but where you started still doesn't matter.

**When Paper XIII's trap appears**
- I reran its model with one switch: what happens to problems when nobody acts.
- If they slowly heal, no run is caught. If they stay as they are, 27–88% are. If they grow by themselves, 93–100% are.
- So the trap is real, but for problems like epidemics or debts with interest. The paper would be stronger if it said so.

**Distrust that people carry**
- If people's own level of trust is half as high, it stays low under exactly the same rules. I built that in, because panel studies show that trust holds steady over the long run.
- With Swedish-like rules, 1.3 fewer in a hundred are then secure. With hardly any safety net it's 5.2, and with a basic income none.
- **Help that nobody has to apply for doesn't need trust.**

**Openness**
- Telling the truth about nature gives more trust than vague words (55 against 44), but not more living nature.
- The numbers come from a vaccine experiment, where honest bad news raised trust but made people less willing at the time.
- The best reasons for openness aren't in the model, such as letting others find mistakes. The site says so.

**Weakest point:** no study I found says how many people avoid support because of distrust, so I used a wide guess.

```
cd ~/Code/coupling-lab
unzip -o ~/Downloads/coupling-lab-v0.11.1.zip -d ..
git add -A
git commit -m "v0.11.1: trust"
git push
```

To run it: `python3 trusting.py` in `model/` (about 65 minutes, or `--quick`). `python3 paper_thirteen_again.py` takes seconds. The whiteboard is updated.

Next is v0.11.2, moving from one system to another: bold or gradual reform, and workarounds that take away the pressure to fix the real problem.
