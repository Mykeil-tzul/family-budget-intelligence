# FamilyOS

[**Open the FamilyOS demo**](https://familos-bymt.streamlit.app/)

I built FamilyOS around a practical question: can my household spend money today and still cover the bills and goals we planned for? It grew out of my Family Budget Intelligence dashboard. The new version lets you build a monthly plan, record purchases, and check how a change would affect your budget.

## Try the demo

Pick **Childcare years**, **Variable income**, or **College on the horizon** in the sidebar, then select **Load sample household**. Each example starts with fictional income, bills, and paydays so you can try the full app without personal information. Switching households replaces the current session’s figures and entries.

Start with the fictional household. In **Can we afford it?**, change the amount or category to see the remaining category budget, monthly room, and lowest checking balance update together. The chart compares logged spending with each category limit. Open **Planner chat** and type `Can I spend $18 on coffee?`. FamilyOS shows the remaining dining budget and projected room after bills and planned savings. Try `Log $18 for coffee` to draft an expense, then confirm it and check **Budget & spending**.

In **Cash calendar**, add a bill before the next paycheck to see how low the checking balance could get. In **Goals & accounts**, compare a childcare increase with extra savings, or see how different return assumptions change a 401(k), Roth IRA, or 529 projection.

## How the numbers work

| Tool | Calculation |
| --- | --- |
| Monthly budget | Take-home pay minus bills, planned savings, and the larger of actual or planned spending in each flexible category. |
| Purchase check | Adds the purchase to the selected month and simulates paying it from checking on the budget date. |
| Cash calendar | Adds dated bills and paychecks to a starting balance and compares the lowest projected balance with the cash cushion. |
| Savings goal | Divides the remaining target by the months available and rounds up to the next cent. |
| Investment scenarios | Compounds the entered balance and monthly contributions under editable return and inflation assumptions. |

The calendar starts from your entered checking balance and uses dated cash events. The purchase preview applies a hypothetical debit and leaves your calendar unchanged. Enter bills and paychecks in the calendar to test their timing. The budget forecast assumes unspent category allocations will still be used. Refunds use negative amounts. Mark transfers as **Transfer** to exclude them from flexible spending totals. CSV imports require `date,description,amount,category`; exact matches are skipped on import.

The planner chat routes supported requests to deterministic tools and previews transaction writes for confirmation. This release uses local rules for intent matching. A model-powered assistant, bank synchronization, and automated account balances are future work. The account tool uses manual entries and illustrative projections that exclude tax and eligibility calculations.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Use fictional figures in the public demo. Inputs are processed by the Streamlit server and held in its session. For personal data, run it locally. Download the ledger CSV to keep transactions between sessions. Budget settings and account inputs are session-scoped.

```bash
python -m unittest discover -s tests -v
```

The tests cover purchase math, a cash shortage before payday, goal and growth calculations, refunds, and local intent matching. GitHub Actions runs the same tests. The prior dashboard is available in the repository history.

## Use FamilyOS as your own workspace

Run FamilyOS on your computer for personal figures. Select **Start my own plan** to clear the examples. Enter monthly take-home pay, bills, planned savings and category limits. Add transactions as they happen or import a CSV. Choose **Daily**, **Weekly**, or **Monthly** to review the selected date’s spending. Weeks begin Monday. Refunds reduce net spending and transfers stay out of the breakdown.

For example, log coffee and groceries after payday, then use the weekly view to see where the money went. Use the cash calendar to see whether a bill falls before your next paycheck. In **Goals & accounts**, compare savings contributions or changes to income and bills.

Select **Save workspace JSON** to keep your household setup, category limits, transactions and cash calendar. Select the file in **Save or restore a workspace** to resume later. Investment what-if inputs and chat are session-only. A backup is a plain file containing your figures, so keep it somewhere private. The public app still processes inputs on its hosted server. Use fictional figures there.

The four tools open from tabs directly below the FamilyOS header. The budget totals live inside **Budget & spending**, with a short introduction at the top of each tool.

Photos from Unsplash: [Family cooking](https://unsplash.com/photos/family-cooking-together-in-a-bright-kitchen-m9cBmbOQCmQ), [desk calendar](https://unsplash.com/photos/a-small-desk-calendar-sits-beside-a-stack-of-books-211NmLyOzYU), [savings jar](https://unsplash.com/photos/a-glass-jar-filled-with-coins-and-a-plant-joqWSI9u_XM), and [notebook and coffee](https://unsplash.com/photos/a-person-writing-in-a-notebook-with-coffee-QK4Ov_0APVU).

## Real-world validation

Invite consenting adults to use fictional figures. Ask them to build a plan, check a coffee purchase, find a pre-payday cash shortage, save a backup, and restore it. Record task completion, time, misunderstandings and suggestions without collecting actual finances. Prioritize fixes by observed difficulty. No household interviews or usability results are claimed yet. See [the validation checklist](VALIDATION.md) for the next case study.

## Tested household workflows

Automated Streamlit checks use fictional figures to start a blank plan, record a refund, switch daily/weekly/monthly views, clear the ledger, draft an expense, confirm it once, and rebuild a fresh session from a validated backup. They found and fixed a page-refresh bug that could remove cash-calendar settings when a transaction form reran before later tabs rendered.

Run `python -m unittest discover -s tests -v`. These checks verify software flows and calculations. Human usability testing remains pending.
