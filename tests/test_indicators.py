from bist_ai_quant.indicators.momentum import macd, rsi
from bist_ai_quant.indicators.moving_averages import ema, slope_pct, sma
from bist_ai_quant.indicators.volatility import atr, bollinger_bands, true_range


def test_sma_basic():
    values = [1, 2, 3, 4, 5]
    result = sma(values, 3)
    assert result[:2] == [None, None]
    assert result[2] == 2.0   # (1+2+3)/3
    assert result[3] == 3.0   # (2+3+4)/3
    assert result[4] == 4.0   # (3+4+5)/3


def test_sma_period_must_be_positive():
    import pytest

    with pytest.raises(ValueError):
        sma([1, 2, 3], 0)


def test_ema_length_matches_input():
    values = [float(x) for x in range(1, 51)]
    result = ema(values, 10)
    assert len(result) == len(values)
    assert result[8] is None
    assert result[9] is not None


def test_ema_converges_towards_trend():
    # Sabit değerlerde EMA, o değere eşit olmalı
    values = [10.0] * 30
    result = ema(values, 5)
    assert result[-1] == 10.0


def test_slope_pct_positive_for_uptrend():
    ma_values = [None, None, 10.0, 11.0, 12.0, 13.0, 14.0]
    result = slope_pct(ma_values, index=6, lookback=4)
    assert result is not None
    assert result > 0


def test_rsi_range_is_bounded():
    values = [10 + (i % 5) * 0.3 for i in range(60)]
    result = rsi(values, period=14)
    for v in result:
        if v is not None:
            assert 0.0 <= v <= 100.0


def test_rsi_all_up_moves_approaches_100():
    values = [10 + i for i in range(30)]  # sürekli artış
    result = rsi(values, period=14)
    last = [v for v in result if v is not None][-1]
    assert last > 90


def test_macd_returns_equal_length_lists():
    values = [10 + (i % 7) * 0.5 for i in range(80)]
    result = macd(values)
    assert len(result.macd) == len(values)
    assert len(result.signal) == len(values)
    assert len(result.histogram) == len(values)


def test_true_range_first_bar_is_high_minus_low():
    highs = [12.0, 13.0]
    lows = [10.0, 10.5]
    closes = [11.0, 12.5]
    tr = true_range(highs, lows, closes)
    assert tr[0] == 2.0


def test_atr_positive_when_available():
    highs = [10 + (i % 3) * 0.5 for i in range(30)]
    lows = [9 + (i % 3) * 0.3 for i in range(30)]
    closes = [9.5 + (i % 3) * 0.4 for i in range(30)]
    result = atr(highs, lows, closes, period=14)
    values = [v for v in result if v is not None]
    assert len(values) > 0
    assert all(v >= 0 for v in values)


def test_bollinger_upper_above_lower():
    values = [10 + (i % 10) * 0.2 for i in range(50)]
    bands = bollinger_bands(values, period=20)
    for u, l in zip(bands.upper, bands.lower):
        if u is not None and l is not None:
            assert u >= l
