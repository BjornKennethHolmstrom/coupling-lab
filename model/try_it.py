"""A place to play. Change the settings below, run `python3 try_it.py`, see what happens.

All societies, choices and numbers are listed in coupling/settings.py. The numbers used here are
one combination that fits Sweden and six real trials (see sick_pay.py).
"""
from coupling.measure import follow, warmed_up
from sick_pay import NONE, build, fitting

YEARS = 10
NUMBERS = fitting(1)[0]

societies = {
    "Swedish-like": build(NUMBERS),
    "stricter: ill people must search too": build(NUMBERS, exempt_unwell=False,
                                                  sanction_months=3),
    "without preschool": build(NUMBERS, preschool=False),
    "without sick pay": build(NUMBERS, **NONE),
    "living nature without limits": build(NUMBERS, nature=True, nature_room=0.7),
    "... and with neighbours who set them": build(NUMBERS, nature=True, nature_room=0.7,
                                                  nature_rule="neighbours"),
    "Swedish-like + job guarantee": build(NUMBERS, job_guarantee=True),
    "Swedish-like, little trust": build(NUMBERS, trust=True, trust_level=0.3),
    "limits, but ten years late": build(NUMBERS, nature=True, nature_room=0.7,
                                        nature_rule="officials", limits_by="quota",
                                        limits_delay=10),
}

for name, settings in societies.items():
    notes = follow(warmed_up(settings), 12 * YEARS)
    print(f"\n{name}")
    print("  year   secure   shortfall   in work   prices   tax   commons   nature")
    for year in range(1, YEARS + 1):
        months = slice(12 * year - 12, 12 * year)
        print(f"  {year:>4}{notes['secure'][months].mean():>9.0%}"
              f"{notes['shortfall'][months].mean():>12.1%}"
              f"{notes['employed'][months].mean():>10.0%}{notes['price'][12 * year - 1]:>9.2f}"
              f"{notes['tax'][months].mean():>6.0%}{notes['commons'][months].mean():>10.1%}"
              + (f"{notes['nature'][months].mean():>9.0%}" if settings.nature else "        -"))
