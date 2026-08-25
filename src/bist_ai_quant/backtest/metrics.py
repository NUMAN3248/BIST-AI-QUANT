"""Backtest performans metrikleri."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PerformanceMetrics:
    total_return_pct: float
    cagr_pct: float | None
    max_drawdown_pct: float
    sharpe_ratio: float | None
    win_rate_pct: float | None
    profit_factor: float | None
    num_trades: int

    def as_dict(self) -> dict:
        return {
            "total_return_pct": round(self.total_return_pct, 2),
            "cagr_pct": round(self.cagr_pct, 2) if self.cagr_pct is not None else None,
            "max_drawdown_pct": round(self.max_drawdown_pct, 2),
            "sharpe_ratio": round(self.sharpe_ratio, 2) if self.sharpe_ratio is not None else None,
            "win_rate_pct": round(self.win_rate_pct, 2) if self.win_rate_pct is not None else None,
            "profit_factor": round(self.profit_factor, 2) if self.profit_factor is not None else None,
            "num_trades": self.num_trades,
        }


def _max_drawdown(equity_curve: list[float]) -> float:
    peak = equity_curve[0]
    max_dd = 0.0
    for value in equity_curve:
        peak = max(peak, value)
        dd = (value - peak) / peak * 100.0
        max_dd = min(max_dd, dd)
    return max_dd


def _sharpe(daily_returns: list[float], risk_free_annual: float = 0.0) -> float | None:
    if len(daily_returns) < 2:
        return None
    mean = sum(daily_returns) / len(daily_returns)
    variance = sum((r - mean) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
    std = variance**0.5
    if std == 0:
        return None
    daily_rf = risk_free_annual / 252
    return (mean - daily_rf) / std * (252**0.5)


def compute_metrics(
    equity_curve: list[float],
    trade_pnls: list[float],
    trading_days_per_year: int = 252,
) -> PerformanceMetrics:
    if len(equity_curve) < 2:
        raise ValueError("equity_curve en az 2 nokta içermeli")

    total_return_pct = (equity_curve[-1] / equity_curve[0] - 1.0) * 100.0

    n_days = len(equity_curve) - 1
    years = n_days / trading_days_per_year
    cagr = None
    if years > 0 and equity_curve[0] > 0:
        ratio = equity_curve[-1] / equity_curve[0]
        if ratio > 0:
            cagr = ((ratio ** (1 / years)) - 1) * 100.0

    daily_returns = [
        (equity_curve[i] / equity_curve[i - 1] - 1.0) for i in range(1, len(equity_curve))
    ]

    max_dd = _max_drawdown(equity_curve)
    sharpe = _sharpe(daily_returns)

    wins = [p for p in trade_pnls if p > 0]
    losses = [p for p in trade_pnls if p < 0]
    win_rate = (len(wins) / len(trade_pnls) * 100.0) if trade_pnls else None
    profit_factor = None
    if losses:
        gross_loss = abs(sum(losses))
        if gross_loss > 0:
            profit_factor = sum(wins) / gross_loss if wins else 0.0

    return PerformanceMetrics(
        total_return_pct=total_return_pct,
        cagr_pct=cagr,
        max_drawdown_pct=max_dd,
        sharpe_ratio=sharpe,
        win_rate_pct=win_rate,
        profit_factor=profit_factor,
        num_trades=len(trade_pnls),
    )
