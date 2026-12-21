ChatGPT's verdict is a bounded v0.4.1, which I'll build now. Its three fixes are cheap:

- the year out will last a full 12 months;
- non-take-up will be counted only among people who would actually receive the payment;
- agency scores will be left out when agency is off.

The main work is ChatGPT's incentive point. In v0.4, hours were just "preferred hours unless need forces more", so nobody wanted extra money. In v0.4.1, people choose hours by weighing extra consumption against their time, and how much they value extra consumption varies between people. Each form of security will finance itself with a flat earnings tax set so its net public cost is zero. That's ChatGPT's "matched resource constraints": every regime pays for itself, so what differs is the tax rate and how fast support is withdrawn as people earn more.

Small label fix ("-0"), then a final run while I update the design log.

I've built and run v0.4.1. It takes about 3 minutes on two cores here, so well under a minute with `--jobs 16`. The regression test still passes, and ChatGPT's three fixes are in.

**Four biases I found and fixed while building it.** All four favoured generous guarantees, so I've recorded them in the design log:

- The tax search wrongly forced some regimes to a 95% tax.
- Working up to one's preferred hours cost nothing, so taxes didn't reduce work.
- Nobody could choose not to work at all.
- The model's economy is very lean: average earnings are only about 1.35× basic need, which made every guarantee look unaffordable.

**What it shows** (synthetic parameters; how strongly people cut back on paid work when it pays less is a scenario, not evidence)

1. **Whether a guarantee can pay for itself depends mostly on how productive the economy is relative to need.**
   - In the lean economy, no guarantee at 95% of need can finance itself with a flat earnings tax.
   - In the "affluent" economy (wages doubled), every form pays for itself, even when people respond strongly to the tax.
   - This is the classic "iron triangle" of welfare design: you can't have a high guarantee, low marginal tax rates and low cost all at once. How tight it is depends on output relative to need.
2. **Where all forms pay for themselves, they cost very different tax rates.** In the affluent economy:

   | Form | Flat tax needed |
   |---|---|
   | Top-up | 7% |
   | Taper 50% | 7% |
   | Services + floor | 21% |
   | Basic income | 44% |

   Security and agency come out about the same for all four. Paid work falls moderately compared with Conditional: about 83–85% of people work, against 91%.
3. **Reversibility depends on having a floor near need, not on its form.** Two years after a year out by choice, the share with a way back:

   | Configuration | Lean economy | Affluent economy |
   |---|---|---|
   | Conditional | 2% | 40% |
   | Family | 77% | 91% |
   | Partial basic income (60% of need) | 32% | 77% |
   | Every full guarantee | 91–95% | 91–95% |

   The partial basic income is cheap but leaves people exposed. Your question about how dangerous it is to change direction turns out to hinge on one thing: whether there's a floor close to basic need, whatever form it takes.
4. **Agency is now honest.** Work done only out of necessity no longer counts as agency. That puts Conditional at 44–65%, against about 80% under the guarantees.

**Main limits**
- One flat tax only.
- No lasting career effects from working less.
- In-kind housing behaves exactly like cash, because the model has a single good.
- The strength of people's response to taxes still needs checking against the guaranteed-income experiments.

**Files**
- `structural_coupling_v041.py` is the model. Run it with `python3 structural_coupling_v041.py --jobs 16`.
- `DESIGN_LOG.md` has the new entries A33–A34 and M16–M19.
- `v041_results.txt` holds all the tables.
- `v041_forms_of_security_affluent.png` and `v041_forms_of_security_lean.png` show the forms of security in each economy.

Next, if you agree with ChatGPT, is v0.5 (regeneration): what freely chosen, unpaid activity creates, which the model so far only counts as "not paid work".
