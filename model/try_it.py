"""A place to play. Change the settings below, run `python3 try_it.py`, see what happens.

All societies, choices and numbers are listed in coupling/settings.py. The numbers used here are
one combination that fits Sweden and six real trials (see calibrate.py and who_decides.py).
"""
from calibrate import REPAIRED
from coupling.measure import follow, warmed_up
from coupling.settings import Settings
from who_decides import fitting

YEARS = 10
SWEDEN = {**fitting(1)[0][0], **REPAIRED, "productivity": 2.0, "tax": 0.05}

societies = {
    "Swedish-like": Settings("Swedish-like", **SWEDEN),
    "stricter: ill people must search too": Settings("Swedish-like", **{
        **SWEDEN, "exempt_unwell": False, "sanction_months": 3}),
    "Swedish-like + job guarantee": Settings("Swedish-like", **SWEDEN, job_guarantee=True),
}

for name, settings in societies.items():
    notes = follow(warmed_up(settings), 12 * YEARS)
    print(f"\n{name}")
    print("  year   secure   shortfall   in work   prices   tax   commons")
    for year in range(1, YEARS + 1):
        months = slice(12 * year - 12, 12 * year)
        print(f"  {year:>4}{notes['secure'][months].mean():>9.0%}"
              f"{notes['shortfall'][months].mean():>12.1%}"
              f"{notes['employed'][months].mean():>10.0%}{notes['price'][12 * year - 1]:>9.2f}"
              f"{notes['tax'][months].mean():>6.0%}{notes['commons'][months].mean():>10.1%}")
