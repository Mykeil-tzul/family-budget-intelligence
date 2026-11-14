import unittest

from planner import CATEGORIES, cash_projection, cents, goal_monthly, growth, import_transactions, purchase_check, route


class PlanningTests(unittest.TestCase):
    def test_purchase_changes_forecast_once_over_limit(self):
        plan = dict(income=50000, bills=20000, savings=5000, limits=dict.fromkeys(CATEGORIES, 3000))
        self.assertEqual(purchase_check(plan, [], "2026-11", "Dining", 3500), (-500, 9500, 10000))

    def test_cash_calendar_catches_a_bill_before_payday(self):
        events = [{"date": "2026-11-15", "amount": -8000}, {"date": "2026-11-20", "amount": 15000}]
        self.assertEqual(cash_projection(10000, events, "2026-11-14", "2026-11-22")[:2], (17000, 2000))

    def test_goals_and_growth(self):
        self.assertEqual(goal_monthly(10000, 0, 3), 3334)
        self.assertEqual(growth(10000, 1000, 1, 0, 0), (22000, 22000))
        with self.assertRaises(ValueError):
            cents("NaN")

    def test_import_and_chat(self):
        rows = import_transactions("date,description,amount,category\n2026-11-14,Refund,-12.35,Dining")
        self.assertEqual(rows[0]["amount"], -1235)
        self.assertEqual(route("Log $18 for coffee"), ("draft", "Dining", 1800))
