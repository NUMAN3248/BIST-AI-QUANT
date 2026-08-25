"""Basit, gerçekçi maliyetli (komisyon + slippage) backtest motoru.

Bilinçli olarak sade tutuldu: tek sembol, long-only (açığa satış yok),
"tüm sermaye ile al / tüm pozisyonu kapat" mantığı. Amaç, karmaşık bir
portföy motoru değil; bir stratejinin/sinyalin **gerçekçi maliyetler altında**
ne yaptığını hızlıca görebilmek. Çoklu sembol / pozisyon boyutlandırma /
walk-forward gibi genişletmeler roadmap'te V0.5+ olarak planlı.

Look-ahead bias'a karşı önlem: strateji fonksiyonu her `idx` için SADECE
`series.bars[:idx+1]` aralığındaki veriyi görebilir; motor bunu garanti eder.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Literal

from ..data.models import Series
from .metrics import PerformanceMetrics, compute_metrics

Signal = Literal["BUY", "SELL", "HOLD"]
StrategyFn = Callable[[Series], Signal]
"""Strateji fonksiyonu: kendisine kadar olan veriyi içeren bir Series alır,
   "BUY" / "SELL" / "HOLD" döndürür. Sadece parametre olarak verilen Series'i
   görebilir — geleceği göremez."""


@dataclass
class Trade:
    entry_date: date
    entry_price: float
    exit_date: date | None = None
    exit_price: float | None = None

    @property
    def pnl_pct(self) -> float | None:
        if self.exit_price is None:
            return None
        return (self.exit_price - self.entry_price) / self.entry_price * 100.0


@dataclass
class BacktestResult:
    equity_curve: list[float]
    dates: list[date]
    trades: list[Trade]
    metrics: PerformanceMetrics


@dataclass
class BacktestEngine:
    series: Series
    initial_capital: float = 100_000.0
    commission_pct: float = 0.10   # işlem başına, tek yönde (BIST tipik aracı kurum komisyonu ~%0.05-0.20)
    slippage_pct: float = 0.05     # emrin gerçekleşme fiyatındaki kayma

    def run(self, strategy_fn: StrategyFn) -> BacktestResult:
        bars = self.series.bars
        cash = self.initial_capital
        shares = 0.0
        equity_curve: list[float] = []
        dates: list[date] = []
        trades: list[Trade] = []
        open_trade: Trade | None = None

        cost_multiplier_buy = 1 + (self.commission_pct + self.slippage_pct) / 100.0
        cost_multiplier_sell = 1 - (self.commission_pct + self.slippage_pct) / 100.0

        for idx in range(len(bars)):
            # Look-ahead bias'a karşı: stratejiye sadece bugüne kadarki veri verilir.
            visible = Series(symbol=self.series.symbol, bars=bars[: idx + 1])
            signal = strategy_fn(visible)
            bar = bars[idx]

            if signal == "BUY" and shares == 0:
                fill_price = bar.close * cost_multiplier_buy
                shares = cash / fill_price
                cash = 0.0
                open_trade = Trade(entry_date=bar.dt, entry_price=fill_price)

            elif signal == "SELL" and shares > 0:
                fill_price = bar.close * cost_multiplier_sell
                cash = shares * fill_price
                shares = 0.0
                if open_trade is not None:
                    open_trade.exit_date = bar.dt
                    open_trade.exit_price = fill_price
                    trades.append(open_trade)
                    open_trade = None

            equity = cash + shares * bar.close
            equity_curve.append(equity)
            dates.append(bar.dt)

        # Backtest sonunda hâlâ açık pozisyon varsa, son fiyattan kapat
        # (raporlama amaçlı; gerçek hayatta pozisyon açık kalabilir).
        if shares > 0 and open_trade is not None:
            last_bar = bars[-1]
            fill_price = last_bar.close * cost_multiplier_sell
            open_trade.exit_date = last_bar.dt
            open_trade.exit_price = fill_price
            trades.append(open_trade)

        trade_pnls = [t.pnl_pct for t in trades if t.pnl_pct is not None]
        metrics = compute_metrics(equity_curve, trade_pnls)

        return BacktestResult(
            equity_curve=equity_curve,
            dates=dates,
            trades=trades,
            metrics=metrics,
        )
