import unittest

from app.indicators import compute_indicators
from app.market_data import get_history, get_quote
from app.models import Strategy, StrategyCondition
from app.strategy_engine import evaluate_strategy


class StockMonitorCoreTests(unittest.TestCase):
    def test_quote_contains_display_fields(self):
        quote = get_quote("600519")
        self.assertEqual(quote.symbol, "600519")
        self.assertIsInstance(quote.price, float)
        self.assertIsInstance(quote.change_pct, float)
        self.assertGreater(quote.volume, 0)

    def test_indicators_include_latest_metrics(self):
        history = get_history("600519", days=120)
        indicators = compute_indicators(history)
        latest = indicators[-1]
        self.assertEqual(len(indicators), len(history))
        self.assertIsNotNone(latest.ma5)
        self.assertIsNotNone(latest.ma10)
        self.assertIsNotNone(latest.ma20)
        self.assertIsNotNone(latest.macd)
        self.assertIsNotNone(latest.rsi)

    def test_strategy_evaluates_against_quote_and_indicators(self):
        quote = get_quote("600519")
        indicators = compute_indicators(get_history("600519", days=120))
        strategy = Strategy(
            id=1,
            name="price smoke",
            symbol="600519",
            enabled=True,
            joiner="AND",
            conditions=[StrategyCondition(metric="price", operator=">", value=1)],
            created_at="2026-07-04 00:00:00",
        )
        matched, detail = evaluate_strategy(strategy, quote, indicators)
        self.assertTrue(matched)
        self.assertIn("price > 1.0", detail)


if __name__ == "__main__":
    unittest.main()
