"""Smoke tests for cancel_rate metrics."""

from __future__ import annotations

import unittest
from pathlib import Path

from cancel_rate import load_orders, summary_metrics, daily_trend, cancel_rate_by

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "data" / "sample_orders.csv"


class CancelRateTests(unittest.TestCase):
    def test_sample_loads_and_has_rate(self) -> None:
        df = load_orders(SAMPLE)
        self.assertGreater(len(df), 0)
        self.assertIn("is_cancelled", df.columns)
        m = summary_metrics(df)
        self.assertGreaterEqual(m["cancel_rate_pct"], 0)
        self.assertLessEqual(m["cancel_rate_pct"], 100)
        self.assertEqual(m["total_orders"], m["cancelled_orders"] + m["active_orders"])

    def test_trend_and_breakdown(self) -> None:
        df = load_orders(SAMPLE)
        trend = daily_trend(df)
        self.assertFalse(trend.empty)
        by_store = cancel_rate_by(df, "store_name")
        self.assertFalse(by_store.empty)


if __name__ == "__main__":
    unittest.main()
