"""Deterministic household planning tools."""
import csv
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation

CATEGORIES = ("Groceries", "Dining", "Clothes", "Transport", "Other")
ACCOUNTS = ("401(k)", "Roth IRA", "529", "Other")


def cents(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or abs(amount) > 10**9 or amount != amount.quantize(Decimal(".01")):
            raise ValueError("Enter a dollar amount with up to two decimal places.")
        return int(amount * 100)
    except InvalidOperation as error:
        raise ValueError("Invalid dollar amount.") from error


def dollars(value):
    return f"${value / 100:,.2f}"


def month_summary(plan, transactions, month):
    spent = dict.fromkeys(CATEGORIES, 0)
    actual = 0
    for row in transactions:
        if row["date"][:7] != month or row["category"] == "Transfer":
            continue
        actual += row["amount"]
        spent[row["category"]] += row["amount"]
    flexible = sum(max(plan["limits"][name], spent[name]) for name in CATEGORIES)
    committed = plan["bills"] + plan["savings"]
    return {
        "spent": spent, "actual": actual,
        "remaining": {name: plan["limits"][name] - spent[name] for name in CATEGORIES},
        "forecast": flexible + committed,
        "surplus": plan["income"] - flexible - committed,
    }


def purchase_check(plan, transactions, month, category, amount):
    current = month_summary(plan, transactions, month)
    after = month_summary(plan, [
        *transactions, {"date": month + "-01", "category": category, "amount": amount},
    ], month)
    return after["remaining"][category], after["surplus"], current["surplus"]


def cash_projection(opening, events, start, end):
    balance = low = opening
    rows = []
    for day in sorted({event["date"] for event in events if start <= event["date"] <= end}):
        balance += sum(event["amount"] for event in events if event["date"] == day)
        low = min(low, balance)
        rows.append({"Date": day, "Projected cash": balance / 100})
    return balance, low, rows


def growth(balance, monthly, years, annual, inflation):
    value = float(balance)
    monthly_rate = (1 + annual / 100) ** (1 / 12) - 1
    for _ in range(years * 12):
        value = value * (1 + monthly_rate) + monthly
    return round(value), round(value / (1 + inflation / 100) ** years)


def goal_monthly(target, saved, months):
    return (max(0, target - saved) + months - 1) // months


def import_transactions(text):
    reader = csv.DictReader(io.StringIO(text))
    if not {"date", "description", "amount", "category"}.issubset(reader.fieldnames or ()):
        raise ValueError("CSV needs date, description, amount, and category columns.")
    rows = []
    for index, row in enumerate(reader, 2):
        try:
            day = date.fromisoformat(row["date"]).isoformat()
            category = row["category"].strip().title()
            if category not in (*CATEGORIES, "Transfer"):
                raise ValueError("Unknown category")
            description = row["description"].strip()
            if not description:
                raise ValueError("Missing description")
            rows.append(dict(date=day, description=description, category=category, amount=cents(row["amount"])))
        except (ValueError, AttributeError, TypeError) as error:
            raise ValueError(f"CSV row {index}: {error}") from error
    return rows


def route(question):
    """Interpret a bounded set of conversational requests locally."""
    prompt = question.lower()
    amount = re.search(r"(?<![-\w])\$(\d{1,9}(?:\.\d{1,2})?)(?![\d.,])", prompt)
    category = next((name for name in CATEGORIES if name.lower() in prompt), None)
    if "coffee" in prompt:
        category = "Dining"
    if amount and re.search(r"\b(log|spent|record|bought)\b", prompt) and category:
        return "draft", category, cents(amount[1])
    if amount and category:
        return "purchase", category, cents(amount[1])
    if amount and "childcare" in prompt:
        return "childcare", "", cents(amount[1])
    if any(word in prompt for word in ("budget", "month", "spending", "left")):
        return "summary", "", 0
    return "help", "", 0


def purchase_outlook(plan, transactions, month, category, amount, *, opening, events, start, end, day):
    remaining, monthly_room, prior_room = purchase_check(plan, transactions, month, category, amount)
    cash_low = None
    if start <= day <= end:
        _, cash_low, _ = cash_projection(
            opening, [*events, {"date": day, "amount": -amount}], start, end,
        )
    return remaining, monthly_room, prior_room, cash_low
