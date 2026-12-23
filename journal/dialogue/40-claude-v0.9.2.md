The site builds here from your own repository, so I can test the new page for real, and your own fixes stay in place. First the common test.

The common test gives a clear picture. Now the last fixes to the program, then the figure.

Now the page itself, built on your current repository so your own fixes stay.

v0.9.2 is ready: the common test is done, and the site has its first atlas page in both languages. Visitors choose a setback, such as losing a job or a home, and see what it leads to in eight societies.

**What the comparison shows**

- **No society is good at everything.** After a lost job, people go 1.9 of the next 36 months without secure basics under Swedish-style rules. With a job guarantee it's 0.7, and with a full basic income close to none.
- **Losing the home is the hardest blow in all eight.** It costs 11.1 months under Swedish-style rules and 8.3 with Housing First. A basic income doesn't help there.
- **When a relative needs care,** the one who helps loses about twice as much income where families carry the care.
- **Stricter demands** hardly change what a new setback does. But more people are ill from the start, and almost never are more in work.
- **We have a gap:** illness never leads to insecurity here, because all eight keep sick pay. A society without it would be a good next entry.

A basic income looks best in much of the table. The table doesn't show its cost, though: four times the public money, 16% less produced, and a breakdown in a tenth of the model's versions. That is in the v0.9.2 exploration text, but not on the atlas page itself.

**On the site**

- Each entry says what it rests on and makes one prediction that could prove us wrong.
- The roadmap image is still on the front page.
- The front page, the footer and the explorations page no longer call all the numbers invented.
- DeepSeek's list is condensed into an idea bank in the design log.

I started from your current GitHub repository, so your own fixes are kept. This time I also built the whole site and tried the atlas page at phone and desktop width. The seven model checks pass, and v0.9 gives the same numbers as before.

**Install** (assuming the zip is in `~/Downloads`):

```
cd ~/Code
unzip -o ~/Downloads/v092_update.zip
cd coupling-lab/model && python3 check.py
cd ../site && npm run dev
```

**Commit:**

```
cd ~/Code/coupling-lab
git add .gitignore model results site
git commit -m "v0.9.2: the same setbacks in eight societies, and the first atlas page"
git push
```

Next is v0.10 Living ecology. If you'd rather close the gap first, a society without sick pay is a small addition.
