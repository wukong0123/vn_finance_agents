from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from typing import Any

from ..models import CompanyProfile, FinancialSnapshot, NewsItem, PriceBar
from ..utils import first_non_empty, safe_float, safe_int
from .base import MarketDataProvider


def _prepare_runtime_environment() -> None:
    runtime_root = Path(__file__).resolve().parents[2] / ".runtime"
    runtime_home = runtime_root / "home"
    matplotlib_dir = runtime_root / "matplotlib"
    vnstock_data_dir = runtime_home / ".vnstock"

    for path in (runtime_root, runtime_home, matplotlib_dir, vnstock_data_dir):
        path.mkdir(parents=True, exist_ok=True)

    os.environ["HOME"] = str(runtime_home)
    os.environ["USERPROFILE"] = str(runtime_home)
    os.environ.setdefault("MPLCONFIGDIR", str(matplotlib_dir))
    os.environ.setdefault("VNSTOCK_DATA_DIR", str(vnstock_data_dir))


class VnstockProvider(MarketDataProvider):
    provider_name = "vnstock"

    def __init__(self) -> None:
        _prepare_runtime_environment()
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
        company = self._company_cls(symbol=ticker.upper(), source="VCI")
        overview = self._frame_records(company.overview())
        profile = self._frame_records(company.info())
        overview_row = overview[0] if overview else {}
        profile_row = profile[0] if profile else {}
        exchange = first_non_empty([overview_row.get("exchange")])
        if not exchange and isinstance(overview_row.get("listing"), bool) and overview_row.get("listing"):
            exchange = "Listed"
        return CompanyProfile(
            ticker=ticker.upper(),
            company_name=first_non_empty(
                [profile_row.get("company_name"), profile_row.get("organ_name"), overview_row.get("short_name"), ticker.upper()]
            ),
            short_name=first_non_empty([overview_row.get("short_name"), profile_row.get("short_name"), ticker.upper()]),
            exchange=exchange,
            industry=first_non_empty([overview_row.get("sector"), overview_row.get("industry")]),
            website=first_non_empty([profile_row.get("website"), overview_row.get("website")]),
            description=first_non_empty(
                [profile_row.get("company_profile"), profile_row.get("organ_short_name"), profile_row.get("history_dev")]
            ),
            risk_notes=[
                first_non_empty([profile_row.get("business_risk"), overview_row.get("company_type")], "Du lieu risk detail khong day du tu provider."),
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
        company = self._company_cls(symbol=ticker.upper(), source="VCI")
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
        finance = self._finance_cls(symbol=ticker.upper(), source="VCI", period=period)
        company = self._company_cls(symbol=ticker.upper(), source="VCI")
        income_statement = self._frame_records(finance.income_statement(period=period, lang="vi"))
        balance_sheet = self._frame_records(finance.balance_sheet(period=period, lang="vi"))
        cash_flow = self._frame_records(finance.cash_flow(period=period, lang="vi"))
        ratios = self._frame_records(finance.ratio(period=period, lang="vi"))
        if not ratios:
            ratios = self._derive_ratios_from_statements(income_statement, balance_sheet)
        return FinancialSnapshot(
            ticker=ticker.upper(),
            period=period,
            income_statement=income_statement,
            balance_sheet=balance_sheet,
            cash_flow=cash_flow,
            ratios=ratios,
            analyst_reports=[],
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

    @staticmethod
    def _derive_ratios_from_statements(
        income_statement: list[dict[str, Any]],
        balance_sheet: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        net_profit_row = VnstockProvider._find_row(
            income_statement,
            include_terms=("net profit/(loss) after tax", "attributable to parent company"),
        )
        total_assets_row = VnstockProvider._find_row(balance_sheet, include_terms=("total assets",))
        equity_row = VnstockProvider._find_row(balance_sheet, include_terms=("owner's equity",))
        liabilities_row = VnstockProvider._find_row(balance_sheet, include_terms=("liabilities",))

        period_keys = VnstockProvider._extract_period_keys(
            [net_profit_row, total_assets_row, equity_row, liabilities_row]
        )
        ratios: list[dict[str, Any]] = []
        for period_key in period_keys:
            net_profit = safe_float((net_profit_row or {}).get(period_key), default=0.0)
            total_assets = safe_float((total_assets_row or {}).get(period_key), default=0.0)
            equity = safe_float((equity_row or {}).get(period_key), default=0.0)
            liabilities = safe_float((liabilities_row or {}).get(period_key), default=0.0)
            annualization_factor = 4.0 if "Q" in period_key.upper() else 1.0
            ratios.append(
                {
                    "period": period_key,
                    "roe": ((net_profit * annualization_factor) / equity) if equity else None,
                    "roa": ((net_profit * annualization_factor) / total_assets) if total_assets else None,
                    "debt_to_equity": (liabilities / equity) if equity else None,
                    "pe": None,
                }
            )
        return ratios

    @staticmethod
    def _find_row(rows: list[dict[str, Any]], include_terms: tuple[str, ...]) -> dict[str, Any] | None:
        lowered_terms = tuple(term.lower() for term in include_terms)
        for row in rows:
            haystack = f"{row.get('item', '')} {row.get('item_en', '')}".lower()
            if all(term in haystack for term in lowered_terms):
                return row
        for row in rows:
            haystack = f"{row.get('item', '')} {row.get('item_en', '')}".lower()
            if any(term in haystack for term in lowered_terms):
                return row
        return None

    @staticmethod
    def _extract_period_keys(rows: list[dict[str, Any] | None]) -> list[str]:
        keys: set[str] = set()
        for row in rows:
            if not row:
                continue
            for key in row.keys():
                if key not in {"item", "item_en", "item_id"}:
                    keys.add(str(key))
        return sorted(keys, reverse=True)
