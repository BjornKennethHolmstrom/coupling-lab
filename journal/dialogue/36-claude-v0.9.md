v0.9 is Care: unpaid care for children, in illness and in old age. First, what the model already says about care, and what evidence there is.

Evidence is strong: Swedish figures on carers, parental leave and earnings after children, plus reforms of elder care in Sweden and Norway. Now building.

Good that the fresh-copy test ran the older experiments too: one breaks when care is switched off. Fixing that and checking that they still give the same numbers as before.

v0.9 Care is ready. In the model, unpaid care turns out to be a second job, and no single measure helps carers with everything.

- **Two jobs:** with children under 12, the parent who does most has about 24 paid and 24 unpaid hours a week. The other parent has 29 and 13. Those who help a relative much have 26 and 26.
- **The cost lasts:** ten years after the first child, the parent who does most still earns 23% less than without children, and the other 5% less. The Swedish figures we fitted to are 25% and 4%.
- **If the need for elder care grows by a third and public care doesn't:** averages hardly move, but those who help a relative much earn 11% less and more of them have too long days.
- **What helps those carers:**
  - More public care gives shorter days and 14% higher pay.
  - Paid leave gives time and better health, but 25% lower pay.
  - Guaranteed jobs help only if some of them are in care.
- **Sharing equally:** the pay gap between parents falls from 10% to 2%, but too long days don't clearly become rarer.
- **What comes back:** preschool returns about as much production as it costs, but very uncertainly (28–224 per 100). Elder care returns about 30 per 100. The value for those cared for is not counted.

**Main limits**

- That one parent does more is a fixed custom we put in, so the model can't say what would change it.
- The children themselves, those who are cared for, retired carers and care staff are missing.
- I moved crowded and damp homes across generations to the follow-ups, since that needs children who are people in the model.

The seven checks pass, and v0.8.3 gives the same numbers as before. I didn't build the site itself, only checked the text files. The log, the site texts in both languages and the whiteboard are updated, and v0.10 Living ecology is marked as next.

**Install** (assuming the zip is in `~/Downloads`):

```
cd ~/Code
unzip -o ~/Downloads/v09_update.zip
cd coupling-lab/model && python3 check.py
```

**Commit:**

```
cd ~/Code/coupling-lab
git add model results site
git commit -m "v0.9: unpaid care, who gives it and what helps"
git push
```

For a quick run of your own, use `python3 unpaid_care.py --quick` in `model/` (under a minute here). `try_it.py` now includes care too.
