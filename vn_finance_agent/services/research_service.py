from __future__ import annotations

from ..cache import TTLCache
from ..models import FinancialSnapshot, NewsItem
from ..providers.base import MarketDataProvider
from ..sentiment import enrich_news_sentiment


class ResearchService:
    def __init__(self, provider: MarketDataProvider, cache: TTLCache) -> None:
        self.provider = provider
        self.cache = cache

    def get_news(self, ticker: str, limit: int = 5) -> list[NewsItem]:
        key = f"news:{ticker.upper()}:{limit}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        items = enrich_news_sentiment(self.provider.get_news(ticker, limit))
        return self.cache.set(key, items)

    def get_financial_snapshot(self, ticker: str, period: str = "quarter") -> FinancialSnapshot:
        key = f"financials:{ticker.upper()}:{period}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        return self.cache.set(key, self.provider.get_financial_snapshot(ticker, period))
