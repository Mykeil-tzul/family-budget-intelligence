from datetime import date
import unittest

from workspace import AMOUNTS, COUNTS, decode_workspace, encode_workspace, period_bounds, spending_breakdown


class WorkspaceTests(unittest.TestCase):
    def test_week_crosses_month_and_ignores_transfers(self):
        first, last = period_bounds(date(2026, 12, 31), "Weekly")
        self.assertEqual((first, last), (date(2026, 12, 28), date(2027, 1, 3)))
        categories, daily, count = spending_breakdown([
            {"date": "2026-12-31", "amount": 900, "category": "Dining"},
            {"date": "2027-01-01", "amount": -200, "category": "Dining"},
            {"date": "2027-01-01", "amount": 4000, "category": "Transfer"},
        ], first, last)
        self.assertEqual(categories["Dining"], 700)
        self.assertEqual(list(daily.values()), [900, -200])
        self.assertEqual(count, 2)

    def test_workspace_backup_round_trips_overdrawn_account(self):
        settings = dict.fromkeys((*AMOUNTS, *COUNTS), 0)
        settings.update(opening=-15, budget_date="2026-11-15", calendar_start="2026-11-15", calendar_horizon=30)
        encoded = encode_workspace(settings, [], [])
        restored, ledger, events = decode_workspace(encoded)
        self.assertEqual(restored["opening"], -15)
        self.assertEqual(restored["budget_date"], date(2026, 11, 15))
        self.assertEqual((ledger, events), ([], []))
        with self.assertRaises(ValueError):
            decode_workspace(encoded.replace('"version": 1', '"version": 2'))
