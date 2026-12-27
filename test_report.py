"""Regression checks for the four views and the offline dashboard."""

import json
import re
import sqlite3
import unittest

from report import ROOT, load


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        load(self.db)

    def test_dashboard_inputs_match_csv(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        for column in ("warm", "hot"):
            match = re.search(rf"\b{column}\s*=\s*(\[[^\]]+\])", html)
            self.assertIsNotNone(match)
            values = self.db.execute(f"SELECT {column} FROM traffic ORDER BY month")
            self.assertEqual(json.loads(match.group(1)), [row[0] for row in values])
        launch = re.search(r"\blaunchAverage\s*=\s*(\d+)", html)
        self.assertIsNotNone(launch)
        self.assertEqual(int(launch.group(1)), self.db.execute(
            "SELECT launch_average FROM peak").fetchone()[0])

    def test_peak_uses_warm_contacts_only(self):
        row = self.db.execute(
            "SELECT launch_average, august_warm, launch_per_august_warm FROM peak"
        ).fetchone()
        self.assertEqual(row, (420, 176, 2.4))

    def test_funnel_conserves_each_segment(self):
        rows = self.db.execute("""
            SELECT segment, conversion_pct,
                   lost_before_dialogue + lost_before_order + lost_before_payment + paid_14d
              FROM conversion JOIN funnel USING (segment)
             ORDER BY segment
        """).fetchall()
        self.assertEqual(rows, [("hot", 43.0, 100), ("warm", 7.0, 100)])

    def test_rounding_at_each_staffing_step(self):
        rows = self.db.execute("SELECT * FROM staffing ORDER BY shifts_per_week").fetchall()
        self.assertEqual(rows, [(5, 7, 10, 12), (6, 7, 9, 11)])


if __name__ == "__main__":
    unittest.main()
