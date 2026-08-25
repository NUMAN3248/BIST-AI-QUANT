"""Basit, örnek bir strateji.

Bu, "gerçek bir alım-satım stratejisi" olarak sunulmaz — sadece backtest
motorunun ve MA Reaction Engine'in nasıl birlikte kullanılacağını gösteren
referans bir örnektir. Gerçek kullanım için kendi stratejinizi bu imzayla
(`Series -> "BUY"/"SELL"/"HOLD"`) yazıp `BacktestEngine.run()`'a
verebilirsiniz.
"""

from __future__ import annotations

from .data.models import Series
from .ma_engine.reaction_engine import MAReactionEngine


def simple_ma_reaction_strategy(series: Series) -> str:
    """Çok basit örnek kural:
    - Kapanış 34, 55 ve 89 MA'ların ÜZERİNDEYSE ve 34>55>89 dizilimi varsa -> BUY
    - Kapanış 89 MA'nın ALTINDAYSE -> SELL
    - Diğer durumlarda -> HOLD

    Bu kural bilinçli olarak basit tutuldu; amaç gerçek bir "edge" iddia etmek
    değil, backtest altyapısının uçtan uca çalıştığını göstermektir.
    """
    if len(series) < 90:
        return "HOLD"

    engine = MAReactionEngine(series=series, periods=(34, 55, 89))
    snapshot = engine.snapshot()

    d34 = snapshot[34].distance_pct
    d55 = snapshot[55].distance_pct
    d89 = snapshot[89].distance_pct

    if d34 is None or d55 is None or d89 is None:
        return "HOLD"

    alignment = engine.ma_alignment()

    if d34 > 0 and d55 > 0 and d89 > 0 and alignment == [34, 55, 89]:
        return "BUY"
    if d89 < 0:
        return "SELL"
    return "HOLD"
