from __future__ import annotations

from .cache import TTLCache
from .config import Settings
from .providers import MockMarketDataProvider, VnstockProvider
from .services import AdvisorService, FinanceAgent, MarketService, ResearchService


def build_agent(settings: Settings | None = None) -> FinanceAgent:
    settings = settings or Settings()
    cache = TTLCache(ttl_seconds=settings.cache_ttl_seconds)
    if settings.provider == "vnstock":
        provider = VnstockProvider()
    else:
        provider = MockMarketDataProvider()
    market_service = MarketService(provider=provider, cache=cache)
    research_service = ResearchService(provider=provider, cache=cache)
    advisor_service = AdvisorService()
    return FinanceAgent(
        market_service=market_service,
        research_service=research_service,
        advisor_service=advisor_service,
    )
