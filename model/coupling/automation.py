"""Automation raises productivity step by step. Who gets the gain is a choice."""


def update(w):
    s = w.s
    months = w.month - 24                    # the first two years are a warm-up
    g = s.automation * min(1.0, max(0.0, months / s.automation_months)) if s.automation else 0.0
    to = s.automation_to
    w.auto_level = g
    w.auto_wages = 1 + g if to == "wages" else 1.0            # higher pay
    w.auto_hours = 1 / (1 + g) if to == "hours" else 1.0      # shorter hours, same pay
    w.auto_prices = 1 / (1 + g) if to == "prices" else 1.0    # cheaper goods
    # gains that go to owners are partly saved, so demand and jobs shrink
    w.auto_demand = (1 + g * (1 - s.owner_saving)) / (1 + g) if to == "owners" else 1.0
