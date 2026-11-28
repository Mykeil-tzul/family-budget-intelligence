"""FamilyOS budget workspace with session-scoped household inputs."""
from base64 import b64encode
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
import csv
import io

import streamlit as st

from households import PRESETS, sample_records
from workspace import AMOUNTS, COUNTS, decode_workspace, encode_workspace, period_bounds, spending_breakdown
from planner import (
    ACCOUNTS, CATEGORIES, cash_projection, cents, dollars, goal_monthly, growth,
    import_transactions, month_summary, purchase_outlook, route,
)

st.set_page_config(page_title="FamilyOS", page_icon="🏠", layout="wide")
st.html("""
<style>
.family-hero {
  background: linear-gradient(110deg, #133c31 4%, #175848 65%, #3f7561);
  padding: 1.35rem clamp(1rem, 4vw, 2rem); border-radius: 1.25rem;
}
.family-hero h1 { color: #fff9e5; padding: 0; margin-bottom: .3rem; }
.family-hero p { color: #d7efe1; margin: 0; }
[data-testid="stTabs"] [role="tab"] { padding-inline: .85rem; min-height: 3rem; }
.family-section {
  display: grid; grid-template-columns: 3fr 2fr; align-items: stretch;
  overflow: hidden; border: 1px solid #d3e5d9; border-radius: 1rem;
  background: #edf5ef; color: #18372f;
}
.family-section div { padding: 1rem clamp(1rem, 3vw, 1.5rem); align-self: center; }
.family-section h2 { margin: 0 0 .3rem; padding: 0; font-size: clamp(1.2rem, 3vw, 1.65rem); }
.family-section p { margin: 0; }
.family-section img { display: block; width: 100%; height: 100%; max-height: 9.5rem; object-fit: cover; }
@media (max-width: 600px) {
  .family-section { grid-template-columns: 1fr; }
  .family-section img { height: 6.5rem; }
}
[data-testid="stMetric"] {
  padding: .85rem 1rem; border: 1px solid #d3e5d9; border-radius: 1rem;
  background: #f0f7ef;
}
[data-testid="stMetricValue"] { font-size: clamp(1.1rem, 2.2vw, 2rem); }
</style>
<header class="family-hero">
  <h1>🏡 FamilyOS</h1>
  <p>See what fits your budget today and what you can set aside for tomorrow.</p>
</header>
""")
ASSETS = Path(__file__).resolve().parent / "assets"


@lru_cache(maxsize=4)
def section_photo(name):
    return b64encode((ASSETS / f"{name}.jpg").read_bytes()).decode()


def section_intro(photo, title, description):
    st.html(f"""
    <div class="family-section">
      <div><h2>{title}</h2><p>{description}</p></div>
      <img src="data:image/jpeg;base64,{section_photo(photo)}" alt="">
    </div>
    """)


today = date.today()
state = st.session_state


def load_household():
    preset = state["household_picker"]
    values = PRESETS[preset]
    for key in ("adults", "children", "dependents", "income", "bills", "savings", "cushion", "opening"):
        state[key] = values[key]
    for category, limit in zip(CATEGORIES, values["limits"]):
        state[f"limit-{category}"] = limit
    state["budget_date"] = today
    state["calendar_start"] = today
    state["calendar_horizon"] = 30
    state.transactions, state.events = sample_records(preset, today)
    state.messages = []
    state.pop("draft", None)
    state["active_household"] = preset


def start_blank():
    for key in AMOUNTS:
        state[key] = 0
    state.update(adults=1, children=0, dependents=0, budget_date=today, calendar_start=today,
                 calendar_horizon=30, transactions=[], events=[], messages=[], active_household="My workspace")
    state.pop("draft", None)


def restore_workspace():
    uploaded = state.get("backup_file")
    try:
        if uploaded is None or uploaded.size > 5_000_000:
            raise ValueError("Choose a FamilyOS JSON backup under 5 MB.")
        settings, transactions, events = decode_workspace(uploaded.getvalue().decode("utf-8-sig"))
    except ValueError as error:
        state["backup_error"] = str(error)
        return
    state.update(settings)
    state.update(transactions=transactions, events=events, messages=[], active_household="My workspace")
    state.pop("draft", None)
    state.pop("backup_error", None)


if "active_household" not in state:
    state["household_picker"] = next(iter(PRESETS))
    load_household()

# Preserve household values even when a form reruns before later tab widgets render.
# Streamlit otherwise cleans up widget-owned keys that were not reached this run.
for persistent_key in (*AMOUNTS, *COUNTS, "budget_date", "calendar_start", "calendar_horizon"):
    state[persistent_key] = state[persistent_key]

with st.sidebar:
    st.header("Household plan")
    st.info("Use a sample online. For personal financial records, run FamilyOS on your own computer.")
    st.button("Start my own plan", on_click=start_blank, help="Replaces the current plan and all session records.")
    with st.expander("Save or restore a workspace"):
        settings = {key: state[key] for key in (*AMOUNTS, *COUNTS, "calendar_horizon")}
        settings.update(budget_date=state.budget_date.isoformat(), calendar_start=state.calendar_start.isoformat())
        st.download_button("Save workspace JSON", encode_workspace(settings, state.transactions, state.events),
                           "familyos-workspace.json", "application/json")
        st.file_uploader("Workspace backup", type="json", key="backup_file")
        st.button("Restore workspace", on_click=restore_workspace,
                  help="Replaces the current plan and records. Select a backup first.")
        if state.get("backup_error"):
            st.error(state["backup_error"])
        st.caption("This file includes your financial figures. Keep it somewhere private.")
    st.selectbox("Try a household", list(PRESETS), key="household_picker")
    st.button("Load sample household", on_click=load_household,
              help="Replaces this session’s budget, ledger, cash events, and chat.")
    adults = st.number_input("Adults", min_value=0, max_value=100000000, key="adults")
    children = st.number_input("Children", min_value=0, max_value=100000000, key="children")
    dependents = st.number_input("Other dependents", min_value=0, max_value=100000000, key="dependents")
    chosen = st.date_input("Budget date", key="budget_date")
    month = chosen.strftime("%Y-%m")
    income = st.number_input("Monthly take-home pay", min_value=0, max_value=100000000, key="income")
    bills = st.number_input("Monthly bills and debt payments", min_value=0, max_value=100000000, key="bills")
    savings = st.number_input("Planned monthly savings and investing", min_value=0, max_value=100000000, key="savings")
    cushion = st.number_input("Minimum cash cushion", min_value=0, max_value=100000000, key="cushion")
    with st.expander("Monthly category limits"):
        limits = {name: cents(st.number_input(name, min_value=0, max_value=100000000, key=f"limit-{name}"))
                  for name in CATEGORIES}

plan = dict(income=cents(income), bills=cents(bills), savings=cents(savings), limits=limits)
transactions = st.session_state.transactions
summary = month_summary(plan, transactions, month)


def check_purchase(category, amount):
    start = state.calendar_start
    end = start + timedelta(days=state.calendar_horizon - 1)
    return purchase_outlook(
        plan, transactions, month, category, amount, opening=cents(state.opening),
        events=state.events, start=start.isoformat(), end=end.isoformat(), day=chosen.isoformat(),
    )

budget, cash, goals, assistant = st.tabs(
    ["💳 Budget & spending", "📅 Cash calendar", "🌱 Goals & accounts", "💬 Planner chat"]
)
with budget:
    section_intro("budget", "Your budget at a glance",
                  "Check what’s left this month, try a purchase, or log what you spent.")
    members = adults + children + dependents
    st.caption(f"{state.active_household} · {chosen:%B %Y} · {members} household member{'s' if members != 1 else ''}")
    for card, (label, value) in zip(st.columns(4), [
        ("Take-home pay", plan["income"]), ("Flexible spending so far", summary["actual"]),
        ("Planned outflow", summary["forecast"]), ("Left in the plan", summary["surplus"]),
    ]):
        card.metric(label, dollars(value))
    if summary["surplus"] < 0:
        st.warning("The current plan allocates more than this month’s take-home pay.")
    else:
        st.caption("Left in the plan accounts for bills, savings, and the larger of planned or actual spending in each category.")

    st.subheader("☕ Can we afford it?")
    purchase_col, category_col = st.columns(2)
    purchase = purchase_col.number_input("Proposed purchase ($)", min_value=0.0, max_value=1000000.0,
                                         value=18.0, step=1.0, format="%.2f")
    purchase_category = category_col.selectbox("Spending category", CATEGORIES, index=1)
    remaining, after_room, before_room, cash_low = check_purchase(purchase_category, cents(purchase))
    left, right, timing = st.columns(3)
    left.metric(f"{purchase_category} left after purchase", dollars(remaining))
    right.metric("Monthly room after purchase", dollars(after_room),
                 delta=dollars(after_room - before_room))
    timing.metric("Lowest cash after purchase", dollars(cash_low) if cash_low is not None else "Outside calendar")
    if after_room < 0:
        st.error("The monthly plan would be short after this purchase.")
    elif remaining < 0:
        st.warning(f"This purchase puts {purchase_category.lower()} over its limit.")
    elif cash_low is not None and cash_low < cents(cushion):
        st.warning(f"The month balances, but checking falls {dollars(cents(cushion) - cash_low)} below your cushion.")
    elif cash_low is None:
        st.info("The category and monthly plan fit. Add this date to the cash calendar to check whether checking can cover it.")
    else:
        st.success("This fits your category limit, monthly plan, and cash cushion.")
    st.caption("Cash timing assumes you pay from checking on the budget date and uses the bills and paychecks in your calendar.")

    st.subheader("Category spending")
    category_chart = {
        "Category": list(CATEGORIES),
        "Logged": [summary["spent"][name] / 100 for name in CATEGORIES],
        "Limit": [limits[name] / 100 for name in CATEGORIES],
    }
    st.bar_chart(category_chart, x="Category", y=["Logged", "Limit"], stack=False,
                 color=["#087F71", "#D6A955"], y_label="Dollars")
    st.dataframe([{"Category": name, "Limit": dollars(limits[name]),
                   "Spent": dollars(summary["spent"][name]), "Remaining": dollars(summary["remaining"][name])}
                  for name in CATEGORIES], hide_index=True)
    st.subheader("Spending by day, week or month")
    period = st.radio("Breakdown period", ["Daily", "Weekly", "Monthly"], index=2, horizontal=True)
    first, last = period_bounds(chosen, period)
    breakdown, by_day, count = spending_breakdown(transactions, first, last)
    st.caption(f"{first:%b %d, %Y} to {last:%b %d, %Y} · Change the budget date to see another period. Transfers are excluded.")
    total, entries = st.columns(2)
    total.metric("Net flexible spending", dollars(sum(breakdown.values())))
    entries.metric("Entries", count)
    if count:
        st.bar_chart({"Category": list(breakdown), "Net spending": [v / 100 for v in breakdown.values()]},
                     x="Category", y="Net spending", y_label="Dollars", color="#087F71")
        if len(by_day) > 1:
            st.line_chart({"Date": list(by_day), "Net spending": [v / 100 for v in by_day.values()]},
                          x="Date", y="Net spending", y_label="Dollars")
    else:
        st.info("Add a transaction or import your ledger to see spending for this period.")
    with st.form("entry"):
        day = st.date_input("Transaction date", value=today)
        description = st.text_input("Description", max_chars=2000)
        category = st.selectbox("Category", (*CATEGORIES, "Transfer"))
        amount = st.number_input("Amount in dollars", min_value=-100000000.0, max_value=100000000.0, step=0.01, help="Use a negative amount for a refund.")
        if st.form_submit_button("Add transaction"):
            if description.strip() and amount:
                transactions.append(dict(date=day.isoformat(), description=description.strip(),
                                         category=category, amount=cents(amount)))
                st.rerun()
            st.warning("Enter a description and a nonzero amount.")
    upload = st.file_uploader("Import transactions CSV", type="csv",
                              help="Columns: date (YYYY-MM-DD), description, amount, category.")
    if upload:
        try:
            incoming = import_transactions(upload.getvalue().decode("utf-8-sig"))
        except ValueError as error:
            st.error(str(error))
        else:
            st.write(f"{len(incoming)} rows ready to import.")
            if st.button("Add CSV rows"):
                for row in incoming:
                    if row not in transactions:
                        transactions.append(row)
                st.toast("Import complete. Exact matches were skipped.")
                st.rerun()
    st.dataframe([row | {"amount": dollars(row["amount"])} for row in transactions
                  if first.isoformat() <= row["date"] <= last.isoformat()], hide_index=True)
    if transactions:
        ledger = io.StringIO()
        writer = csv.DictWriter(ledger, fieldnames=("date", "description", "amount", "category"))
        writer.writeheader()
        writer.writerows(row | {"amount": f"{row['amount'] / 100:.2f}"} for row in transactions)
        st.download_button("Download ledger CSV", ledger.getvalue(), "familyos-ledger.csv", "text/csv")
    if st.button("Clear transaction ledger"):
        transactions.clear()
        st.rerun()

with cash:
    section_intro("calendar", "See what’s due before payday",
                  "Add bills and paychecks to see your lowest projected checking balance.")
    st.subheader("Cash before payday")
    st.caption("Enter your current checking balance and future cash events. The monthly plan and the dated calendar are separate views.")
    opening = st.number_input("Starting checking balance", min_value=-100000000, max_value=100000000, key="opening")
    start = st.date_input("Calendar start", key="calendar_start")
    horizon = st.slider("Days to review", 7, 90, key="calendar_horizon")
    with st.form("cash_event"):
        label = st.text_input("Bill or paycheck")
        event_date = st.date_input("Due date", value=today)
        value = st.number_input("Cash change", value=0, min_value=-100000000, max_value=100000000, help="Positive for income and negative for a bill.")
        if st.form_submit_button("Add cash event") and label.strip() and value:
            st.session_state.events.append(dict(label=label.strip(), date=event_date.isoformat(), amount=cents(value)))
            st.rerun()
    end = start + timedelta(days=horizon - 1)
    ending, lowest, path = cash_projection(cents(opening), st.session_state.events, start.isoformat(), end.isoformat())
    st.write(f"Ending cash **{dollars(ending)}** · Lowest projected cash **{dollars(lowest)}**")
    if lowest < cents(cushion):
        st.warning(f"The calendar falls {dollars(cents(cushion) - lowest)} below your cash cushion.")
    if path:
        dates = [start.isoformat(), *[row["Date"] for row in path], end.isoformat()]
        st.line_chart({
            "Date": dates,
            "Projected cash": [opening, *[row["Projected cash"] for row in path], ending / 100],
            "Cash cushion": [cushion] * len(dates),
        }, x="Date", y=["Projected cash", "Cash cushion"], color=["#087F71", "#D6A955"])
        st.dataframe(path, hide_index=True)
        st.dataframe([event | {"amount": dollars(event["amount"])} for event in st.session_state.events], hide_index=True)
    if st.session_state.events and st.button("Clear cash calendar"):
        st.session_state.events.clear()
        st.rerun()

with goals:
    section_intro("goals", "Plan for what’s next",
                  "Compare next month’s budget, set a savings target, or explore investment scenarios.")
    st.subheader("Compare next month's plan")
    a, b, c = st.columns(3)
    income_change = a.number_input("Change in take-home pay", value=0)
    bill_change = b.number_input("Change in monthly bills", value=200)
    savings_change = c.number_input("Change in monthly savings", value=100)
    plan_room = plan["income"] - plan["bills"] - plan["savings"] - sum(limits.values())
    scenario_room = plan_room + cents(income_change) - cents(bill_change) - cents(savings_change)
    st.dataframe([
        {"Plan": "Current monthly allocations", "Projected room": dollars(plan_room)},
        {"Plan": "What-if scenario", "Projected room": dollars(scenario_room)},
    ], hide_index=True)
    st.bar_chart(
        {"Plan": ["Current", "What-if"], "Monthly room": [plan_room / 100, scenario_room / 100]},
        x="Plan", y="Monthly room", color="#087F71",
    )
    if scenario_room < 0:
        st.warning("This scenario allocates more than the projected take-home pay.")
    st.subheader("Set aside money for a future expense")
    goal_type = st.selectbox("Goal example", ["College", "Emergency fund", "Clothes", "Home", "Custom"])
    default_target, default_months = {
        "College": (12000, 60), "Emergency fund": (6000, 18),
        "Clothes": (900, 12), "Home": (25000, 60), "Custom": (6000, 24),
    }[goal_type]
    target = st.number_input("Goal amount", min_value=0, value=default_target, key=f"target-{goal_type}")
    saved = st.number_input("Already saved", min_value=0, value=600)
    months = st.slider("Months until the goal", 1, 240, default_months, key=f"months-{goal_type}")
    goal_payment = goal_monthly(cents(target), cents(saved), months)
    st.write(f"Monthly amount needed **{dollars(goal_payment)}**")
    st.write(f"If added to this month’s plan, projected room becomes **{dollars(summary['surplus'] - goal_payment)}**.")
    st.subheader("Compare investment assumptions")
    account = st.selectbox("Account", ACCOUNTS)
    balance = st.number_input("Current balance", min_value=0, value=10000, key=f"balance-{account}")
    monthly = st.number_input("Monthly contribution", min_value=0, value=300, key=f"monthly-{account}")
    match = st.number_input("Monthly employer contribution", min_value=0, value=0) if account == "401(k)" else 0
    years = st.slider("Years to invest", 1, 50, 18)
    inflation = st.slider("Annual inflation assumption (%)", 0.0, 10.0, 2.5)
    rates = [st.slider(label, -20.0, 20.0, rate) for label, rate in [
        ("Lower annual return (%)", 3.0), ("Base annual return (%)", 5.0), ("Higher annual return (%)", 7.0)
    ]]
    outcomes = []
    for rate in rates:
        nominal, real = growth(cents(balance), cents(monthly + match), years, rate, inflation)
        outcomes.append({"Annual return": f"{rate:.1f}%", "Future balance": dollars(nominal),
                         "In today’s dollars": dollars(real)})
    st.dataframe(outcomes, hide_index=True)
    st.caption("Illustrative assumptions. This model compounds monthly and excludes taxes, fees, and account eligibility rules.")

with assistant:
    section_intro("chat", "Ask about your budget",
                  "Check a purchase, draft an expense, or try a what-if scenario.")
    st.caption("Local planner tools · Try “Can I spend $18 on coffee?”, “Log $18 for coffee”, or “What if childcare goes up $200?”")
    for role, message in st.session_state.messages:
        st.chat_message(role).write(message)
    prompt_columns = st.columns(3)
    examples = [
        ("☕ Check coffee", "Can I spend $18 on coffee?"),
        ("🧾 Draft an expense", "Log $18 for coffee"),
        ("🧸 Try higher childcare", "What if childcare goes up $200?"),
    ]
    question = next((prompt for column, (label, prompt) in zip(prompt_columns, examples)
                     if column.button(label)), None)
    question = st.chat_input("Ask FamilyOS") or question
    if question:
        st.session_state.pop("draft", None)
        action, category, amount = route(question)
        if action in ("draft", "purchase"):
            remaining, surplus, _, low = check_purchase(category, amount)
            message = (f"For {chosen:%B %Y}, a {dollars(amount)} {category.lower()} purchase leaves "
                       f"{dollars(remaining)} in that category and {dollars(surplus)} in projected monthly room.")
            if remaining < 0:
                message += " The category is over its limit."
            if surplus < 0:
                message += " The projected month is short. Check the cash calendar for bill timing."
            if low is not None and low < cents(cushion):
                message += f" Checking would fall to {dollars(low)}, below your {dollars(cents(cushion))} cushion."
            elif low is None:
                message += " This date is outside your cash calendar."
            if action == "draft":
                st.session_state.draft = dict(date=chosen.isoformat(), description=question,
                                              category=category, amount=amount)
                message += f" Drafted for {chosen:%b %d}. Confirm below to save it."
        elif action == "childcare":
            message = (f"Adding {dollars(amount)} to monthly bills changes projected room "
                       f"from {dollars(summary['surplus'])} to {dollars(summary['surplus'] - amount)}.")
        elif action == "summary":
            message = f"You have {dollars(summary['surplus'])} projected room after bills, planned savings, and flexible spending."
        else:
            message = "I can check a purchase, draft a spending entry, summarize the selected month, or compare higher childcare costs."
        st.session_state.messages.extend([("user", question), ("assistant", message)])
        st.rerun()
    if "draft" in st.session_state and st.button("Confirm transaction"):
        transactions.append(st.session_state.pop("draft"))
        st.session_state.messages.append(("assistant", "Transaction saved in this session."))
        st.rerun()
