from __future__ import annotations

from datetime import date, timedelta

from ..models import CompanyProfile, FinancialSnapshot, NewsItem, PriceBar
from .base import MarketDataProvider


class MockMarketDataProvider(MarketDataProvider):
    provider_name = "mock"

    def get_company_profile(self, ticker: str) -> CompanyProfile:
        return CompanyProfile(
            ticker=ticker.upper(),
            company_name="Cong ty Co phan FPT" if ticker.upper() == "FPT" else f"Mock Company {ticker.upper()}",
            short_name=ticker.upper(),
            exchange="HOSE",
            industry="Cong nghe thong tin",
            website="https://fpt.com" if ticker.upper() == "FPT" else "https://example.com",
            description="Doanh nghiep cong nghe co quy mo lon, da dang hoa doanh thu va co nen tang xuat khau phan mem.",
            risk_notes=[
                "Bien dong chung cua thi truong co the anh huong valuation ngan han.",
                "Tang truong loi nhuan phu thuoc vao nhu cau chuyen doi so va xuat khau CNTT.",
            ],
        )

    def get_price_history(self, ticker: str, start: date | None, end: date | None) -> list[PriceBar]:
        start = start or date(2026, 1, 2)
        end = end or date(2026, 1, 16)
        current = start
        close = 120_000.0 if ticker.upper() == "FPT" else 50_000.0
        bars: list[PriceBar] = []
        index = 0
        while current <= end:
            if current.weekday() < 5:
                drift = 1500 if index % 4 != 0 else -700
                open_price = close
                close = max(1.0, close + drift)
                high = max(open_price, close) + 800
                low = min(open_price, close) - 600
                volume = 800_000 + index * 15_000
                bars.append(
                    PriceBar(
                        ticker=ticker.upper(),
                        date=current,
                        open=open_price,
                        high=high,
                        low=low,
                        close=close,
                        volume=volume,
                    )
                )
                index += 1
            current += timedelta(days=1)
        return bars

    def get_news(self, ticker: str, limit: int = 5) -> list[NewsItem]:
        items = [
            NewsItem(
                ticker=ticker.upper(),
                title=f"{ticker.upper()} ky vong tang truong doanh thu xuat khau phan mem",
                published_at="2026-04-20T09:00:00+07:00",
                summary="Cong ty mo rong thi truong va co kha nang vuot ke hoach loi nhuan.",
                source_url="https://example.com/news-1",
                source_name="MockWire",
            ),
            NewsItem(
                ticker=ticker.upper(),
                title=f"{ticker.upper()} doi mat ap luc chi phi nhan su trong quy gan nhat",
                published_at="2026-04-18T09:00:00+07:00",
                summary="Bien loi nhuan co the bi anh huong ngan han neu chi phi tang nhanh.",
                source_url="https://example.com/news-2",
                source_name="MockWire",
            ),
            NewsItem(
                ticker=ticker.upper(),
                title=f"{ticker.upper()} cong bo hop dong lon moi voi khach hang quoc te",
                published_at="2026-04-17T09:00:00+07:00",
                summary="Dong luc tang truong trung han duoc danh gia ich cuc.",
                source_url="https://example.com/news-3",
                source_name="MockWire",
            ),
        ]
        return items[:limit]

    def get_financial_snapshot(self, ticker: str, period: str = "quarter") -> FinancialSnapshot:
        income_statement = [
            {"period": "2025Q4", "revenue": 16500000000000, "net_profit": 2550000000000},
            {"period": "2025Q3", "revenue": 15800000000000, "net_profit": 2430000000000},
        ]
        balance_sheet = [
            {"period": "2025Q4", "total_assets": 72000000000000, "equity": 33200000000000, "debt": 21500000000000},
            {"period": "2025Q3", "total_assets": 70100000000000, "equity": 32000000000000, "debt": 21000000000000},
        ]
        cash_flow = [
            {"period": "2025Q4", "operating_cash_flow": 3100000000000, "free_cash_flow": 2150000000000},
            {"period": "2025Q3", "operating_cash_flow": 2980000000000, "free_cash_flow": 2010000000000},
        ]
        ratios = [
            {"period": "2025Q4", "roe": 0.245, "roa": 0.106, "debt_to_equity": 0.65, "pe": 21.7},
            {"period": "2025Q3", "roe": 0.238, "roa": 0.102, "debt_to_equity": 0.66, "pe": 20.9},
        ]
        analyst_reports = [
            {
                "date": "2026-04-10",
                "name": f"Bao cao phan tich {ticker.upper()}",
                "description": "Danh gia tang truong on dinh, backlog tot, can theo doi bien loi nhuan.",
                "link": "https://example.com/report-1",
            }
        ]
        return FinancialSnapshot(
            ticker=ticker.upper(),
            period=period,
            income_statement=income_statement,
            balance_sheet=balance_sheet,
            cash_flow=cash_flow,
            ratios=ratios,
            analyst_reports=analyst_reports,
        )
