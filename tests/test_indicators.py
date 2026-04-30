import unittest
from datetime import date

from vn_finance_agent.indicators import compute_rsi, compute_sma
from vn_finance_agent.models import PriceBar


class IndicatorTests(unittest.TestCase):
    def test_compute_sma_returns_expected_last_value(self) -> None:
        bars = [
            PriceBar("AAA", date(2026, 1, day), 0, 0, 0, close, 0)
            for day, close in enumerate([10, 11, 12, 13, 14], start=1)
        ]
        result = compute_sma(bars, 3)
        self.assertEqual(result[-1]["sma"], 13.0)

    def test_compute_rsi_handles_uptrend(self) -> None:
        bars = [
            PriceBar("AAA", date(2026, 1, day), 0, 0, 0, close, 0)
            for day, close in enumerate([10, 11, 12, 13, 14, 15], start=1)
        ]
        result = compute_rsi(bars, 3)
        self.assertEqual(result[-1]["rsi"], 100.0)


if __name__ == "__main__":
    unittest.main()
