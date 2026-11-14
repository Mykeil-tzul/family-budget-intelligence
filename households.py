"""Fictional households for the public FamilyOS demo."""
from datetime import timedelta

PRESETS = {
    "Childcare years": dict(adults=2, children=2, dependents=0, income=6000, bills=3600,
                            savings=800, cushion=500, opening=1280, limits=(650, 180, 100, 220, 150),
                            bill=750, paycheck=3000, payday=6),
    "Variable income": dict(adults=1, children=1, dependents=0, income=3800, bills=2450,
                            savings=300, cushion=400, opening=950, limits=(440, 100, 80, 180, 130),
                            bill=700, paycheck=1600, payday=12),
    "College on the horizon": dict(adults=2, children=1, dependents=1, income=7500, bills=4050,
                                   savings=1400, cushion=1000, opening=2600,
                                   limits=(750, 240, 160, 280, 200), bill=900, paycheck=3750, payday=7),
}


def sample_records(preset, today):
    values = PRESETS[preset]
    transactions = [
        dict(date=today.isoformat(), description="Sample groceries", category="Groceries", amount=8600),
        dict(date=today.isoformat(), description="Sample coffee", category="Dining", amount=1250),
    ]
    events = [
        dict(label="Scheduled bill", date=(today + timedelta(days=2)).isoformat(), amount=-values["bill"] * 100),
        dict(label="Next paycheck", date=(today + timedelta(days=values["payday"])).isoformat(),
             amount=values["paycheck"] * 100),
    ]
    return transactions, events
