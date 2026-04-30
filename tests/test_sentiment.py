import unittest

from vn_finance_agent.models import NewsItem
from vn_finance_agent.sentiment import enrich_news_sentiment


class SentimentTests(unittest.TestCase):
    def test_sentiment_enrichment_sets_label(self) -> None:
        item = NewsItem(
            ticker="FPT",
            title="FPT vuot ke hoach loi nhuan",
            published_at="2026-04-20",
            summary="Tang truong ich cuc",
            source_url="https://example.com",
        )
        [enriched] = enrich_news_sentiment([item])
        self.assertEqual(enriched.sentiment_label, "positive")
        self.assertGreater(enriched.sentiment_score, 0)


if __name__ == "__main__":
    unittest.main()
