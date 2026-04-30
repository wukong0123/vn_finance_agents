from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from ..models import CompanyProfile, FinancialSnapshot, NewsItem, PriceBar


class MarketDataProvider(ABC):
    provider_name = "base"

    @abstractmethod
    def get_company_profile(self, ticker: str) -> CompanyProfile:
        raise NotImplementedError

    @abstractmethod
    def get_price_history(self, ticker: str, start: date | None, end: date | None) -> list[PriceBar]:
        raise NotImplementedError

    @abstractmethod
    def get_news(self, ticker: str, limit: int = 5) -> list[NewsItem]:
        raise NotImplementedError

    @abstractmethod
    def get_financial_snapshot(self, ticker: str, period: str = "quarter") -> FinancialSnapshot:
        raise NotImplementedError
