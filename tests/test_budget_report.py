"""Regression checks for the original fictional office."""
import unittest
from copy import deepcopy
from pathbreaker.budget_report import OFFICE, compare, load_scenario, render


class TestBudgetReport(unittest.TestCase):
    def setUp(self):
        self.office = load_scenario(OFFICE)
        self.original = deepcopy(self.office)
        self.plans = compare(self.office)

    def test_zero_budget(self):
        p = self.plans[0]
        self.assertEqual(p["percent"], 0)
        self.assertEqual(p["selected_fixes"], [])

    def test_office_budget_three(self):
        p = self.plans[3]
        self.assertAlmostEqual(p["initial_risk"], 8.8667, places=4)
        self.assertAlmostEqual(p["final_risk"], 2.6, places=4)
        self.assertAlmostEqual(p["percent"], 70.68, places=2)
        self.assertEqual((p["initial_value"], p["final_value"]), (52, 9))
        self.assertEqual([f["cost"] for f in p["selected_fixes"]], [1, 2])

    def test_budget_accounting(self):
        self.assertEqual([p["budget"] for p in self.plans], list(range(5)))
        for p in self.plans:
            self.assertGreaterEqual(p["remaining_budget"], 0)
            self.assertEqual(p["budget_used"] + p["remaining_budget"], p["budget"])
            self.assertEqual(p["budget_used"], sum(f["cost"] for f in p["selected_fixes"]))
            self.assertAlmostEqual(p["reduction"], sum(f["risk_reduction"] for f in p["selected_fixes"]))
        self.assertEqual(self.plans[4]["remaining_budget"], 1)

    def test_original_unchanged(self):
        self.assertEqual(self.office, self.original)

    def test_html_export(self):
        html = render("<office>", self.plans, 2)
        self.assertIn("&lt;office&gt;", html)
        self.assertIn('id="b2" name="budget" checked', html)
        self.assertEqual(html.count("<article "), 5)
