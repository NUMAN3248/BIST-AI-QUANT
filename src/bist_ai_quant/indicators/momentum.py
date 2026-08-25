"""Momentum indikatörleri: RSI, MACD."""

from __future__ import annotations

from typing import NamedTuple

from .moving_averages import ema


def rsi(values: list[float], period: int = 14) -> list[float | None]:
    """Wilder'in klasik RSI hesaplaması."""
    n = len(values)
    out: list[float | None] = [None] * n
    if n <= period:
        return out

    gains = []
    losses = []
    for i in range(1, n):
        change = values[i] - values[i - 1]
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    def _rsi_from_avgs(ag: float, al: float) -> float:
        if al == 0:
            return 100.0
        rs = ag / al
        return 100.0 - (100.0 / (1.0 + rs))

    out[period] = _rsi_from_avgs(avg_gain, avg_loss)

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        out[i + 1] = _rsi_from_avgs(avg_gain, avg_loss)

    return out


class MACDResult(NamedTuple):
    macd: list[float | None]
    signal: list[float | None]
    histogram: list[float | None]


def macd(
    values: list[float],
    fast: int = 12,
    slow: int = 26,
    signal_period: int = 9,
) -> MACDResult:
    fast_ema = ema(values, fast)
    slow_ema = ema(values, slow)

    macd_line: list[float | None] = []
    for f, s in zip(fast_ema, slow_ema):
        if f is None or s is None:
            macd_line.append(None)
        else:
            macd_line.append(f - s)

    # Sinyal çizgisi, MACD'nin (None olmayan kısmının) EMA'sıdır.
    valid = [v for v in macd_line if v is not None]
    signal_valid = ema(valid, signal_period)

    signal_line: list[float | None] = [None] * len(macd_line)
    first_valid_idx = next((i for i, v in enumerate(macd_line) if v is not None), None)
    if first_valid_idx is not None:
        for offset, sig in enumerate(signal_valid):
            signal_line[first_valid_idx + offset] = sig

    histogram: list[float | None] = []
    for m, s in zip(macd_line, signal_line):
        if m is None or s is None:
            histogram.append(None)
        else:
            histogram.append(m - s)

    return MACDResult(macd=macd_line, signal=signal_line, histogram=histogram)
