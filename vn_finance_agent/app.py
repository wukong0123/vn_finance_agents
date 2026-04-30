from __future__ import annotations

from .cache import TTLCache
from .config import Settings
from .providers import MockMarketDataProvider, VnstockProvider
from .providers.base import MarketDataProvider
from .services import AdvisorService, FinanceAgent, MarketService, ResearchService


def resolve_provider(settings: Settings) -> tuple[MarketDataProvider, str | None]:
    requested = settings.provider
    if requested in {"auto", "vnstock"}:
        try:
            return VnstockProvider(), None
        except Exception as exc:
            if requested == "vnstock":
                return MockMarketDataProvider(), f"vnstock unavailable, fallback to mock: {exc}"
    return MockMarketDataProvider(), None


def build_agent(settings: Settings | None = None) -> FinanceAgent:
    settings = settings or Settings()
    cache = TTLCache(ttl_seconds=settings.cache_ttl_seconds)
    provider, provider_warning = resolve_provider(settings)
    market_service = MarketService(provider=provider, cache=cache)
    research_service = ResearchService(provider=provider, cache=cache)
    advisor_service = AdvisorService()
    return FinanceAgent(
        market_service=market_service,
        research_service=research_service,
        advisor_service=advisor_service,
        provider_name=provider.provider_name,
        provider_warning=provider_warning,
    )
