from __future__ import annotations

from datetime import date
from typing import Any

from ..models import CompanyProfile, FinancialSnapshot, NewsItem, PriceBar
from ..utils import first_non_empty, safe_float, safe_int
from .base import MarketDataProvider


class VnstockProvider(MarketDataProvider):
    def __init__(self) -> None:
        try:
            from vnstock import Company, Finance, Quote  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "vnstock is not installed. Install it with `pip install vnstock` or use mock provider."
            ) from exc
        self._company_cls = Company
        self._finance_cls = Finance
        self._quote_cls = Quote

    def get_company_profile(self, ticker: str) -> CompanyProfile:
        company = self._company_cls(symbol=ticker.upper(), source="TCBS")
        overview = self._frame_records(company.overview())
        profile = self._frame_records(company.profile())
        overview_row = overview[0] if overview else {}
        profile_row = profile[0] if profile else {}
        return CompanyProfile(
            ticker=ticker.upper(),
            company_name=first_non_empty([profile_row.get("company_name"), overview_row.get("short_name"), ticker.upper()]),
            short_name=first_non_empty([overview_row.get("short_name"), ticker.upper()]),
            exchange=first_non_empty([overview_row.get("exchange")]),
            industry=first_non_empty([overview_row.get("industry")]),
            website=first_non_empty([overview_row.get("website")]),
            description=first_non_empty([profile_row.get("company_profile"), profile_row.get("history_dev")]),
            risk_notes=[
                first_non_empty([profile_row.get("business_risk")], "Du lieu risk detail khong day du tu provider."),
            ],
        )

    def get_price_history(self, ticker: str, start: date | None, end: date | None) -> list[PriceBar]:
        start_str = start.isoformat() if start else "2026-01-01"
        end_str = end.isoformat() if end else date.today().isoformat()
        quote = self._quote_cls(symbol=ticker.upper(), source="VCI")
        frame = quote.history(start=start_str, end=end_str, interval="1D")
        rows = self._frame_records(frame)
        bars: list[PriceBar] = []
        for row in rows:
            raw_date = first_non_empty([row.get("time"), row.get("date"), row.get("Date")])
            parsed_date = date.fromisoformat(raw_date[:10])
            bars.append(
                PriceBar(
                    ticker=ticker.upper(),
                    date=parsed_date,
                    open=safe_float(row.get("open", row.get("Open"))),
                    high=safe_float(row.get("high", row.get("High"))),
                    low=safe_float(row.get("low", row.get("Low"))),
                    close=safe_float(row.get("close", row.get("Close"))),
                    volume=safe_int(row.get("volume", row.get("Volume"))),
                )
            )
        return bars

    def get_news(self, ticker: str, limit: int = 5) -> list[NewsItem]:
        company = self._company_cls(symbol=ticker.upper(), source="TCBS")
        rows = self._frame_records(company.news())
        items: list[NewsItem] = []
        for row in rows[:limit]:
            items.append(
                NewsItem(
                    ticker=ticker.upper(),
                    title=first_non_empty([row.get("news_title"), row.get("title")]),
                    published_at=first_non_empty([row.get("created_at"), row.get("public_date")]),
                    summary=first_non_empty([row.get("news_short_content"), row.get("news_full_content")]),
                    source_url=first_non_empty([row.get("news_source_link"), row.get("link")]),
                    source_name="vnstock",
                )
            )
        return items

    def get_financial_snapshot(self, ticker: str, period: str = "quarter") -> FinancialSnapshot:
        finance = self._finance_cls(symbol=ticker.upper(), source="VCI")
        company = self._company_cls(symbol=ticker.upper(), source="TCBS")
        return FinancialSnapshot(
            ticker=ticker.upper(),
            period=period,
            income_statement=self._frame_records(finance.income_statement(period=period, lang="vi")),
            balance_sheet=self._frame_records(finance.balance_sheet(period=period, lang="vi")),
            cash_flow=self._frame_records(finance.cash_flow(period=period, lang="vi")),
            ratios=self._frame_records(finance.ratio(period=period, lang="vi")),
            analyst_reports=self._frame_records(company.reports()),
        )

    @staticmethod
    def _frame_records(frame: Any) -> list[dict[str, Any]]:
        if frame is None:
            return []
        if hasattr(frame, "to_dict"):
            try:
                return list(frame.to_dict(orient="records"))
            except TypeError:
                pass
        if isinstance(frame, list):
            return [row for row in frame if isinstance(row, dict)]
        if isinstance(frame, dict):
            return [frame]
        return []
