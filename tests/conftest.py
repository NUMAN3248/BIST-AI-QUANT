import random
from datetime import date, timedelta

import pytest

from bist_ai_quant.data.models import Bar, Series


def _make_series(symbol: str, n: int = 400, seed: int = 7, start_price: float = 20.0) -> Series:
    rng = random.Random(seed)
    price = start_price
    d = date(2023, 1, 2)
    bars = []
    for _ in range(n):
        while d.weekday() >= 5:
            d += timedelta(days=1)
        ret = 0.0002 + rng.gauss(0, 0.018)
        o = price
        c = max(0.5, price * (1 + ret))
        h = max(o, c) * (1 + abs(rng.gauss(0, 0.006)))
        l = min(o, c) * (1 - abs(rng.gauss(0, 0.006)))
        v = rng.uniform(500_000, 3_000_000)
        bars.append(Bar(symbol=symbol, dt=d, open=o, high=h, low=l, close=c, volume=v))
        price = c
        d += timedelta(days=1)
    series = Series(symbol=symbol, bars=bars)
    series.validate()
    return series


@pytest.fixture
def sample_series() -> Series:
    return _make_series("TESTHISSE", n=400)


@pytest.fixture
def short_series() -> Series:
    return _make_series("KISASERI", n=10)
