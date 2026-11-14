# FamilyOS

[**Open the FamilyOS demo**](https://familos-bymt.streamlit.app/)

I built FamilyOS around a practical question: can my household spend money today and still cover the bills and goals we planned for? It grew out of my Family Budget Intelligence dashboard. The new version lets you build a monthly plan, record purchases, and check how a change would affect your budget.

## Try the demo

Start with the fictional household. In **Can we afford it?**, change the amount or category to see the remaining category budget and monthly room update together. The chart compares logged spending with each category limit. Open **Planner chat** and type `Can I spend $18 on coffee?`. FamilyOS shows the remaining dining budget and projected room after bills and planned savings. Try `Log $18 for coffee` to draft an expense, then confirm it and check **Budget & spending**.

In **Cash calendar**, add a bill before the next paycheck to see how low the checking balance could get. In **Goals & accounts**, compare a childcare increase with extra savings, or see how different return assumptions change a 401(k), Roth IRA, or 529 projection.

## How the numbers work

| Tool | Calculation |
| --- | --- |
| Monthly budget | Take-home pay minus bills, planned savings, and the larger of actual or planned spending in each flexible category. |
| Purchase check | Runs the same calculation with the proposed purchase included. |
| Cash calendar | Adds dated bills and paychecks to a starting balance and compares the lowest projected balance with the cash cushion. |
| Savings goal | Divides the remaining target by the months available and rounds up to the next cent. |
| Investment scenarios | Compounds the entered balance and monthly contributions under editable return and inflation assumptions. |

The monthly budget and cash calendar use separate inputs. Enter bills and paychecks in the calendar to test their timing. The budget forecast assumes unspent category allocations will still be used. Refunds use negative amounts. Mark transfers as **Transfer** to exclude them from flexible spending totals. CSV imports require `date,description,amount,category`; exact matches are skipped on import.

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
