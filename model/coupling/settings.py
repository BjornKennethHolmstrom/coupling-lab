"""Every number and choice in the model, in one place.

NUMBERS   how the simulated world works. All of them are invented: chosen to be plausible,
          not measured. `python3 run.py` varies them all at once to see which ones matter.
CHOICES   what a society has decided: its rules, taxes and guarantees.
SOCIETIES ready-made sets of choices, such as "Means-tested" or "Basic income".

Money is counted in months of basic need: 1.0 pays for one person's needs for one month
(at starting prices). Work is counted in full-time jobs: 0.6 is three days a week.
"""

NEED = 1.0          # one person's basic needs for a month
RENT = 0.35         # the part of it that is housing

# name: (value, what it means)
NUMBERS = {
    # --- people -------------------------------------------------------------------------
    "productivity":       (1.0, "output per full-time job; 1 = lean economy, 2 = affluent"),
    "wage_extra":         (0.30, "typical wage above basic need"),
    "wage_spread":        (0.5, "inequality of wages"),
    "start_savings":      (1.0, "average savings at the start, in months of need"),
    "save_min":           (0.2, "share of any surplus saved by those who save least"),
    "save_span":          (0.3, "how much more the biggest savers save"),
    "secure_line":        (0.10, "shortfall a person can have and still count as secure"),
    "time_cost":          (0.6, "how much people value their time against paid work"),
    "love_of_consuming":  (1.0, "how much extra consumption motivates paid work"),
    "love_of_work":       (1.0, "how much paid work is valued for its own sake"),
    "fear_of_shortfall":  (10.0, "how strongly people avoid falling below basic need"),
    "paperwork_burden":   (1.0, "how much complicated rules put people off applying"),

    # --- work ---------------------------------------------------------------------------
    "job_search":         (0.25, "chance per month of finding a job, if healthy and jobs exist"),
    "leave_base":         (0.003, "chance per month of losing a job for no special reason"),
    "leave_sick":         (0.25, "extra chance of losing a job through bad health"),
    "leave_worn":         (0.20, "extra chance of losing a job through exhaustion"),
    "leave_evicted":      (0.03, "extra chance of losing a job when homeless"),
    "vacancies":          (0.03, "open jobs at the start, per person"),
    "job_recovery":       (0.05, "how fast missing jobs reappear, per month"),
    "layoff_speed":       (0.1, "how fast surplus jobs are shed, per month"),
    "own_start":          (0.04, "chance per month that a secure, enterprising person starts "
                                 "something of their own"),

    # --- health, capacity and housing -----------------------------------------------------
    "heal_with_care":     (0.08, "how fast health recovers with health care, per month"),
    "heal_without":       (0.02, "how fast health recovers without it"),
    "stress_harm":        (0.06, "how much one unit of stress damages health, per month"),
    "stress_shortfall":   (0.6, "stress from not getting basic needs met"),
    "stress_housing":     (0.5, "stress from insecure housing"),
    "stress_sanction":    (0.2, "stress from losing benefits as a punishment"),
    "stress_jobless":     (0.1, "stress from being without work against one's will"),
    "stress_bad_job":     (0.5, "stress from work that fits badly"),
    "stress_caring":      (0.5, "stress from supporting relatives"),
    "capacity_speed":     (0.25, "how fast capacity (energy to cope) changes, per month"),
    "health_capacity":    (0.6, "how much capacity depends on health"),
    "shortfall_capacity": (0.5, "how much shortfall wears down capacity"),
    "housing_capacity":   (0.5, "how much capacity depends on secure housing"),
    "rent_trouble":       (0.2, "money shortfall at which the rent goes unpaid"),

    # --- money --------------------------------------------------------------------------
    "price_demand":       (0.05, "how fast prices rise when demand exceeds output"),
    "price_shortage":     (0.05, "how fast prices rise when essentials run short"),
    "price_ceiling":      (0.06, "highest inflation per month the model allows"),
    "price_floor":        (0.01, "fastest fall in prices per month"),
    "expect_speed":       (0.1, "how fast people's inflation expectations change"),
    "expect_anchor":      (0.1, "how much expectations are pulled towards the target"),
    "wage_lag":           (0.3, "part of wage growth that follows expected, not actual, prices"),
    "hiring_speed":       (0.05, "how fast jobs follow demand, per month"),
    "wealth_spend":       (0.10, "share of large savings spent each month"),
    "wealth_buffer":      (6.0, "months of need people keep before spending savings"),
    "owner_saving":       (0.6, "share of profits that owners save"),
    "firm_payout":        (0.5, "share of firms' cash paid to owners each month"),
    "rule_demand":        (0.05, "functional tax rule: response to excess demand"),
    "rule_inflation":     (0.3, "functional tax rule: response to expected inflation"),
    "rule_deficit":       (0.1, "balanced-budget tax rule: response to the deficit"),

    # --- commons ------------------------------------------------------------------------
    "commons_build":      (36.0, "months of full-time work to build one unit of commons"),
    "commons_care":       (0.25, "full-time jobs needed to maintain one unit"),
    "commons_mature":     (24.0, "months before new commons give their full yield"),
    "commons_decay":      (0.005, "decay per month of well-kept commons"),
    "commons_neglect":    (0.03, "extra decay per month of neglected commons"),
    "commons_max":        (0.5, "most that commons can cover of one person's needs"),
    "generosity":         (1.0, "how much free time people like to give to shared work"),
    "materials":          (0.5, "market output used per month of commons work"),
    "materials_stock":    (1.5, "months of materials that a region keeps in store"),

    # --- job guarantee and shocks ---------------------------------------------------------
    "jg_output":          (0.8, "essentials produced per full-time guaranteed job"),
    "slump_saving":       (0.3, "how much more people save in a demand slump"),
    "supply_cut":         (0.25, "part of essential production lost in a supply shock"),

    # --- authorities ----------------------------------------------------------------------
    "search_demands":     (1.0, "how often people fail the job-search requirements "
                                "(2 = twice as often)"),
    "evict_risk":         (1.0, "chance per month of eviction, once the rent debt is large enough"),
    "insured_share":      (0.7, "share of people who are members of an unemployment insurance"),
    "job_luck_spread":    (0.0, "how much people differ in how easily they find work"),

    # --- people who fit neither "job-seeker" nor "ill" (v0.8.1) ---------------------------
    "calling_pull":       (0.0, "how much more those with another calling value their time"),
    "stress_misfit":      (0.0, "stress from having to seek work that does not fit"),
    "illness_lock":       (0.0, "how much recovery slows when getting well means losing support"),

    # --- homes: getting one, and living in a noisy, damp or crowded one (v0.8.2) ----------
    "staircase":          (0.0, "how much harder it is to get a home for those who are unwell"),
    "home_first_speed":   (0.1, "chance per month of a home with Housing First"),
    "poor_home_low":      (0.0, "chance that a home is poor, for those with low incomes"),
    "poor_home_other":    (0.0, "chance that a home is poor, for everyone else"),
    "move_rate":          (0.01, "chance per month of moving"),
    "stress_poor_home":   (0.0, "stress from living in a poor home"),
    "tired_poor_home":    (0.0, "share of capacity lost to bad sleep in a poor home"),

    # --- being judged, and giving back (v0.8.3) --------------------------------------------
    "calling_share":      (0.0, "share of people with a calling outside paid work "
                                "(0 = as usual for their character, about 15%)"),
    "stress_judged":      (0.0, "stress from being judged, and longer if refused"),
    "judge_noise":        (0.2, "how much a decision depends on who happens to make it"),
    "judge_cost":         (0.0, "cost of each decision, in months of need"),
    "gives_on_path":      (0.0, "time that people with a calling give others, if free to"),

    # --- unpaid care (v0.9), only used if `care_needs` is on --------------------------------
    "child_home":         (0.5, "care for children at home, per couple, as a full-time job"),
    "kin_rate":           (0.004, "chance per month that a relative begins to need care"),
    "ill_need":           (0.1, "help that someone ill or exhausted needs from their partner"),
    "squeeze":            (3.0, "how strongly people avoid too long days of work and care"),
    "slack":              (0.15, "evenings and weekends that can be used for care without strain"),
    "stress_double":      (0.3, "stress from too long days of work and care"),
    "stress_worry":       (0.1, "stress from having a relative who needs much help"),
    "career_cost":        (0.002, "wage lost per month of full-time work given up for care"),
    "preschool_cost":     (0.6, "cost of a place at preschool, in months of need"),
    "elder_care_cost":    (2.0, "cost of public care per full-time job of need covered"),

    # --- living together (v0.21), only used if `live_together` is on -------------------------
    "shared_costs":       (0.755, "what each needs when two share a home, compared with one alone"),
    "worry_shared":       (0.3, "how much of what weighs on one weighs on the other"),
    "trouble_parts":      (3.0, "how much more often couples separate when one is out of work"),
    "partners_alike":     (0.0, "how alike partners are in pay, 0 to 1"),
    "same_luck":          (0.0, "how alike partners are in how easily they find a job, 0 to 1"),
    "weak_part":          (0.0, "how much more often couples separate if both are badly placed"),

    # --- growing up (v0.12), only used if `generations` is on --------------------------------
    "child_cost":         (0.35, "what a child needs, compared with a grown-up"),
    "follows_parents":    (0.3, "how much people resemble their parents whatever happens to them"),
    "childhood_pay":      (0.3, "pay lost for life if all of childhood is hard"),
    "childhood_health":   (0.15, "... health and energy lost for life"),
    "first_hurts_most":   (1.0, "1 = each hard month does the same harm; less = the first do most"),
    "hard_when_short":    (0.4, "share of its needs a family lacks when a month is wholly hard"),
    "hard_no_home":       (0.5, "how much an unsafe or lost home counts, compared with money"),
    "hard_parents_ill":   (0.3, "... and parents who are ill or exhausted"),
    "hard_poor_home":     (0.1, "... and a noisy, damp or crowded home"),
    "early_years":        (1.5, "how much more the first six years count"),
    "preschool_helps":    (0.2, "share of the harm of a hard childhood that preschool prevents"),

    # --- homes, rents and debts (v0.13), only used if `ownership` is on ---------------------------
    "place_rent":         (0.3, "rent for the place itself, beside upkeep, as a share of need"),
    "home_yield":         (0.04, "what owners expect a home to give each year, share of its price"),
    "rent_follows":       (1.0, "how much market rents rise when people can pay more (1: as much)"),
    "usual_income":       (1.5, "tenants' income after tax when market rents are as today"),
    "mortgage_rate":      (0.02, "yearly interest on home loans above inflation"),
    "loan_rate":          (0.12, "... on loans for living"),
    "credit_limit":       (2.0, "the most that people can borrow for living, in months of need"),
    "garnish":            (0.8, "share of income above the minimum that is taken for old debts"),
    "down_payment":       (0.10, "share of the price that a buyer must have saved"),
    "rate_power":         (4.0, "how much more of any surplus is saved when interest is one point "
                                "higher, in points"),
    "would_own":          (0.7, "share of people who would buy a home if they could"),
    "buy_rate":           (0.02, "chance per month that tenants who can afford it buy their home"),
    "owners_move":        (0.0, "part of the owners who sell and buy another home each year"),
    "land_locks":         (0.0, "how much less often they move, if a land tax that takes all would "
                                "start for them then"),
    "stress_debt":        (0.2, "stress from debts that are enforced"),

    # --- companies and slumps (v0.14), only used if `companies` or `sticky` is on -----------------
    "machines_add":       (0.42, "what machines add to what people make (1 = twice as much)"),
    "invest_share":       (0.2, "share of what is made that goes to new machines in normal times"),
    "wear":               (0.08, "share of the machines that wears out each year"),
    "invest_swing":       (2.0, "how much more companies invest when sales are 1% better, in %"),
    "invest_rate":        (5.0, "how much less when interest is one point higher, in %"),
    "share_yield":        (0.07, "what owners expect shares to give each year, part of the price"),
    "share_spread":       (1.5, "how much people differ in how willingly they buy shares"),
    "share_turnover":     (0.01, "part of all shares that is for sale each month"),
    "price_down":         (0.15, "how easily prices fall, compared with how easily they rise"),
    "jobs_follow":        (0.1, "how fast jobs follow sales: at 1% too little, share lost a month"),
    "jobs_return":        (0.03, "share of the missing jobs that come back by themselves a month"),
    "workers_keep":       (0.5, "share of the lost jobs that worker-owned companies avoid"),

    # --- a local currency for care (v0.9.1), only used if `hearts` is on ----------------------
    "hand_over":          (0.5, "share of care at home that someone else could do"),
    "asks_for_help":      (0.6, "share of people who would accept help from outside the family"),
    "volunteers":         (0.01, "share of people who help whatever they get for it"),
    "volunteer_hours":    (0.03, "... and how much, as a full-time job"),
    "hearts_take":        (0.3, "share of those with time to spare who help for full pay"),
    "hearts_trust":       (0.15, "what a Heart is worth to someone with no use for it today"),
    "hearts_quality":     (0.8, "hours of care replaced by an hour of help"),
    "hearts_rate":        (1.2, "pay for helping, per full-time job, in months of need"),
    "hearts_running":     (0.5, "cost of matching and accounts, as a share of the pay"),

    # --- falling ill while in work (v0.9.3), only used if `sick_leave` is on ------------------
    "absent_share":       (0.6, "share of their work that people miss when ill or exhausted"),
    "ill_at_work":        (0.25, "how much recovery slows when one goes to work ill"),
    "leave_absent":       (0.03, "extra chance per month of losing the job when away ill"),

    # --- living nature (v0.10), only used if `nature` is on -----------------------------------
    # from 0 (worn out) to 1 (untouched); there are two kinds of it, see nature.py
    "nature_now":         (0.5, "how alive nature is at the start"),
    "nature_room":        (1.0, "what it can give at its best, compared with what we take today"),
    "nature_quick":       (0.3, "how fast waters and pastures recover, share per year"),
    "nature_slow":        (0.05, "how fast forests and soils recover, share per year"),
    "nature_tips":        (0.2, "below this, recovery becomes weaker and weaker"),
    "nature_reach":       (2.0, "the most that can be taken, compared with what nature can bear"),
    "nature_work":        (0.06, "share of the cost of goods that is work to get things from "
                                 "nature"),
    "nature_need":        (0.6, "the least nature that goods can be made with (now = 1)"),
    "swap_work":          (0.2, "extra work to make goods with less nature"),
    "thrift":             (0.01, "how much less nature the same goods take, per year"),
    "weather":            (0.2, "how much good and bad years differ"),
    "misjudge":           (0.2, "how wrong people are about how alive nature is"),
    "official_watch":     (0.5, "chance that officials notice someone who takes too much"),
    "neighbour_watch":    (0.5, "... that neighbours do, if they all keep to the rules"),
    "need_breaks":        (0.3, "how much more tempting it is when one is not secure oneself"),

    # --- trust (v0.11.1) ----------------------------------------------------------------------
    "trust_level":        (0.55, "trust that people tend to come back to, 0 to 1, on average"),
    "trust_return":       (0.04, "how much of the way back they go in a month"),
    "trust_let_down":     (0.02, "share of trust lost in each month without secure basics"),
    "trust_lost_job":     (0.05, "share of trust lost when a job is lost"),
    "trust_checked":      (0.01, "... in each month of having to prove that one searches"),
    "trust_refused":      (0.10, "... when support is withdrawn as a punishment"),
    "trust_betrayed":     (0.30, "... when it comes out that bad news has been hidden"),
    "trust_hard_times":   (0.05, "... by everyone each month, for each person more without work"),
    "trust_spreads":      (0.02, "how much people move towards those around them in a month"),
    "trust_scar":         (0.003, "how much their own level follows what they live through"),
    "stays_away":         (0.40, "share who never ask for support, among those with no trust"),
    "trust_rules":        (0.30, "how much trust moves people to keep to limits on nature"),
    "found_out":          (0.10, "chance each year that hidden news comes out"),

    # --- from one system to another (v0.11.2) ---------------------------------------------------
    "change_errors":      (0.0, "share of new payments that fail at first when rules change"),
    "change_learning":    (0.35, "how much smaller that share becomes with each year"),
    "change_scale":       (0.5, "is a small change less risky than a big one? 0 = no, 1 = in "
                                "proportion"),
    "relief":             (0.0, "share of what people lack that volunteers cover"),
    "relief_reach":       (0.5, "share of those in need who come for such help"),
    "relief_calms":       (0.0, "how much less reform people call for when everyone in need gets "
                                "such help"),

    # --- what institutions see (v0.11) --------------------------------------------------------
    "rosy":               (0.0, "how much officials overestimate nature, most where it is worn"),
    "above_advice":       (0.0, "how much higher limits are set than the advice"),
    "nature_shrinks":     (0.0, "how much less alive nature can be after 20 years (climate)"),
    "quota_filled":       (0.0, "share of a quota that is taken even if there is no need for it"),
    "gov_error":          (0.003, "error in measured unemployment, share of all people"),
    "public_lock":        (0.0, "how much less people in public jobs look for ordinary ones"),
    "recession_depth":    (0.12, "share of jobs that a long recession takes away"),

    # --- paying for nature (v0.10.1), only used with `leaves`, a charge or a restore budget ---
    "appetite_spread":    (0.0, "how much users differ in what they want to take"),
    "pay_pull":           (0.4, "how much full pay for sparing nature counts for a user"),
    "signers_take":       (0.5, "what those who sign up may still take, as part of a fair share"),
    "results_pull":       (0.4, "... if one is paid for results, together with one's neighbours"),
    "overclaim":          (1.0, "how much people exaggerate what they would have taken"),
    "measure_error":      (0.05, "how wrong the yearly measuring of nature is"),
    "leakage":            (0.0, "share of what some spare that others take instead"),
    "charge_response":    (0.35, "how much less nature is used when it costs more to use"),
    "restore_gain":       (0.1, "how much faster nature grows back with 1% of output spent on it"),
    # --- nature and the whole economy (v0.22), only used with `nature_whole` ------------------
    "nature_leaks":       (0.2, "part of what is spared here that is taken in other countries"),
    # --- nature and people (v0.23), 0 = as before --------------------------------------------
    "nature_heals":       (0.0, "how much a living nature near home eases stress and speeds "
                                "recovery"),
}

CHOICES = {
    # --- support for people without enough income -----------------------------------------
    "benefit": 0.0,               # benefit for people without a job, share of need
    # ... and its conditions (without any of them, it is the same as the guarantee below)
    "must_search": True,          # requires approved job search
    "exempt_unwell": False,       # ... but not from people who are ill or exhausted
    "other_ways_count": False,    # ... nor from those with a plan of their own: care, study, art,
                                  #     contemplation, shared work (a participation income)
    "plans_accepted": 1.0,        # share of people whose plans the authorities accept
    "who_decides": "nobody",      # ... or judged by an "official" or by "peers", people nearby
    "strictness": 0.5,            # how much it takes to be accepted (0.5 = about half)
    "review_every": 12,           # months between reviews of an accepted plan
    "sanction_months": 3,         # withdrawn this long after a missed requirement
    "savings_limit": 1.0,         # none with more savings than this (months of need)
    "benefit_wait": 1,            # months to wait for it
    "benefit_paperwork": 0.6,     # how demanding the forms are (0 = automatic, 1 = very)
    "benefit_in_work": False,     # also tops up low pay, not only for people without a job
    # ... unemployment insurance: (up to this month, share of the last pay after tax)
    "insurance": (),              # e.g. ((5, 0.80), (9, 0.70), (14, 0.65))
    "insurance_work": 6,          # months in work needed to qualify (12 gives the full time)
    "insurance_cap": 1.7,         # it never pays more than this (months of need)
    "insurance_after": 0.0,       # lower support for members when it has run out, share of need
    # ... support for people who are ill or exhausted and have no job
    "sick_pay": 0.0,              # share of the last pay after tax (with the same highest amount)
    "sick_floor": 0.0,            # but at least this share of need
    "sick_reviews": 0,            # months between reviews of sick pay (0 = never)
    "sick_refused": 0.0,          # share of them told that they are not ill enough
    "grace_months": 0,            # may be kept this long after getting well
    # ... and for people who fall ill while they have one
    "sick_leave": False,          # do they stay at home when ill? (off: they work as usual)
    "absence_pay": 0.78,          # share of the pay they lose that they get back
    "job_kept_when_ill": True,    # is the job protected meanwhile?
    # ... other kinds of support
    "last_resort": 0.0,           # minimal assistance to the destitute, share of need
    "guarantee": 0.0,             # income guaranteed to everyone, share of need
    "withdrawal": 1.0,            # how fast it shrinks with earnings (0 = basic income)
    "guarantee_first": False,     # other support fills up a basic income (off: comes on top;
                                  # "assistance": only social assistance fills it up)
    "fund_pays": False,           # what everyone owns pays part of it (off: comes on top)
    "care_bonus": 0.0,            # paid for unpaid care, per full-time job, in months of need
    "income_floor": 0.0,          # simple top-up to this share of need
    "housing_allowance": False,   # help with the rent when income is too low
    "housing_provided": False,    # housing in kind for everyone
    "kin_duty": False,            # relatives must help each other
    "index_every": 12,            # months between adjustments of benefits to prices
    # --- housing and health care ----------------------------------------------------------
    "evict_after": float("inf"),  # months of unpaid rent before eviction (inf = never)
    "rehouse": 0.5,               # chance per month that a homeless person is rehoused
    "home_first": False,          # Housing First: a home at once, whatever one's health
    "mend_homes": 0.0,            # share of the poor homes made good each month
    "homes_for_all": False,       # income no longer decides who gets the poor homes
    "care_for_all": True,         # health care for all, or only through a job
    # --- unpaid care ------------------------------------------------------------------------
    "care_needs": False,          # do people have children and relatives to care for?
    "children": True,             # ... children (used to see what they change)
    "first_share": 0.62,          # share of the care at home done by the one who does most
    "leave_share": 0.69,          # ... and of the parental leave
    "leave_pay": 0.0,             # pay during parental leave, share of the last pay after tax
    "preschool": False,           # public preschool from the age of one
    "elder_care": 0.0,            # share of relatives' need for care covered by public care
    "generations": False,         # do children grow up and take over, marked by childhood?
    "child_benefit": 0.0,         # for each child, share of a grown-up's need
    "ownership": False,           # are homes owned by some and let to others, and do people borrow?
    "rents": "regulated",         # follow prices, or the "market", or let at "cost" for no gain
    "public_homes": 0.5,          # share of the homes to let that are public
    "home_follows": 0.0,          # 0: all homes are worth alike; 1: as much more as the pay is more
    "land_tax": 0.0,              # share of what places earn that goes to everyone
    "land_to_all": 1.0,           # ... shared out alike, or kept by the state (0)
    "land_spares": "",            # the tax starts for each home with its next owner: spares the
                                  # "owners" of today, or also their "heirs" (v0.24)
    "land_spares_lets": True,     # ... and also landlords, not only those who own their home
    "land_free": 0.0,             # the part of an average place that is free of tax in every home
                                  # where the owner lives, so that cheap homes are hardly taxed
    "land_cap": 0.0,              # the most that the tax may take of what a household has to live
                                  # on, for the home where they live (0 = no limit)
    "relief_chance": 0.002,       # chance per month of debt relief, for debts enforced for a year
    "relief_months": 60,          # months on a minimum before the rest is written off
    "inheritance": "children",    # savings go to one's "children", or to "all" who turn 20
    "companies": False,           # do companies have machines, investments and owners?
    "company_owners": "few",      # those who buy shares, the "workers", "all", or "mixed":
    "workers_part": 0.5,          # ... the part of each company that those who work there own
    "all_part": 0.5,              # ... and the part that everyone owns (the rest: shares)
    "workers_say": "part",        # does owning half keep half as many jobs, or as many ("full")?
    "pay_follows": 0.0,           # does pay follow what each person makes, with more or fewer
                                  # machines? 1 = fully, so that their share stays the same
    "profit_tax": 0.3,            # tax on what companies pay out
    "top_tax": 0.0,               # extra tax on the part of anybody's pay that is above ...
    "top_from": 1.3,              # ... this many times the average full-time pay
    "estate_tax": 0.0,            # tax on what people leave at 66, above ...
    "estate_free": 12.0,          # ... this much (months of need)
    "land_tax_goal": 0.0,         # if a tax is being raised year by year, everybody knows where it
    "profit_tax_goal": 0.0,       # will end, so homes and shares become cheaper at once ...
    "taxes_grow": 0.0,            # ... in this many years
    "tax_scares": 0.0,            # how much less companies invest if profits are taxed 100% more
    "fund": "",                   # a fund takes over shares for all: "new" shares are given to it,
                                  # they are "bought" with public money, or come from "estates".
                                  # "back": the fund's shares go back to the other owners (v0.18)
    "fund_goal": 0.5,             # ... until all together own this part of the companies
    "fund_workers": 0.0,          # ... and those who work there own this part
    "fund_years": 25,             # ... after this many years (estates: as fast as they come)
    "fund_estates": 0.5,          # ... the part of the shares left at 66 that goes to the fund
    "fund_scares": 0.0,           # ... how much less companies invest until it has reached its goal
    # --- other countries --------------------------------------------------------------------------
    "trade": 0.0,                 # part of what is made that is sold abroad (0 = no trade)
    "krona": "floats",            # what it is worth is set by buyers and sellers, or is "fixed"
    "money_moves": 0.0,           # how much more of their savings people place abroad, in %, when
                                  # they get 0.1 points more there
    "invest_moves": 0.0,          # how much less companies invest, in %, if owners can keep 1% less
                                  # of what a new machine gives than in other countries
    "fear": 0.0,                  # what owners want in extra return for keeping their money here
    "together": False,            # do other countries change their rules in the same way?
    # --- rival ideas about how things work (v0.19); the first value is what we usually assume -----
    "base_moves_pay": 0.0,        # how much of an income guarantee is added to low pay (or taken
                                  # from it, if below 0) by employers
    "rents_take": 0.0,            # how much of what tenants get more than before ends up as rent
    "land_noticed": 1.0,          # how much of a tax on land do buyers of homes think of?
    "slump_size": 1.0,            # how worried people get in a slump, if `sticky` is on
    "sticky": False,              # do prices fall slowly and wages never, so slumps cost jobs?
    "short_work": 0.0,            # share of lost jobs avoided by sharing the work that is left
    "kin_growth": 1.0,            # their need compared with today (an ageing population: more)
    "kin_pay": 0.0,               # pay for time off to care for a relative, share of the pay
    "share_kin": False,           # couples share the care for each other's relatives
    # --- living together ----------------------------------------------------------------------
    "live_together": False,       # do people move in with each other, share a home, and separate?
    "share_money": True,          # ... and pay for each other when one cannot
    "tested_together": False,     # is support counted on what a couple has, or on each person?
    "guarantee_by_need": False,   # is a basic income higher for those who live alone?
    "jg_care": 0.0,               # share of the guaranteed jobs' time spent on such care
    # --- a local currency for care (Hearts) ---------------------------------------------------
    "hearts": False,              # is there one?
    "hearts_to": "everyone",      # handed out alike to "everyone", or to "carers" by need, or
                                  #     to "heavy" carers, for hours beyond eleven a week
    "hearts_amount": 0.02,        # how many, per adult, in full-time jobs (0.05 = 2 hours a week)
    "hearts_money": 1.0,          # share of the helpers' pay that they can get in money
    "hearts_count": True,         # is that pay taken off their support, if they have any?
    "hearts_decay": 0.0,          # share of saved Hearts lost each month
    "hearts_gifts": 0.0,          # share of idle Hearts passed on each month to those in need
    # --- job guarantee ---------------------------------------------------------------------
    "job_guarantee": False,       # a public job for everyone who seeks work
    "jg_wage": 1.2,               # its wage per full-time job, in months of need
    "jg_hours": 0.8,              # its hours (1 = full time)
    "jg_commons": 0.0,            # share of its time spent on commons (rest: essentials)
    "jg_for_unwell": True,        # also for people who are ill or exhausted
    "jg_running": 0.0,            # staff, premises and materials, as a share of the wages
    "jg_is_a_job": True,          # counts as a job for health care and housing (v0.6: no)
    # --- trust ------------------------------------------------------------------------------
    "trust": False,               # does it matter whether people trust those who decide?
    "trust_earned": False,        # no level of their own: trust only follows what they live
                                  # through
    "news": "none",               # bad news about nature: told "open"ly, "vague"ly or "hidden"
    # --- a government that reacts ------------------------------------------------------------
    "public_jobs": "none",        # opened "automatic"ally in bad times, or by the "government"
    "gov_delay": 12,              # how old its figures are, in months
    "gov_every": 6,               # months between its decisions
    "gov_reacts": 0.5,            # new jobs for each person above the usual unemployment
    "gov_waits": 0.0,             # it does nothing below this much extra unemployment
    "gov_build": 6,               # months it takes to start or end projects
    "right_closes": 1,            # months in which jobs opened as a right close again
    # --- taxes and public money --------------------------------------------------------------
    "tax": 0.0,                   # starting tax on earnings
    "tax_rule": "functional",     # "fixed", "balanced" (budget), "functional" (economy), or
                                  # "cycle": balance over some years and debt near an anchor
    "debt_anchor": 0.35,          # ... no more public debt than this, in years of output
    "rule_from": 0,               # month when that rule begins; until then, "functional"
    "budget_cuts": 0.0,           # share of the adjusting done by cutting support, not by taxes
    "support_floor": 0.8,         # ... but never below this share of the support promised
    "tax_steps": 1.0,             # how large steps "functional" taxes take (less = gently)
    "tax_delay": 0,               # months before the government sees how the economy is doing
    "central_bank": False,        # does somebody set interest to keep prices stable? (ownership)
    "tax_max": 0.95,              # the rules never tax more than this (or the starting tax)
    "inflation_target": 0.0017,   # per month: about 2% a year
    "interest": 0.02,             # yearly interest on public debt above inflation; None = none
    # --- commons and scarcity ------------------------------------------------------------------
    "commons": True,              # shared resources can be built
    "commons_members_only": False,   # only contributors may use them
    "materials_first": 0.0,       # share of output reserved for commons before essentials
    "rationing": "equal",         # shortages shared "equal"ly or by "money"
    # --- living nature ----------------------------------------------------------------------------
    "nature": False,              # can it be used up, and recover?
    "nature_rule": "none",        # limits on use, kept by "officials", by "neighbours" or "both"
    "gentle_limits": False,       # do the limits let nature recover slowly?
    "limits_by": "share",         # a "share" of what is there now, or a "quota" for the year
    "limits_delay": 0,            # how old the information behind a quota is, in years
    "limits_average": False,      # is there only one figure for the whole country?
    # ... paying for it
    "leaves": "none",             # reward users for "deeds" (taking less) or for "results"
    "leaves_budget": 0.01,        # at most this share of all output
    "nature_charge": 0.0,         # charge on use, compared with what it costs to take (1 = doubled)
    "charge_to": "everyone",      # shared out alike to "everyone", first used for "leaves", or
                                  # instead of a part of the "tax" on work
    "border": False,              # do goods from abroad pay the charge, too?
    "use_limit": 0.0,             # how much of nature people here may use, wherever it is taken,
                                  # compared with when it began. 0.5 = half as much (0 = no limit)
    "use_years": 25,              # ... reached little by little in so many years
    "use_part": 1.0,              # ... or only a part of the way (see `limits_part`)
    "use_rations": False,         # the same amount for everyone instead of permits with a price
    "limits_part": 1.0,           # how far do the limits go? (0.5: half-way from what is taken)
    "nature_whole": False,        # do machines and what is sold abroad take from nature, too?
    "buys_raw": True,             # ... then raw materials can be bought abroad, if they must
    "restore_budget": 0.0,        # share of output spent on paid work to restore nature
    # --- automation -----------------------------------------------------------------------------
    "automation": 0.0,            # productivity gain by the end of the run
    "automation_months": 120,     # months over which it arrives (after the first two years)
    "automation_to": "none",      # "owners", "wages", "prices", "dividend" or "hours"
    # --- what is enough (v0.26) ------------------------------------------------------------------
    "gains": 0.0,                 # how much more people make each hour, a year (0.015 = 1.5%)
    "gains_as_time": 0.0,         # part of it that is taken as a shorter working week for all
    "wants": "none",              # "still": enough stays where it was; "move": it follows, see
                                  # wants.py; "none": more is always better, as before v0.26
    "wants_used": 0.42,           # how much what is enough follows what one has ...
    "wants_seen": 0.19,           # ... and what those nearby who have more have
    "wants_shown": 0.05,          # how much more people want because of what they are shown ...
    "wants_unsafe": 0.10,         # ... and when they have not been secure lately
    "wants_filled": 0.0,          # how much less they want with twice as much joy in nature
    "wants_still": 0.0,           # share of people for whom what is enough does not move
    "wants_years": 4.0,           # years it takes to get used to more ...
    "wants_let_go": 0.5,          # ... and how fast people get used to less, compared with more
    # --- how people respond to security ----------------------------------------------------------
    "character": "plural",        # "pessimistic", "plural" or "optimistic", see people.py
    "health_wears_slower": False, # stress does less harm the worse one's health already is
    "search_push": 0.0,           # do search requirements work? 1.0 = twice the chance of a job
}

_PROTECTED = {"evict_after": float("inf"), "care_for_all": True, "rehouse": 0.5}
SOCIETIES = {
    "Means-tested": {"benefit": 0.65, "evict_after": 2.0, "care_for_all": False,
                     "rehouse": 0.03},
    "Swedish-like": {"insurance": ((5, 0.80), (9, 0.70), (14, 0.65)), "insurance_after": 0.60,
                     "sick_pay": 0.78, "sick_floor": 0.70,
                     "benefit": 0.95, "savings_limit": 0.2, "exempt_unwell": True,
                     "sanction_months": 0, "benefit_in_work": True,
                     "evict_after": 3.0, "care_for_all": True, "rehouse": 0.05},
    "Family": {"last_resort": 0.30, "kin_duty": True, "evict_after": 4.0,
               "care_for_all": True, "rehouse": 0.03},
    "Top-up": {**_PROTECTED, "guarantee": 0.95, "withdrawal": 1.0},
    "Taper": {**_PROTECTED, "guarantee": 0.95, "withdrawal": 0.5},
    "Basic income": {**_PROTECTED, "guarantee": 0.95, "withdrawal": 0.0},
    "Partial basic income": {**_PROTECTED, "guarantee": 0.60, "withdrawal": 0.0},
    "Services and floor": {**_PROTECTED, "guarantee": 0.60, "withdrawal": 1.0,
                           "housing_provided": True},
}


class Settings:
    """All numbers and choices for one simulated society.

    Settings("Basic income", tax=0.3) starts from the defaults, applies the society's choices
    and then your own changes. A misspelled name is an error, not silently ignored."""

    def __init__(self, society=None, **changes):
        values = {name: value for name, (value, _) in NUMBERS.items()}
        values.update(CHOICES)
        values.update(SOCIETIES[society] if society else {})
        unknown = set(changes) - set(values)
        if unknown:
            raise KeyError(f"unknown setting(s): {', '.join(sorted(unknown))}")
        values.update(changes)
        self.__dict__.update(values)

    def with_changes(self, **changes):
        new = Settings()
        new.__dict__.update(self.__dict__)
        unknown = set(changes) - set(new.__dict__)
        if unknown:
            raise KeyError(f"unknown setting(s): {', '.join(sorted(unknown))}")
        new.__dict__.update(changes)
        return new
