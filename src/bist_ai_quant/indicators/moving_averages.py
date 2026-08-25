"""Basit ve üstel hareketli ortalama hesaplamaları.

Bağımlılıksız (saf Python) — test edilmesi ve doğruluğunun denetlenmesi kolay
olsun diye numpy/pandas kullanılmadı. Performans kritik hale gelirse ileride
vektörize edilebilir; API aynı kalacak şekilde tasarlandı.
"""

from __future__ import annotations


def sma(values: list[float], period: int) -> list[float | None]:
    """Basit hareketli ortalama. İlk (period-1) eleman None döner."""
    if period <= 0:
        raise ValueError("period > 0 olmalı")
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    window_sum = sum(values[:period])
    out[period - 1] = window_sum / period
    for i in range(period, len(values)):
        window_sum += values[i] - values[i - period]
        out[i] = window_sum / period
    return out


def ema(values: list[float], period: int) -> list[float | None]:
    """Üstel hareketli ortalama. İlk (period-1) eleman None; period'inci
    değer SMA ile başlatılır (yaygın yaklaşım)."""
    if period <= 0:
        raise ValueError("period > 0 olmalı")
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    k = 2 / (period + 1)
    seed = sum(values[:period]) / period
    out[period - 1] = seed
    prev = seed
    for i in range(period, len(values)):
        prev = values[i] * k + prev * (1 - k)
        out[i] = prev
    return out


def slope_pct(ma_values: list[float | None], index: int, lookback: int = 5) -> float | None:
    """Verilen index'teki MA değerinin, `lookback` bar önceki değerine göre
    yüzdesel eğimini döndürür. Yeterli veri yoksa None."""
    if index - lookback < 0:
        return None
    current = ma_values[index]
    past = ma_values[index - lookback]
    if current is None or past is None or past == 0:
        return None
    return (current - past) / abs(past) * 100.0
