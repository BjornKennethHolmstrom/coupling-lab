"""A place to play. Change the settings below, run `python3 try_it.py`, see what happens.

All societies, choices and numbers are listed in coupling/settings.py.
"""
from coupling.measure import follow, warmed_up
from coupling.settings import Settings

YEARS = 10

societies = {
    "means-tested": Settings("Means-tested"),
    "means-tested + job guarantee": Settings("Means-tested", job_guarantee=True),
    "basic income, 30% tax": Settings("Basic income", tax_rule="fixed", tax=0.30),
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
