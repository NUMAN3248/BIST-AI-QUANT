"""Volatilite indikatörleri: ATR, Bollinger Bantları."""

from __future__ import annotations

from typing import NamedTuple

from .moving_averages import sma


def true_range(highs: list[float], lows: list[float], closes: list[float]) -> list[float]:
    n = len(closes)
    tr = [0.0] * n
    if n == 0:
        return tr
    tr[0] = highs[0] - lows[0]
    for i in range(1, n):
        tr[i] = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
    return tr


def atr(
    highs: list[float], lows: list[float], closes: list[float], period: int = 14
) -> list[float | None]:
    tr = true_range(highs, lows, closes)
    n = len(tr)
    out: list[float | None] = [None] * n
    if n < period:
        return out
    first = sum(tr[:period]) / period
    out[period - 1] = first
    prev = first
    for i in range(period, n):
        prev = (prev * (period - 1) + tr[i]) / period
        out[i] = prev
    return out


class BollingerBands(NamedTuple):
    middle: list[float | None]
    upper: list[float | None]
    lower: list[float | None]


def bollinger_bands(values: list[float], period: int = 20, num_std: float = 2.0) -> BollingerBands:
    middle = sma(values, period)
    upper: list[float | None] = [None] * len(values)
    lower: list[float | None] = [None] * len(values)

    for i in range(len(values)):
        if middle[i] is None:
            continue
        window = values[i - period + 1 : i + 1]
        mean = middle[i]
        variance = sum((v - mean) ** 2 for v in window) / period
        std = variance**0.5
        upper[i] = mean + num_std * std
        lower[i] = mean - num_std * std

    return BollingerBands(middle=middle, upper=upper, lower=lower)
