from __future__ import annotations

from .models import NewsItem

POSITIVE_TERMS = {
    "tang truong",
    "vuot ke hoach",
    "mo rong",
    "ky luc",
    "loi nhuan tang",
    "mua",
    "nang hang",
    "ky vong",
    "tot",
    "ich cuc",
}

NEGATIVE_TERMS = {
    "giam",
    "thua lo",
    "rui ro",
    "bi xu phat",
    "canh bao",
    "ap luc",
    "suy giam",
    "ban rong",
    "xau",
    "tieu cuc",
}


def score_text(text: str) -> float:
    normalized = text.lower()
    score = 0.0
    for term in POSITIVE_TERMS:
        if term in normalized:
            score += 1.0
    for term in NEGATIVE_TERMS:
        if term in normalized:
            score -= 1.0
    return score


def label_from_score(score: float) -> str:
    if score >= 1:
        return "positive"
    if score <= -1:
        return "negative"
    return "neutral"


def enrich_news_sentiment(items: list[NewsItem]) -> list[NewsItem]:
    enriched: list[NewsItem] = []
    for item in items:
        score = score_text(f"{item.title} {item.summary}")
        item.sentiment_score = score
        item.sentiment_label = label_from_score(score)
        enriched.append(item)
    return enriched
