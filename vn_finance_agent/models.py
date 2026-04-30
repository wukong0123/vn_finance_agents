from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any


@dataclass(slots=True)
class CompanyProfile:
    ticker: str
    company_name: str
    short_name: str
    exchange: str
    industry: str
    website: str
    description: str
    risk_notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class PriceBar:
    ticker: str
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["date"] = self.date.isoformat()
        return payload


@dataclass(slots=True)
class NewsItem:
    ticker: str
    title: str
    published_at: str
    summary: str
    source_url: str
    source_name: str = ""
    sentiment_score: float = 0.0
    sentiment_label: str = "neutral"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class FinancialSnapshot:
    ticker: str
    period: str
    income_statement: list[dict[str, Any]]
    balance_sheet: list[dict[str, Any]]
    cash_flow: list[dict[str, Any]]
    ratios: list[dict[str, Any]]
    analyst_reports: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Recommendation:
    ticker: str
    stance: str
    confidence: str
    reasons: list[str]
    risks: list[str]
    disclaimer: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class AgentAnswer:
    ticker: str
    question: str
    answer: str
    evidence: dict[str, Any]
    recommendation: Recommendation

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "question": self.question,
            "answer": self.answer,
            "evidence": self.evidence,
            "recommendation": self.recommendation.to_dict(),
        }
