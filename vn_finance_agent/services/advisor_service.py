from __future__ import annotations

from ..models import FinancialSnapshot, NewsItem, PriceBar, Recommendation


class AdvisorService:
    DISCLAIMER = (
        "Day la danh gia tham khao phuc vu nghien cuu, khong phai khuyen nghi mua ban chinh thuc."
    )

    def build_recommendation(
        self,
        ticker: str,
        bars: list[PriceBar],
        news: list[NewsItem],
        financials: FinancialSnapshot,
        indicators: dict[str, list[dict[str, float | str | None]]],
    ) -> Recommendation:
        reasons: list[str] = []
        risks: list[str] = []
        score = 0

        if len(bars) >= 2 and bars[-1].close > bars[0].close:
            reasons.append("Gia dong cua cuoi ky cao hon dau ky, dong luc gia ngan han dang tich cuc.")
            score += 1
        else:
            risks.append("Xu huong gia ngan han khong ro rang hoac dang yeu.")
            score -= 1

        positive_news = sum(1 for item in news if item.sentiment_label == "positive")
        negative_news = sum(1 for item in news if item.sentiment_label == "negative")
        if positive_news > negative_news:
            reasons.append("Sentiment tin tuc nghieng tich cuc hon tieu cuc.")
            score += 1
        elif negative_news > positive_news:
            risks.append("Sentiment tin tuc dang nghiêng tieu cuc.")
            score -= 1

        latest_ratio = financials.ratios[0] if financials.ratios else {}
        roe = latest_ratio.get("roe")
        debt_to_equity = latest_ratio.get("debt_to_equity")
        pe = latest_ratio.get("pe")
        if isinstance(roe, (int, float)) and roe >= 0.15:
            reasons.append("ROE o muc kha, cho thay kha nang tao loi nhuan tren von tot.")
            score += 1
        if isinstance(debt_to_equity, (int, float)) and debt_to_equity > 1.5:
            risks.append("Don bay tai chinh cao, can theo doi ap luc no.")
            score -= 1
        if isinstance(pe, (int, float)) and pe > 25:
            risks.append("Dinh gia P/E dang cao, bien an toan co the khong lon.")

        rsi_points = indicators.get("rsi", [])
        if rsi_points:
            last_rsi = rsi_points[-1]["rsi"]
            if isinstance(last_rsi, (int, float)) and last_rsi >= 70:
                risks.append("RSI dang trong vung qua mua, de xuat tranh mua duoi gia.")
            elif isinstance(last_rsi, (int, float)) and last_rsi <= 30:
                reasons.append("RSI o vung qua ban, co the phu hop chien luoc quan sat bat day co ky luat.")

        if score >= 2:
            stance = "bullish"
            confidence = "medium"
        elif score <= -1:
            stance = "cautious"
            confidence = "medium"
        else:
            stance = "neutral"
            confidence = "low"

        if not reasons:
            reasons.append("Chua du tin hieu de ket luan ro rang, can them du lieu va bo loc theo nganh.")
        if not risks:
            risks.append("Thi truong chung va thanh khoan co the lam sai lech ky vong ngan han.")

        return Recommendation(
            ticker=ticker.upper(),
            stance=stance,
            confidence=confidence,
            reasons=reasons,
            risks=risks,
            disclaimer=self.DISCLAIMER,
        )
