# Guide to the model

The model is a small simulated society: a few thousand made-up people who work, pay rent, fall ill, help each other and choose what to do with their time, under rules that we can change.

## Where to start reading

1. **`coupling/world.py`**: read `one_month`. It is the whole model on one page: a list of what happens each month, in order.
2. **`coupling/settings.py`**: every invented number and every choice a society can make, with a plain explanation.
3. Then whichever theme interests you:

| File in `coupling/` | What it is about |
|---|---|
| `people.py` | who people are, how they weigh work against time, and what they do when out of work |
| `rules.py` | the institutions, written as readable rules: who may or must do what, if, otherwise |
| `work.py` | losing, finding and creating jobs |
| `money.py` | wages, taxes, support, household budgets, prices, public debt |
| `nature.py` | living nature: what we take from it, how it recovers, and who keeps to the limits |
| `government.py` | a government that looks at old figures, reacts, and looks again |
| `trust.py` | trust in those who run the rules: what lowers it, what brings it back, and what it does |
| `leaves.py` | paying for nature: rewards for sparing it, charges on use, and paid restoration |
| `goods.py` | what is actually produced, and who gets it when there is not enough |
| `commons.py` | shared resources: building and looking after them |
| `homes.py` | losing a home, getting one again, and living in one that is noisy, damp or crowded |
| `wellbeing.py` | health and capacity: where money and housing problems become life problems |
| `care.py` | unpaid care for children, relatives and each other: who needs it, how much is public, and who does the rest |
| `sickness.py` | falling ill while one has a job: staying at home, with or without pay |
| `childhood.py` | growing up: what a hard childhood is, what it leaves behind, and who takes over from the old |
| `companies.py` | machines, investment, profits and shares, who owns the companies (one kind of owners or several), a fund that takes over shares, and sharing the work |
| `ownership.py` | who owns the homes, who pays rent to whom, who is in debt, and what interest does |
| `abroad.py` | trade with other countries, what the krona is worth, and savings that leave |
| `hearts.py` | a local currency for care: who gets it, who helps, and what that costs |
| `judging.py` | who decides whether a plan of one's own counts, or whether one is ill enough; and what people on a path of their own give |
| `automation.py`, `shocks.py` | productivity gains, and things that go wrong |
| `measure.py` | following a society, and comparing it with and without a shock |
| `conclusions.py` | our claims, written so that each can turn out to be false |

Beside the folder, `calibrate.py` compares a Swedish-like society with ten Swedish figures, repeats three real trials of money without conditions inside it, and keeps the numbers that fit; `sweden.py` and `third_way.py` use them. `housing.py` adds the evidence on homes and keeps its own list, `housing_numbers.csv`. `who_decides.py` adds the Dutch and Irish trials and keeps the numbers that fit all of it, in `judging_numbers.csv`. `unpaid_care.py` adds nine figures on care, in `care_numbers.csv`. `sick_pay.py` lets ill people stay at home and keeps the numbers that still fit, in `sickness_numbers.csv`: start from those for new questions. `living_nature.py` fits nature to fisheries and forests, in `nature_numbers.csv`, and pairs it with those societies. `paying_for_nature.py` adds what is known about paying for nature, in `leaves_numbers.csv`. `trusting.py` adds what is known about trust, in `trust_numbers.csv`. `care_currency.py` adds guesses of its own about Hearts, which nothing can be fitted to yet. `atlas.py` puts nine societies through the same setbacks; add your own to `SOCIETIES` there. It also writes `v093_atlas.json`, which the website shows (copy it to `site/src/lib/atlas-results.json`).

## What you can do

```
python3 try_it.py            # a small script to play with: change the settings, see what happens
python3 run.py --rules       # print every society's rules in plain language
python3 check.py             # does the model still do what it should?
python3 run.py               # which conclusions survive if our numbers are wrong?
python3 conditions.py        # which conditions on support do the harm? (v0.7.1)
python3 calibrate.py         # which numbers give a society that looks like Sweden? (v0.8)
python3 sweden.py            # what holds, and what changes, in such a society? (v0.8)
python3 third_way.py         # is there room for people who are neither job-seekers nor ill? (v0.8.1)
python3 housing.py           # does a home come first, and what does a poor one do? (v0.8.2)
python3 who_decides.py       # who decides whose path counts, and what comes back? (v0.8.3)
python3 unpaid_care.py       # who gives the unpaid care, and what helps? (v0.9)
python3 care_currency.py     # would a local currency for care help them? (v0.9.1)
python3 atlas.py             # the same setbacks under nine sets of rules (v0.9.2)
python3 sick_pay.py          # what happens when one falls ill, if there is no sick pay? (v0.9.3)
python3 living_nature.py     # which rules keep both people and nature well over fifty years? (v0.10)
python3 paying_for_nature.py # do Leaves, charges or restoration work protect nature? (v0.10.1)
python3 seeing_late.py       # what happens when institutions see late? (v0.11)
python3 paper_four_again.py  # why did the state do worst in Paper IV? One change at a time (v0.11)
python3 trusting.py          # can an institution be caught in distrust? (v0.11.1)
python3 paper_thirteen_again.py  # when does Paper XIII's trap appear? (v0.11.1)
python3 changing_systems.py  # how does a society get from one system to another? (v0.11.2)
python3 paper_nine_again.py  # is a way around the real problem a trap? (v0.11.2)
python3 telling_apart.py  # can a rough start be told from a real failure? (v0.11.3)
python3 real_reforms.py  # seventeen real reforms, their first years and their sources (v0.11.3)
python3 growing_up.py  # does insecurity pass from parents to children? (v0.12)
python3 owning.py  # who owns, who owes, and what limits public money? (v0.13)
python3 slumps.py  # what helps in a slump, and who owns the companies? (v0.14)
python3 sharing.py  # a share for everyone: a base income, and companies with two kinds of owners (v0.15)
python3 way_there.py  # a fund and a base that grow year by year: who gains, who loses? (v0.16)
python3 who_pays.py   # taxes on work, high pay, land, estates and profits: who pays for the base? (v0.17)
python3 other_countries.py  # trade, a krona, and owners who can leave (v0.17.1)
python3 making_it_last.py  # elections: does a change last, stop half-way or get undone? (v0.18)
python3 rival_ideas.py     # do our conclusions stand if the world works in another way? (v0.19)
python3 earlier_again.py   # v0.14 to v0.16 again, when pay follows what people make (v0.19)
python3 fingerprints.py    # how strongly are the areas of life coupled? (v0.20)
python3 living_together.py  # who carries a setback at home? (v0.21)
python3 like_finds_like.py  # who has a partner that can help? (v0.21.1)
python3 nature_and_economy.py  # nature with companies, trade and votes (v0.22)
python3 more_than_goods.py  # what nature gives beside goods, and votes (v0.23)
python3 a_kinder_land_tax.py  # a land tax that starts with the next owner (v0.24)
python3 a_fair_share.py       # a limit on what we use of nature, wherever it is taken (v0.25)
python3 what_is_enough.py     # people get richer: goods or time, and when is it enough? (v0.26)
python3 measure_coupling.py mydata.csv  # the same measure on data of your own (v0.20)
python3 tests.py           # does everything still do what it did?
python3 browser.py  # the societies on the page "Try it yourself" (v0.14.1)
```

You need Python 3.10 or later with numpy, and matplotlib for the figure.

**Change a society.** In `try_it.py`: `build(NUMBERS, elder_care=0.75)`, or `build(NUMBERS, preschool=False, job_guarantee=True)`. With `nature=True, nature_rule="neighbours"` nature can be used up, and neighbours set limits. `public_jobs="automatic"` opens public jobs in bad times, `"government"` lets a government do it, `gov_delay` months late. `trust=True` lets it matter whether people trust those who decide. `relief=0.5` lets volunteers cover half of what people lack. `generations=True` lets children grow up in the model and take over (follow it for at least a hundred years); use `growing_up.build` and `childhood_numbers.csv` for that. `owning.build` and `owning_numbers.csv` add homes that are owned or rented, and debts: try `rents="market"`, `land_tax=0.8` or `relief_chance=0.1`, and `purse="by resources"` or `"by budget"`. `slumps.build` and `slumps_numbers.csv` add companies and slumps that cost jobs: try `company_owners="all"` or `"workers"`, or `short_work=0.5`. In `sharing.py`, `FILLED` and `MIXED` are ready-made: `slumps.build(numbers, **sharing.FILLED)`. In `who_pays.py`, `LAND`, `ESTATES`, `MILD` and `HOMES` are ready-made in the same way. To make the land tax kinder, add `land_spares="owners"` (from the next owner on), `land_free=0.7` (the first part free) or `land_cap=0.05` (a limit for those with little). Any name from `settings.py` works, and a misspelled one gives an error.

With `live_together=True` people move in with each other, share a home and separate: use `living_together.build` and `together_numbers.csv`, and try `tested_together=False` (support looks at each person) or `share_money=False`.

With `nature_whole=True` machines and what is sold abroad take from nature, too, and what is bought abroad takes from nature there. Start from `nature_and_economy.fitting` and `nature_and_economy.WHOLE`, let the society live for a while, then switch on `nature=True` and call `nature.start(w)`. Try `nature_charge=0.5` with `charge_to="tax"` or `border=True`. `more_than_goods.fitting` adds `nature_heals`, what a living nature does for health. For a limit on use, start from those numbers and add `use_limit=0.5`. If people are to get richer, add `gains=0.015`, and `wants="move"` or `wants="still"` for what they think is enough.

**Change the page "Try it yourself".** The choices are in `browser.py` and their names in `site/src/lib/try.js`. After a change to the model, run `python3 browser.py` and copy `try-results.json` to `site/src/lib/`. The page also runs the files in this folder as they are, in the visitor's browser.

**Add a rule.** Copy a short function in `rules.py`, change it, and add it to `rules_for`. If it needs a new setting, add that to `CHOICES`.

**Add a claim.** Add a `Claim` to the list in `conclusions.py`. `run.py` will test it with the rest. For newer parts, add a question to `ABOUT_MONEY` or `ABOUT_VOTES` in `rival_ideas.py`.

**Try a rival idea.** Do you think that people, companies or voters behave in another way than we assume? Add it to `IDEAS` in `rival_ideas.py`, or as a new kind of voter in `coupling/voting.py`, and see which conclusions fall. That is worth more than another set of numbers. Look as hard for errors in results that you like as in those that you do not.

**Measure coupling in data of your own.** `measure_coupling.py` needs only numpy and a file with the columns `person` and `time` and one for each area of life, with 1 for trouble and 0 for none. It shows how many times in trouble elsewhere follow on each time in one area. That is what goes together, not proof of what causes what. If you have the same people with and without a setback, use `extra` and `Coupling`. If you know when things happened, month by month, use `from_events`: in our tests it came closest.

**After a change.** Run `tests.py`. If a society ends somewhere else on purpose, write down why in `DESIGN_LOG.md` and run `python3 tests.py --accept`.

**Which numbers to use.** The standard numbers in `settings.py` are our first guesses, kept so that older results can be repeated. With them, the means-tested society is far harsher than any real one. For new questions, start from `sickness_numbers.csv` as `try_it.py` does.

## Reading the code

- `w` is the world and `s` its settings. `w.savings` holds one value per person, so `w.savings < 1` asks the question of everyone at once and gives a yes or no for each.
- `np.where(a, b, c)` means "b for those where a is true, otherwise c". `~` means "not", `&` "and", `|` "or".
- `np.bincount(w.region, x)` adds up x for each region.
- Money is counted in months of basic need, work in full-time jobs, and time in months.

## The older versions

`archive/` holds v0.1 to v0.6.2, each in one file, exactly as they were. `check.py` compares the present model with v0.6.2 and expects them to be identical, so keep the folder. Some switches from older versions were left out to keep the code small: job-search services, the pre-0.4 modes without choice, seeding commons from output, tools for commons work and ecological price feedback. The archived files still have them.
