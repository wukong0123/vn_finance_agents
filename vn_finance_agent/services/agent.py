from __future__ import annotations

from datetime import date, timedelta

from ..models import AgentAnswer
from .advisor_service import AdvisorService
from .market_service import MarketService
from .research_service import ResearchService


class FinanceAgent:
    def __init__(
        self,
        market_service: MarketService,
        research_service: ResearchService,
        advisor_service: AdvisorService,
        provider_name: str,
        provider_warning: str | None = None,
    ) -> None:
        self.market_service = market_service
        self.research_service = research_service
        self.advisor_service = advisor_service
        self.provider_name = provider_name
        self.provider_warning = provider_warning

    def answer(
        self,
        ticker: str,
        question: str,
        start: date | None = None,
        end: date | None = None,
        window_size: int = 14,
        period: str = "quarter",
    ) -> AgentAnswer:
        start = start or (date.today() - timedelta(days=90))
        end = end or date.today()

        profile = self.market_service.get_company_profile(ticker)
        prices = self.market_service.get_price_history(ticker, start, end)
        indicators = self.market_service.get_indicators(
            ticker=ticker,
            start=start,
            end=end,
            sma_window=window_size,
            rsi_window=window_size,
        )
        news = self.research_service.get_news(ticker)
        financials = self.research_service.get_financial_snapshot(ticker, period)
        recommendation = self.advisor_service.build_recommendation(
            ticker=ticker,
            bars=prices,
            news=news,
            financials=financials,
            indicators=indicators,
        )

        price_change_pct = 0.0
        if prices and prices[0].close:
            price_change_pct = ((prices[-1].close - prices[0].close) / prices[0].close) * 100
        avg_sentiment = sum(item.sentiment_score for item in news) / len(news) if news else 0.0

        answer = (
            f"{profile.short_name} thuoc nhom {profile.industry} tren san {profile.exchange}. "
            f"Trong giai doan {start.isoformat()} den {end.isoformat()}, gia thay doi {price_change_pct:.2f}%. "
            f"Sentiment trung binh cua {len(news)} ban tin gan nhat la {avg_sentiment:.2f}. "
            f"Khuyen nghi hien tai: {recommendation.stance} voi do tin cay {recommendation.confidence}. "
            f"Ly do chinh: {'; '.join(recommendation.reasons[:3])}"
        )

        evidence = {
            "company_profile": profile.to_dict(),
            "price_history": [bar.to_dict() for bar in prices],
            "latest_close": prices[-1].to_dict() if prices else None,
            "news": [item.to_dict() for item in news],
            "financials": financials.to_dict(),
            "indicators": indicators,
            "provider": self.provider_name,
            "provider_warning": self.provider_warning,
        }
        return AgentAnswer(
            ticker=ticker.upper(),
            question=question,
            answer=answer,
            evidence=evidence,
            recommendation=recommendation,
        )
