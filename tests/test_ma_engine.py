from datetime import date, timedelta

from bist_ai_quant.data.models import Bar, Series
from bist_ai_quant.ma_engine.reaction_engine import MAReactionEngine


def _flat_series(n=200, price=10.0):
    d = date(2023, 1, 2)
    bars = []
    for _ in range(n):
        while d.weekday() >= 5:
            d += timedelta(days=1)
        bars.append(Bar("FLAT", d, open=price, high=price * 1.001, low=price * 0.999, close=price, volume=1000))
        d += timedelta(days=1)
    return Series("FLAT", bars)


def _uptrend_series(n=200, start=10.0, daily_pct=0.005):
    d = date(2023, 1, 2)
    bars = []
    price = start
    for _ in range(n):
        while d.weekday() >= 5:
            d += timedelta(days=1)
        close = price * (1 + daily_pct)
        high = close * 1.002
        low = price * 0.998
        bars.append(Bar("UP", d, open=price, high=high, low=low, close=close, volume=1000))
        price = close
        d += timedelta(days=1)
    return Series("UP", bars)


def test_engine_runs_on_default_periods(sample_series):
    engine = MAReactionEngine(series=sample_series)
    snapshot = engine.snapshot()
    assert set(snapshot.keys()) == {34, 55, 89, 144, 233, 377}


def test_snapshot_role_for_flat_series():
    series = _flat_series(n=100)
    engine = MAReactionEngine(series=series, periods=(10, 20))
    snapshot = engine.snapshot()
    # Fiyat sabit -> MA'ya çok yakın -> "kritik" rolü beklenir
    assert snapshot[10].role() in {"kritik", "destek", "direnç"}


def test_uptrend_series_slope_is_positive():
    series = _uptrend_series(n=150)
    engine = MAReactionEngine(series=series, periods=(20,))
    snapshot = engine.snapshot()
    assert snapshot[20].slope_pct is not None
    assert snapshot[20].slope_pct > 0


def test_ma_alignment_uptrend_is_ascending():
    series = _uptrend_series(n=400)
    engine = MAReactionEngine(series=series, periods=(10, 20, 50))
    alignment = engine.ma_alignment()
    # Güçlü, sürekli yükseliş trendinde küçük periyotlu MA en üstte olmalı
    assert alignment[0] == 10


def test_summary_sample_size_matches_touches():
    series = _flat_series(n=150)
    engine = MAReactionEngine(series=series, periods=(10,))
    summary = engine.summary()
    assert summary[10].sample_size == summary[10].touches
    assert summary[10].touches >= 0


def test_summary_positive_reaction_rate_between_0_and_100():
    series = _uptrend_series(n=300)
    engine = MAReactionEngine(series=series, periods=(20, 50))
    summary = engine.summary()
    for s in summary.values():
        if s.positive_reaction_rate is not None:
            assert 0.0 <= s.positive_reaction_rate <= 100.0


def test_short_series_does_not_crash(short_series):
    engine = MAReactionEngine(series=short_series, periods=(5,))
    snapshot = engine.snapshot()
    # 10 barlık seri, 5'lik MA için yeterli olsa da genel akış hata vermemeli
    assert 5 in snapshot
