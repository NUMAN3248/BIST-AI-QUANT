from bist_ai_quant.backtest.engine import BacktestEngine
from bist_ai_quant.strategies import simple_ma_reaction_strategy


def _always_hold(series):
    return "HOLD"


def _buy_once_then_hold(series):
    # İlk uygun günde al, sonra hiç satma (basit bir "buy & hold" testi)
    if len(series) < 5:
        return "HOLD"
    if len(series) == 5:
        return "BUY"
    return "HOLD"


def test_backtest_hold_only_keeps_capital_flat(sample_series):
    engine = BacktestEngine(series=sample_series, initial_capital=100_000, commission_pct=0, slippage_pct=0)
    result = engine.run(_always_hold)
    assert all(abs(v - 100_000) < 1e-6 for v in result.equity_curve)
    assert result.metrics.num_trades == 0


def test_backtest_buy_and_hold_produces_one_open_position(sample_series):
    engine = BacktestEngine(series=sample_series, initial_capital=100_000, commission_pct=0.1, slippage_pct=0.05)
    result = engine.run(_buy_once_then_hold)
    # Backtest sonunda pozisyon otomatik kapatılır -> tam olarak 1 trade olmalı
    assert len(result.trades) == 1
    assert result.metrics.num_trades == 1


def test_backtest_equity_curve_length_matches_bars(sample_series):
    engine = BacktestEngine(series=sample_series)
    result = engine.run(_always_hold)
    assert len(result.equity_curve) == len(sample_series)
    assert len(result.dates) == len(sample_series)


def test_backtest_with_sample_strategy_does_not_crash(sample_series):
    engine = BacktestEngine(series=sample_series)
    result = engine.run(simple_ma_reaction_strategy)
    assert result.metrics.total_return_pct is not None


def test_commission_and_slippage_reduce_returns_vs_free_execution(sample_series):
    cheap = BacktestEngine(series=sample_series, commission_pct=0, slippage_pct=0)
    expensive = BacktestEngine(series=sample_series, commission_pct=1.0, slippage_pct=1.0)

    r_cheap = cheap.run(_buy_once_then_hold)
    r_expensive = expensive.run(_buy_once_then_hold)

    assert r_expensive.equity_curve[-1] <= r_cheap.equity_curve[-1]
