"""Komut satırı arayüzü.

Kullanım:
    python -m bist_ai_quant.cli analyze --file data.csv --symbol PARSAN
    python -m bist_ai_quant.cli backtest --file data.csv --symbol PARSAN
"""

from __future__ import annotations

import argparse
import json
import sys

from .backtest.engine import BacktestEngine
from .data.loader import CSVSource
from .decision.scoring import score_symbol
from .ma_engine.reaction_engine import MAReactionEngine
from .strategies import simple_ma_reaction_strategy


def _load_series(args: argparse.Namespace):
    """--file veya --live'a göre veriyi yükler. İkisi de yoksa hata verir."""
    if getattr(args, "live", False):
        try:
            from .data.live import YahooFinanceSource
        except ImportError as exc:
            print(
                "Canlı veri için 'yfinance' gerekli.\n"
                "Kurulum: pip install \"bist-ai-quant[live]\"",
                file=sys.stderr,
            )
            raise SystemExit(1) from exc

        print(
            f"[UYARI] '{args.symbol}' için Yahoo Finance'ten GECİKMELİ veri "
            "çekiliyor. Bu, gerçek zamanlı/algoritmik kullanım için uygun "
            "değildir — sadece araştırma amaçlıdır. (bkz. docs/data-providers.md)",
            file=sys.stderr,
        )
        source = YahooFinanceSource()
        return source.fetch_history(args.symbol, lookback_days=args.lookback_days)

    if not args.file:
        print("Hata: --file veya --live belirtmelisiniz.", file=sys.stderr)
        raise SystemExit(1)

    source = CSVSource(args.file)
    return source.load(args.symbol)


def _cmd_analyze(args: argparse.Namespace) -> None:
    series = _load_series(args)

    breakdown = score_symbol(series)
    engine = MAReactionEngine(series=series)
    snapshot = engine.snapshot()
    summary = engine.summary()

    print(f"\n{'='*50}")
    print(f"  {series.symbol}  —  {len(series)} bar")
    print(f"{'='*50}")
    print(f"\nGENEL SKOR : {breakdown.overall_score:.1f}/100  ({breakdown.suggestion})")
    print(f"  Teknik      : {breakdown.technical_score:.1f}")
    print(f"  MA Reaction : {breakdown.ma_reaction_score:.1f}")
    print(f"  Risk        : {breakdown.risk_score:.1f}")

    if breakdown.reasons_positive:
        print("\nPozitif nedenler:")
        for r in breakdown.reasons_positive:
            print(f"  + {r}")
    if breakdown.reasons_negative:
        print("\nNegatif nedenler:")
        for r in breakdown.reasons_negative:
            print(f"  - {r}")

    print(f"\n{'MA':>6} | {'Değer':>10} | {'Uzaklık%':>9} | {'Eğim%':>7} | {'Rol':<10} | {'Temas(n)':>8} | {'Poz.Tepki%':>10}")
    print("-" * 80)
    for period in engine.periods:
        snap = snapshot[period]
        summ = summary[period]
        value = f"{snap.value:.2f}" if snap.value is not None else "-"
        dist = f"{snap.distance_pct:+.2f}" if snap.distance_pct is not None else "-"
        slope = f"{snap.slope_pct:+.2f}" if snap.slope_pct is not None else "-"
        rate = (
            f"{summ.positive_reaction_rate:.1f}"
            if summ.positive_reaction_rate is not None
            else "-"
        )
        print(
            f"{period:>6} | {value:>10} | {dist:>9} | {slope:>7} | "
            f"{snap.role():<10} | {summ.sample_size:>8} | {rate:>10}"
        )

    if args.json:
        print("\n--- JSON ---")
        print(
            json.dumps(
                {
                    "score": breakdown.as_dict(),
                    "ma_summary": {p: s.as_dict() for p, s in summary.items()},
                },
                ensure_ascii=False,
                indent=2,
            )
        )


def _cmd_backtest(args: argparse.Namespace) -> None:
    series = _load_series(args)

    engine = BacktestEngine(
        series=series,
        initial_capital=args.capital,
        commission_pct=args.commission,
        slippage_pct=args.slippage,
    )
    result = engine.run(simple_ma_reaction_strategy)

    print(f"\n{'='*50}")
    print(f"  BACKTEST — {series.symbol}  ({len(series)} bar)")
    print("  Örnek strateji: simple_ma_reaction_strategy (bkz. strategies.py)")
    print(f"{'='*50}\n")

    m = result.metrics
    print(f"Toplam getiri     : {m.total_return_pct:+.2f}%")
    print(f"CAGR              : {m.cagr_pct:+.2f}%" if m.cagr_pct is not None else "CAGR              : -")
    print(f"Maks. drawdown    : {m.max_drawdown_pct:.2f}%")
    print(f"Sharpe oranı      : {m.sharpe_ratio:.2f}" if m.sharpe_ratio is not None else "Sharpe oranı      : -")
    print(f"İşlem sayısı      : {m.num_trades}")
    print(f"Kazanma oranı     : {m.win_rate_pct:.1f}%" if m.win_rate_pct is not None else "Kazanma oranı     : -")
    print(f"Profit factor     : {m.profit_factor:.2f}" if m.profit_factor is not None else "Profit factor     : -")

    print("\nUYARI: Bu, komisyon+slippage dahil ama walk-forward/out-of-sample")
    print("doğrulaması yapılmamış BASİT bir backtest'tir. Sonuçlar yatırım")
    print("tavsiyesi değildir; overfitting riskine karşı temkinli yorumlayın.")


def _cmd_fetch(args: argparse.Namespace) -> None:
    try:
        from .data.live import YahooFinanceSource
    except ImportError as exc:
        print(
            "Canlı veri için 'yfinance' gerekli.\n"
            "Kurulum: pip install \"bist-ai-quant[live]\"",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    print(
        f"[UYARI] '{args.symbol}' için Yahoo Finance'ten GECİKMELİ veri "
        "çekiliyor (araştırma amaçlı, gerçek zamanlı değil).",
        file=sys.stderr,
    )
    source = YahooFinanceSource()
    series = source.fetch_history(args.symbol, lookback_days=args.lookback_days)

    import csv

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "open", "high", "low", "close", "volume"])
        for bar in series.bars:
            writer.writerow(
                [bar.dt.isoformat(), bar.open, bar.high, bar.low, bar.close, bar.volume]
            )

    print(f"{len(series)} bar '{args.out}' dosyasına kaydedildi.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bist-ai-quant")
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Bir hisseyi analiz et")
    p_analyze.add_argument("--file", default=None, help="OHLCV CSV dosya yolu")
    p_analyze.add_argument("--symbol", required=True, help="Sembol adı (ör. PARSAN)")
    p_analyze.add_argument("--live", action="store_true", help="Yahoo Finance'ten gecikmeli canlı veri çek")
    p_analyze.add_argument("--lookback-days", type=int, default=500, dest="lookback_days")
    p_analyze.add_argument("--json", action="store_true", help="JSON çıktı da ekle")
    p_analyze.set_defaults(func=_cmd_analyze)

    p_bt = sub.add_parser("backtest", help="Örnek stratejiyle basit backtest çalıştır")
    p_bt.add_argument("--file", default=None, help="OHLCV CSV dosya yolu")
    p_bt.add_argument("--symbol", required=True, help="Sembol adı")
    p_bt.add_argument("--live", action="store_true", help="Yahoo Finance'ten gecikmeli canlı veri çek")
    p_bt.add_argument("--lookback-days", type=int, default=500, dest="lookback_days")
    p_bt.add_argument("--capital", type=float, default=100_000.0)
    p_bt.add_argument("--commission", type=float, default=0.10, help="Yüzde, işlem başına")
    p_bt.add_argument("--slippage", type=float, default=0.05, help="Yüzde, işlem başına")
    p_bt.set_defaults(func=_cmd_backtest)

    p_fetch = sub.add_parser("fetch", help="Canlı veriyi çekip CSV olarak kaydet")
    p_fetch.add_argument("--symbol", required=True, help="Sembol adı (ör. PARSAN)")
    p_fetch.add_argument("--out", required=True, help="Kaydedilecek CSV yolu")
    p_fetch.add_argument("--lookback-days", type=int, default=500, dest="lookback_days")
    p_fetch.set_defaults(func=_cmd_fetch)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
