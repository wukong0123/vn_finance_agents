import unittest
from unittest.mock import patch

from vn_finance_agent.app import build_agent, resolve_provider
from vn_finance_agent.config import Settings
from vn_finance_agent.providers.mock_provider import MockMarketDataProvider


class AgentTests(unittest.TestCase):
    def test_agent_returns_recommendation_and_evidence(self) -> None:
        agent = build_agent(Settings(provider="mock"))
        answer = agent.answer(
            ticker="FPT",
            question="Danh gia nhanh FPT",
        )
        self.assertEqual(answer.ticker, "FPT")
        self.assertIn(answer.recommendation.stance, {"bullish", "neutral", "cautious"})
        self.assertIn("company_profile", answer.evidence)
        self.assertIn("price_history", answer.evidence)

    def test_auto_provider_falls_back_to_mock_when_vnstock_unavailable(self) -> None:
        with patch("vn_finance_agent.app.VnstockProvider", side_effect=RuntimeError("missing")):
            provider, warning = resolve_provider(Settings(provider="auto"))
        self.assertIsInstance(provider, MockMarketDataProvider)
        self.assertIsNone(warning)


if __name__ == "__main__":
    unittest.main()
