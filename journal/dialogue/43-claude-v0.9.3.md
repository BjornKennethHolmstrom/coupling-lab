Yes, v0.9.3. One thing to check first is what the model does when someone falls ill *while* employed, since that's where missing sick pay should hurt. At the same time I'll look for real figures to test against.

Those two studies, together with a Danish comparison in the American paper, give a good test: about the same loss of earnings, but very different losses of income. Now the experiment.

v0.9.3 is ready: a society without sick pay, now the ninth entry in the atlas. The zip has the model, results, log and site texts in both languages.

**What it shows** (simulated)

- **Income:** a passing illness costs 8.6 months of basic need without sick pay, against 2.9 with it.
- **Security:** this falls less than I expected, by 0.8 months against 0.1, because savings and social assistance catch many. With hardly any safety net either, it's 2.4.
- **Going to work ill:** two in three ill employees do, because they can't afford to stay at home. Production is about the same, and public spending is 13% lower.
- **Basic income instead of sick pay:** people stay secure, but only 11% of the lost pay is made good.

**A flaw we found:** until now, people in the model who fell ill while employed kept working for full pay. Just removing sick pay would have looked almost harmless. I fixed that and reran the atlas, and the old conclusions hold.

**Compared with real hospital stays:** I set only how serious the lasting illness is, so that pay falls about as much as in the studies.

- **[Dutch study](https://doi.org/10.3368/jhr.48.4.873):** 7 points fewer in work and 5% lower income after two years. The model with Swedish rules gives the same in year three.
- **[US study](https://doi.org/10.1257/aer.20161038):** about 30% of the loss was made good. The model without sick pay gives 24%.

It's a rough comparison, since ages and income measures differ and many Americans do have sick pay. I read the studies through automatic summaries, so check the numbers before quoting them. How many lose their job when ill is still a guess.

**Install**

```bash
cd ~/Code
unzip -o ~/Downloads/v093_update.zip
cd coupling-lab
git add model results site
git commit -m "v0.9.3: a society without sick pay, ninth atlas entry"
git push
```

To run it yourself, use `python3 sick_pay.py` in `model/` (about 12 minutes on two cores), or add `--quick` for a fast look.

The whiteboard is updated too. Next on the roadmap is v0.10, living ecology.
