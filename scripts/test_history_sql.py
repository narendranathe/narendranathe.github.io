"""Compare the public SQLite example with both modes of the browser demo."""
import json
from pathlib import Path
import sqlite3
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
SQL = (ROOT / "impact/history.sql").read_text(encoding="utf-8")


class PaymentHistory(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(SQL)

    def test_browser_and_sql_agree_on_each_row(self):
        # Read the actual JS fixtures without maintaining a third copy.
        results = json.loads(subprocess.check_output([
            "node", "--input-type=module", "-e",
            "import {report} from './impact/history.mjs';"
            "console.log(JSON.stringify([report(false), report(true)]))"
        ], cwd=ROOT, text=True))
        for view, expected, browser in [
            ("code_only", (4, 600), results[0]),
            ("code_and_year", (2, 300), results[1]),
        ]:
            with self.subTest(view=view):
                rows = self.db.execute(
                    f"SELECT id, year, code, amount, label, year <> label_year FROM {view}"
                ).fetchall()
                self.assertEqual((len(rows), sum(r[3] for r in rows)), expected)
                self.assertEqual(browser["total"], expected[1])
                self.assertCountEqual(rows, [
                    (r["id"], r["year"], r["code"], r["amount"], r["label"], r["wrong"])
                    for r in browser["rows"]
                ])
        self.assertEqual(self.db.execute("SELECT * FROM exceptions").fetchall(), [])

    def test_missing_label_flags_the_payment_even_if_the_total_matches(self):
        self.db.execute("INSERT INTO payments VALUES (103,2026,'B7',0)")
        self.assertEqual(self.db.execute("SELECT * FROM exceptions").fetchall(), [(103, 0)])
        self.db.execute("INSERT INTO descriptions VALUES ('B7',2026,'Award')")
        self.assertEqual(self.db.execute("SELECT * FROM exceptions").fetchall(), [])

    def test_repeated_amounts_are_distinct_payments(self):
        self.db.execute("INSERT INTO payments VALUES (103,2025,'B7',180)")
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*), SUM(amount) FROM code_and_year"
        ).fetchone(), (3, 480))

    def test_conflicting_label_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO descriptions VALUES ('B7',2024,'Wrong label')")

    def test_another_code_in_the_same_year_is_excluded(self):
        self.db.execute("INSERT INTO descriptions VALUES ('A1',2024,'Other')")
        self.assertEqual(self.db.execute(
            "SELECT id, label FROM code_and_year ORDER BY id"
        ).fetchall(), [(101, "Bonus"), (102, "Shift bonus")])


if __name__ == "__main__":
    unittest.main()
