from __future__ import annotations

from datetime import date

from ..cache import TTLCache
from ..indicators import compute_rsi, compute_sma
from ..models import CompanyProfile, PriceBar
from ..providers.base import MarketDataProvider


class MarketService:
    def __init__(self, provider: MarketDataProvider, cache: TTLCache) -> None:
        self.provider = provider
        self.cache = cache

    def get_company_profile(self, ticker: str) -> CompanyProfile:
        key = f"profile:{ticker.upper()}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        return self.cache.set(key, self.provider.get_company_profile(ticker))

    def get_price_history(self, ticker: str, start: date | None, end: date | None) -> list[PriceBar]:
        key = f"price:{ticker.upper()}:{start}:{end}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        return self.cache.set(key, self.provider.get_price_history(ticker, start, end))

    def get_indicators(
        self,
        ticker: str,
        start: date | None,
        end: date | None,
        sma_window: int | None,
        rsi_window: int | None,
    ) -> dict[str, list[dict[str, float | str | None]]]:
        bars = self.get_price_history(ticker, start, end)
        payload: dict[str, list[dict[str, float | str | None]]] = {}
        if sma_window:
            payload["sma"] = compute_sma(bars, sma_window)
        if rsi_window:
            payload["rsi"] = compute_rsi(bars, rsi_window)
        return payload
