"""Portable workspace and spending breakdowns."""
from collections import defaultdict
from datetime import date, timedelta
import json

from planner import CATEGORIES

AMOUNTS = ("income", "bills", "savings", "cushion", "opening", *(f"limit-{name}" for name in CATEGORIES))
COUNTS = ("adults", "children", "dependents")


def period_bounds(day, period):
    if period == "Daily":
        return day, day
    if period == "Weekly":
        start = day - timedelta(days=day.weekday())
        return start, start + timedelta(days=6)
    start = day.replace(day=1)
    next_month = (start + timedelta(days=32)).replace(day=1)
    return start, next_month - timedelta(days=1)


def spending_breakdown(transactions, start, end):
    categories = dict.fromkeys(CATEGORIES, 0)
    daily = defaultdict(int)
    count = 0
    for item in transactions:
        if item["category"] in categories and start.isoformat() <= item["date"] <= end.isoformat():
            categories[item["category"]] += item["amount"]
            daily[item["date"]] += item["amount"]
            count += 1
    return categories, dict(sorted(daily.items())), count


def encode_workspace(settings, transactions, events):
    return json.dumps(dict(version=1, settings=settings, transactions=transactions, events=events), indent=2)


def decode_workspace(text):
    try:
        payload = json.loads(text)
        if payload["version"] != 1:
            raise ValueError
        plan = payload["settings"]
        settings = {key: plan[key] for key in (*AMOUNTS, *COUNTS)}
        if any(type(n) is not int or not (-100_000_000 if key == "opening" else 0) <= n <= 100_000_000
               for key, n in settings.items()):
            raise ValueError
        for key in ("budget_date", "calendar_start"):
            settings[key] = date.fromisoformat(plan[key])
        horizon = plan["calendar_horizon"]
        if type(horizon) is not int or not 7 <= horizon <= 90:
            raise ValueError
        settings["calendar_horizon"] = horizon

        def clean_records(key, description_field):
            records = payload[key]
            if not isinstance(records, list) or len(records) > 20000:
                raise ValueError
            result = []
            for row in records:
                description = row[description_field]
                amount = row["amount"]
                when = date.fromisoformat(row["date"]).isoformat()
                if not isinstance(description, str) or not description.strip() or len(description) > 2000:
                    raise ValueError
                if type(amount) is not int or abs(amount) > 10_000_000_000:
                    raise ValueError
                record = {"date": when, description_field: description, "amount": amount}
                if key == "transactions":
                    if row["category"] not in (*CATEGORIES, "Transfer"):
                        raise ValueError
                    record["category"] = row["category"]
                result.append(record)
            return result

        return settings, clean_records("transactions", "description"), clean_records("events", "label")
    except (ValueError, TypeError, KeyError) as error:
        raise ValueError("This file is not a valid FamilyOS workspace backup.") from error
