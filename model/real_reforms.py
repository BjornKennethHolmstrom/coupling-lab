"""Seventeen real reforms: what could be seen in the first two years, and how did it go? (v0.11.3)

    python3 real_reforms.py

The list and the questions were fixed before the first years were looked up (PREDICTIONS_v0113.md).
Claude did the coding alone, from what the sources say, and knew roughly how most of them ended.
So this shows what a sign would have said. It is no proof that the sign works.
Every case was checked against its sources again after v0.11.3. DESIGN_LOG.md lists what changed.
"""

# trend: how the worst thing had moved by the end of year two, or when the reform was undone
EASED, WORSE, UNKNOWN = "eased", "got worse", "not known"
# result: on the reform's own main aim, after four years or more
GOOD, BAD, SPLIT, NEVER = "worked", "did not work", "disputed", "never known"

REFORMS = [
    dict(name="Health insurance for all, Taiwan 1995", kept="kept", trend=EASED, result=GOOD,
         early="25-40% satisfied in the first half year, 60% after one year, 70-80% after two",
         later="deaths that care can prevent fell by 6% a year in 1996-99, against 4% before 1993 "
               "and almost nothing in 1993-96; the study cannot prove the cause",
         sources=["https://www.help.senate.gov/download/yeh1",
                  "https://doi.org/10.1186/1472-6963-10-225"]),
    dict(name="Health care for all, Thailand 2001", kept="kept", trend=UNKNOWN, result=GOOD,
         early="no figures on early trouble found; poorer provinces soon lost their higher infant "
               "mortality", later="the difference stayed away",
         sources=["https://doi.org/10.1257/app.6.1.91"]),
    dict(name="Health insurance for the uninsured, Mexico 2004", kept="undone after 16 years",
         trend=UNKNOWN, result=GOOD,
         early="after ten months less ruinous costs, but no effect on health",
         later="infant deaths in poor municipalities down by a tenth, clear after three years",
         sources=["https://gking.harvard.edu/files/pubpolforpoor.pdf",
                  "https://doi.org/10.3368/jhr.58.3.1117-9157R2",
                  "https://doi.org/10.7189/jogh.13.06044"]),
    dict(name="Protection against high care costs, USA 1988", kept="undone after 17 months",
         trend=WORSE, result=NEVER,
         early="the expected cost of the medicines part doubled in a year; the old, who were to "
               "pay, turned against it", later="undone before most of it had begun",
         sources=["https://apps.dtic.mil/sti/pdfs/ADA343410.pdf",
                  "https://webarchive.library.unt.edu/eot2008/20090112135413/"
                  "https://www.cbo.gov/doc.cfm?index=6778"]),
    dict(name="Health insurance marketplaces, USA 2013", kept="kept", trend=EASED, result=GOOD,
         early="six people managed to enrol on the first day, about 8 million in six months",
         later="fewer adults without insurance",
         sources=["https://www.npr.org/transcripts/257398910",
                  "https://commonwealthfund.org/publications/issue-briefs/2016/dec/"
                  "how-much-factor-affordable-care-act-declining-uninsured-rate"]),
    dict(name="Cash to everyone, Iran 2010", kept="kept, but worth half after five years",
         trend=WORSE, result=SPLIT,
         early="about a third more was paid out than came in, and the gap was filled with new "
               "money; prices rose at a pace of 40% a year in the first months, against 15-20% "
               "before (sanctions added to it from 2012)",
         later="10% were poor in 2009, 5% in 2011 and 2012; by one estimate two fifths of the gain "
               "was gone after five years, as prices rose",
         sources=["https://theforum.erf.org.eg/?p=11497",
                  "https://econpapers.repec.org/paper/tulceqwps/68.htm",
                  "https://erf.org.eg/app/uploads/2015/12/PP13_2014.pdf"]),
    dict(name="Cash to everyone, Mongolia 2010", kept="undone after two and a half years",
         trend=WORSE, result=SPLIT,
         early="twice as much was paid out as the mines brought in, then more; foreign public debt "
               "rose from 31 to 48% of GDP in two years",
         later="poverty fell while it lasted; now only children get money",
         sources=["https://s3.amazonaws.com/rgi-documents/"
                  "0744e3abafa11c28ba597206418a67c0aea56aa5.pdf"]),
    dict(name="Child benefit 500+, Poland 2016", kept="kept", trend=UNKNOWN, result=SPLIT,
         early="2-3 of 100 mothers left the labour market in the first year",
         later="relative child poverty fell from 21 to 15% in two years; births at most a little",
         sources=["https://doi.org/10.1787/1a30745e-en",
                  "https://www.ifo.de/DocDL/dice-report-2019-3-myck-trzci%C5%84ski-october_0.pdf"]),
    dict(name="Universal Credit, Britain 2013", kept="kept", trend=UNKNOWN, result=SPLIT,
         early="so slow to spread that little could be seen in two years; in January 2017 almost "
               "half of the first payments were late or not in full, in February 2020 one in ten",
         later="more distress among the unemployed; more people paid late in 2019 than in 2017, "
               "since many more applied",
         sources=["https://doi.org/10.1016/S2468-2667(20)30026-8",
                  "https://www.nao.org.uk/press-releases/"
                  "universal-credit-getting-to-first-payment/"]),
    dict(name="Congestion charge, Stockholm 2006", kept="kept", trend=EASED, result=GOOD,
         early="34% for it just before it began, 53% after four months, 65% at the end of the "
               "second year", later="traffic fell by about a fifth and stayed there",
         sources=["https://www.transportportal.se/swopec/CTS2014-1.pdf"]),
    dict(name="Carbon tax, British Columbia 2008",
         kept="undone for consumers after almost 17 years",
         trend=UNKNOWN,
         result=GOOD, early="most were against it at first; known to have turned after three years",
         later="emissions 5-15% lower than they would have been, the economy hardly affected",
         sources=["https://doi.org/10.1016/j.enpol.2015.08.011", "https://news.gov.bc.ca/32174"]),
    dict(name="Tax on saturated fat, Denmark 2011", kept="undone after 15 months", trend=UNKNOWN,
         result=SPLIT, early="few defended it, and many said that it harmed the economy",
         later="shown afterwards: 4% less saturated fat eaten; but one study finds that the main "
               "aim was income for the state",
         sources=["https://doi.org/10.1038/ejcn.2014.224",
                  "https://doi.org/10.1038/ejcn.2016.6"]),
    dict(name="Tax cuts, Kansas 2012", kept="undone after five years", trend=WORSE, result=BAD,
         early="income tax was a quarter below that of comparable states in the first budget year, "
               "almost half below in the second and third",
         later="no more jobs than in comparable states",
         sources=["https://jesmccloskey.github.io/pdf/mccloskey_kstax.pdf",
                  "https://hayes.camden.rutgers.edu/files/kansas_paper.pdf"]),
    dict(name="Ban on chemical fertiliser, Sri Lanka 2021", kept="undone after seven months",
         trend=WORSE, result=BAD,
         early="there was not enough organic fertiliser to replace what was banned; the rice "
               "harvest that followed was a third to a half smaller",
         later="rice had to be imported",
         sources=["https://doi.org/10.1007/s12571-025-01528-6",
                  "https://cgspace.cgiar.org/items/1b93d87d-d6b6-4acd-8d58-6a71a9606fb7"]),
    dict(name="Drug possession no longer a crime, Oregon 2021", kept="undone after three "
         "and a half years", trend=WORSE, result=SPLIT,
         early="overdose deaths rose by 41% in a year, 13% in the whole country",
         later="an early study blamed the law; a later one, which counted fentanyl, arriving at "
               "the same time, found no link to the law",
         sources=["https://doi.org/10.1001/jamanetworkopen.2024.31612",
                  "https://www.scientificamerican.com/article/"
                  "did-decriminalizing-drugs-such-as-fentanyl-cause-opioid-overdose-increase/"]),
    dict(name="170,000 lose their health insurance, Tennessee 2005", kept="kept", trend=WORSE,
         result=SPLIT,
         early="the share without insurance rose by 3 percentage points at first and by 5 in the "
               "following year; deaths no more common after two years",
         later="less care; studies disagree about jobs; 10% more deaths after ten years, though a "
               "comparison group shows the same, so the cause is uncertain",
         sources=["https://doi.org/10.3386/w24899", "https://www.nber.org/papers/w19220.pdf",
                  "https://cdn.jsdelivr.net/gh/samuelarenberg/sam-arenberg-public@release/"
                  "tenncare_mortality.pdf"]),
    dict(name="Work required for health insurance, Arkansas 2018", kept="stopped by a court after "
         "ten months", trend=WORSE, result=BAD,
         early="18,000 lost their insurance in seven months", later="no more people in work",
         sources=["https://doi.org/10.1377/hlthaff.2020.00538"]),
]


def report(out=print):
    out("SEVENTEEN REAL REFORMS")
    for r in REFORMS:
        out(f"  {r['name']}\n    first years: {r['trend']}. {r['early']}\n"
            f"    later: {r['result']}. {r['later']} ({r['kept']})")
    out("\nHOW THE FIRST YEARS WENT, AND HOW IT TURNED OUT")
    results = [GOOD, SPLIT, BAD, NEVER]
    out(f"  {'':<14}" + "".join(f"{x:<14}" for x in results))
    for trend in (EASED, WORSE, UNKNOWN):
        out(f"  {trend:<14}" + "".join(
            f"{sum(r['trend'] == trend and r['result'] == x for r in REFORMS):<14}"
            for x in results))


if __name__ == "__main__":
    report()
