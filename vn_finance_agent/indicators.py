from __future__ import annotations

from typing import Iterable

from .models import PriceBar


def compute_sma(bars: Iterable[PriceBar], window_size: int) -> list[dict[str, float | str | None]]:
    bars = list(bars)
    closes = [bar.close for bar in bars]
    results: list[dict[str, float | str | None]] = []
    for index, bar in enumerate(bars):
        if index + 1 < window_size:
            sma = None
        else:
            window = closes[index + 1 - window_size : index + 1]
            sma = sum(window) / window_size
        results.append({"date": bar.date.isoformat(), "sma": sma})
    return results


def compute_rsi(bars: Iterable[PriceBar], window_size: int = 14) -> list[dict[str, float | str | None]]:
    bars = list(bars)
    closes = [bar.close for bar in bars]
    if len(closes) < 2:
        return [{"date": bar.date.isoformat(), "rsi": None} for bar in bars]

    gains: list[float] = [0.0]
    losses: list[float] = [0.0]
    for prev, curr in zip(closes, closes[1:]):
        delta = curr - prev
        gains.append(max(delta, 0.0))
        losses.append(abs(min(delta, 0.0)))

    results: list[dict[str, float | str | None]] = []
    for index, bar in enumerate(bars):
        if index < window_size:
            rsi = None
        else:
            avg_gain = sum(gains[index + 1 - window_size : index + 1]) / window_size
            avg_loss = sum(losses[index + 1 - window_size : index + 1]) / window_size
            if avg_loss == 0:
                rsi = 100.0
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
        results.append({"date": bar.date.isoformat(), "rsi": rsi})
    return results
