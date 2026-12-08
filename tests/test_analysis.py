"""Independent numerical assertions and error-path tests for Release 2."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from budget_manager.analysis import (load_and_validate, filter_valid, overview,
                                     monthly_summary, expense_ranking, export_reports)


class PandasTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.path = self.folder / "input.csv"
        self.make_csv([
            ["T001", "2026-01-03", "income", "salary", "1000", "EUR"],
            ["T002", "2026-01-05", "expense", "food", "100", "EUR"],
            ["T003", "2026-01-06", "expense", "transport", "50", "EUR"],
            ["T004", "2026-01-06", "income", "salary", "500", "USD"],
            ["T005", "2026-01-07", "expense", "food", "200", "USD"],
            ["T006", "2026-02-01", "expense", "food", "40", "EUR"],
            ["T007", "2025-01-01", "income", "salary", "90", "EUR"],
        ])

    def make_csv(self, rows, header=None):
        with self.path.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(header or ["id", "date", "kind", "category", "amount", "currency"])
            writer.writerows(rows)

    def get(self):
        return load_and_validate(self.path)

    def test_normal_overview(self):
        report = self.get()
        eur = overview(filter_valid(report.valid, "2026-01")).set_index("currency").loc["EUR"]
        self.assertEqual(eur["transactions"], 3)
        self.assertEqual(eur["income"], 1000)
        self.assertEqual(eur["expenses"], 150)
        self.assertEqual(eur["balance"], 850)

    def test_usd_separate(self):
        usd = overview(self.get().valid).set_index("currency").loc["USD"]
        self.assertEqual((usd["income"], usd["expenses"], usd["balance"]), (500, 200, 300))

    def test_percentages(self):
        rank = expense_ranking(filter_valid(self.get().valid, "2026-01"))
        euro = rank[rank.currency == "EUR"].set_index("category")
        self.assertAlmostEqual(euro.loc["food", "percentage"], 66.67)
        self.assertAlmostEqual(euro.loc["transport", "percentage"], 33.33)
        self.assertEqual(rank[rank.currency == "USD"].iloc[0].percentage, 100)

    def test_monthly_aggregation(self):
        monthly = monthly_summary(self.get().valid)
        self.assertEqual(len(monthly), 4)
        jan = monthly[(monthly.year_month == "2026-01") & (monthly.currency == "EUR")].iloc[0]
        self.assertEqual((jan.income, jan.expenses, jan.balance), (1000, 150, 850))

    def test_different_years_not_combined(self):
        result = monthly_summary(self.get().valid)
        self.assertEqual(result[result.year_month == "2025-01"].iloc[0].income, 90)

    def test_expense_only_month(self):
        result = monthly_summary(self.get().valid)
        feb = result[result.year_month == "2026-02"].iloc[0]
        self.assertEqual((feb.income, feb.expenses, feb.balance), (0, 40, -40))

    def test_filter_by_month(self):
        self.assertEqual(len(filter_valid(self.get().valid, month="2026-02")), 1)

    def test_filter_by_category(self):
        self.assertEqual(len(filter_valid(self.get().valid, category="food")), 3)

    def test_both_filters(self):
        self.assertEqual(len(filter_valid(self.get().valid, "2026-01", "food")), 2)

    def test_filter_no_matches(self):
        self.assertTrue(filter_valid(self.get().valid, "2026-12").empty)

    def test_bad_filter(self):
        for month in ["2026-00", "2026-13", "2026-2", "abc"]:
            with self.subTest(month=month), self.assertRaisesRegex(ValueError, "Month"):
                filter_valid(self.get().valid, month)

    def test_invalid_category_filter(self):
        with self.assertRaisesRegex(ValueError, "Unknown"):
            filter_valid(self.get().valid, category="electricity")

    def test_missing_columns(self):
        self.make_csv([["T001", "2026-01-01"]], header=["id", "date"])
        with self.assertRaisesRegex(ValueError, "kind, category, amount, currency"):
            self.get()

    def test_duplicate_ids_excluded_entirely(self):
        rows = [["T001", "2026-01-01", "income", "salary", "100", "EUR"],
                ["T001", "2026-01-02", "income", "salary", "999", "EUR"],
                ["T002", "2026-01-03", "expense", "food", "10", "EUR"]]
        self.make_csv(rows)
        r = self.get()
        self.assertEqual((r.total, len(r.valid), len(r.invalid)), (3, 1, 2))
        self.assertEqual(overview(r.valid).iloc[0].expenses, 10)
        self.assertEqual([i['row'] for i in r.invalid], [2, 3])

    def test_multifield_errors(self):
        self.make_csv([["", "2026-02-30", "bad", "", "nan", "CAD"]])
        reasons = self.get().invalid[0]["reasons"]
        for fragment in ["id", "date", "kind", "category", "amount", "currency"]:
            self.assertIn(fragment, reasons)

    def test_negative_and_zero(self):
        self.make_csv([["T010", "2026-01-01", "expense", "food", "-1", "EUR"],
                       ["T011", "2026-01-01", "expense", "food", "0", "EUR"]])
        self.assertEqual(len(self.get().invalid), 2)

    def test_nonnumeric_and_inf(self):
        self.make_csv([["T010", "2026-01-01", "expense", "food", "abc", "EUR"],
                       ["T011", "2026-01-01", "expense", "food", "inf", "EUR"]])
        self.assertEqual(len(self.get().invalid), 2)

    def test_missing_file(self):
        self.path.unlink()
        with self.assertRaisesRegex(ValueError, "not found"):
            self.get()

    def test_empty_file(self):
        self.path.write_text("")
        with self.assertRaisesRegex(ValueError, "empty"):
            self.get()

    def test_headers_only(self):
        self.make_csv([])
        self.assertEqual((self.get().total, len(self.get().valid)), (0, 0))

    def test_income_only_no_ranking(self):
        only_income = self.get().valid.query("kind == 'income'")
        self.assertTrue(expense_ranking(only_income).empty)
        self.assertEqual(overview(only_income).set_index("currency").loc["EUR", "expenses"], 0)

    def test_no_valid_transactions(self):
        self.make_csv([["T001", "2026-01-01", "expense", "food", "-9", "EUR"]])
        r = self.get()
        self.assertTrue(r.valid.empty)
        self.assertTrue(monthly_summary(r.valid).empty)
        self.assertTrue(overview(r.valid).empty)

    def test_export_read_back(self):
        targets = export_reports(self.get().valid, self.path, self.folder / "exports")
        month, category = (pd.read_csv(x) for x in targets)
        self.assertEqual(list(month.columns), ["year_month", "currency", "income", "expenses", "balance"])
        self.assertEqual(list(category.columns), ["currency", "category", "expenses", "percentage"])
        self.assertEqual(month[(month.year_month == "2026-01") & (month.currency == "EUR")].iloc[0].balance, 850)
        self.assertEqual(category[(category.currency == "EUR") & (category.category == "food")].iloc[0].expenses, 140)

    def test_no_overwriting_input(self):
        destination = self.folder / "monthly_summary.csv"
        self.path.rename(destination)
        self.path = destination
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "overwrite"):
            export_reports(self.get().valid, self.path, self.folder)
        self.assertEqual(self.path.read_bytes(), before)

    def test_export_existing_file_protected(self):
        export_reports(self.get().valid, self.path, self.folder / "exports")
        with self.assertRaisesRegex(ValueError, "already exists"):
            export_reports(self.get().valid, self.path, self.folder / "exports")

    def test_extra_csv_fields_rejected(self):
        with self.path.open('a') as f:
            f.write('T099,2026-01-01,expense,food,1,EUR,extra\\n')
        with self.assertRaisesRegex(ValueError, "CSV fields"):
            self.get()

    def test_cli_analyze_and_export(self):
        app = ROOT / "cli.py"
        a = subprocess.run([sys.executable, str(app), "analyze", str(self.path), "--month", "2026-01"], capture_output=True, text=True)
        self.assertEqual(a.returncode, 0, a.stderr)
        self.assertIn("850.0", a.stdout)
        b = subprocess.run([sys.executable, str(app), "export", str(self.path), "--output-dir", str(self.folder / "reports")], capture_output=True, text=True)
        self.assertEqual(b.returncode, 0, b.stderr)
        self.assertTrue((self.folder / "reports" / "monthly_summary.csv").exists())

    def test_original_file_unchanged(self):
        before = self.path.read_bytes()
        self.get()
        self.assertEqual(before, self.path.read_bytes())


if __name__ == '__main__':
    unittest.main()
