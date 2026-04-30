import unittest

from vn_finance_agent.app import build_agent
from vn_finance_agent.config import Settings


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


if __name__ == "__main__":
    unittest.main()
