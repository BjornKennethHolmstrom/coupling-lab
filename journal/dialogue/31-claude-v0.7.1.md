v0.7.1 has an answer: **in our model, the job-search requirement with sanctions does most of the harm.** But I also found a flaw that means the size of these effects can't be trusted yet.

**Which condition does the harm**

I started from the income guarantee and put one thing back at a time. These are extra months of insecure housing, poor health or exhaustion after a job loss:

| Put back into the guarantee | Extra months |
|---|---|
| Nothing (full guarantee) | 0.1 |
| Job-search requirement and sanctions | 29 |
| Low amount (65% of need, not 95%) | 11 |
| Any one of the other five | under 1 |

- **Robust to our numbers:** the requirement was the worst of the seven in 99% of 300 variations.
- **How it happens:** people under stress miss a requirement, lose support, and get worse. Those who need help most are the ones who fail.
- **Kinder rules work, but only in a good system:** exempting people who are unwell cuts 29 months to 9 in the guarantee. Under means-testing it barely helps (42 to 40), because the other obstacles are enough to keep people stuck.
- **The case for requirements:** under means-testing, they would have to about double the chance of finding a job to do as well as having none.
- **Cost:** the guarantee takes 6% of output instead of 0.1%, with about the same employment.

**The flaw**

In our means-tested society, 16% end up homeless and almost nobody in need gets support. In Sweden, a 2023 survey counted a little over 27,000 people, roughly 0.3% of adults. The model lets health fall to zero and rarely lets anyone recover.

This trap has been there since the early versions, and it exaggerates several of our main results. Varying the numbers didn't reveal it, because every variation had the same trap. Please don't quote "42 months" as a finding. I've written this openly in the log and the site journal.

**Install** from the folder that contains `coupling-lab/`:

```
unzip -o v071_update.zip
cd coupling-lab/model && python3 check.py
cd .. && git add -A && git commit -m "v0.7.1: which conditions on support do the harm"
```

The zip has the code, results, log and site texts in both languages. The Whiteboard is updated too. If you want to read one more piece of code, `benefit` in `coupling/rules.py` shows all five conditions in one short function.

**Next:** v0.8 should begin by fixing the trap against Swedish data, then retest our main conclusions. Some of them may shrink a lot.
