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

    @staticmethod
    def _extract_latest_metric(
        rows: list[dict],
        label_keywords: tuple[str, ...],
    ) -> dict[str, float | str | None] | None:
        lowered_keywords = tuple(keyword.lower() for keyword in label_keywords)
        for row in rows:
            haystack = f"{row.get('item', '')} {row.get('item_en', '')}".lower()
            if any(keyword in haystack for keyword in lowered_keywords):
                period_keys = [key for key in row.keys() if key not in {"item", "item_en", "item_id"}]
                if not period_keys:
                    return None
                latest_period = sorted(period_keys, reverse=True)[0]
                return {
                    "label": row.get("item_en") or row.get("item") or latest_period,
                    "period": latest_period,
                    "value": row.get(latest_period),
                }
        return None

    def _build_financial_summary(self, financials) -> dict:
        return {
            "period": financials.period,
            "ratios": financials.ratios[:4],
            "income_highlights": [
                item
                for item in [
                    self._extract_latest_metric(financials.income_statement, ("net sales", "doanh thu thuần")),
                    self._extract_latest_metric(
                        financials.income_statement,
                        ("net profit/(loss) after tax", "attributable to parent company"),
                    ),
                ]
                if item
            ],
            "balance_highlights": [
                item
                for item in [
                    self._extract_latest_metric(financials.balance_sheet, ("total assets",)),
                    self._extract_latest_metric(financials.balance_sheet, ("owner's equity", "vốn chủ")),
                    self._extract_latest_metric(financials.balance_sheet, ("liabilities", "nợ phải trả")),
                ]
                if item
            ],
            "cashflow_highlights": [
                item
                for item in [
                    self._extract_latest_metric(
                        financials.cash_flow,
                        ("net cash inflows/(outflows) from operating activities",),
                    ),
                ]
                if item
            ],
            "analyst_reports": financials.analyst_reports[:5],
        }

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
            f"{profile.short_name} thuoc nhom {profile.industry or 'chua xac dinh'} tren san {profile.exchange or 'chua xac dinh'}. "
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
            "financial_summary": self._build_financial_summary(financials),
            "indicators": indicators,
            "price_change_pct": price_change_pct,
            "avg_sentiment": avg_sentiment,
            "time_range": {"start": start.isoformat(), "end": end.isoformat()},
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
