"""Açıklanabilir skor motoru.

Amaç: tek bir "AL/SAT" kelimesi üretmek değil; her alt bileşenin skorunu ve
kısa gerekçesini görünür tutarak nihai skoru oluşturmak. İleride bir AI/LLM
katmanı eklendiğinde bile bu yapısal veri, "neden bu skor?" sorusuna zemin
oluşturur.

Bu modül **yatırım tavsiyesi üretmez**; yalnızca girilen verinin yapısal bir
özetini, 0-100 aralığında açıklanabilir bir skora dönüştürür.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..data.models import Series
from ..indicators.momentum import macd, rsi
from ..ma_engine.reaction_engine import MAReactionEngine


@dataclass
class ScoreBreakdown:
    symbol: str
    technical_score: float
    ma_reaction_score: float
    risk_score: float
    overall_score: float
    reasons_positive: list[str] = field(default_factory=list)
    reasons_negative: list[str] = field(default_factory=list)
    suggestion: str = "BEKLE"

    def as_dict(self) -> dict[str, object]:
        return {
            "symbol": self.symbol,
            "technical_score": round(self.technical_score, 1),
            "ma_reaction_score": round(self.ma_reaction_score, 1),
            "risk_score": round(self.risk_score, 1),
            "overall_score": round(self.overall_score, 1),
            "suggestion": self.suggestion,
            "reasons_positive": self.reasons_positive,
            "reasons_negative": self.reasons_negative,
        }


def _technical_score(series: Series) -> tuple[float, list[str], list[str]]:
    closes = series.closes
    pos, neg = [], []

    rsi_vals = rsi(closes, 14)
    last_rsi = rsi_vals[-1]
    rsi_component = 50.0
    if last_rsi is not None:
        if last_rsi < 30:
            rsi_component = 70.0
            pos.append(f"RSI aşırı satım bölgesinde ({last_rsi:.1f})")
        elif last_rsi > 70:
            rsi_component = 30.0
            neg.append(f"RSI aşırı alım bölgesinde ({last_rsi:.1f})")
        else:
            rsi_component = 50.0 + (last_rsi - 50)  # nötr etrafında hafif eğim

    macd_result = macd(closes)
    macd_component = 50.0
    if macd_result.histogram and macd_result.histogram[-1] is not None:
        hist = macd_result.histogram[-1]
        if hist > 0:
            macd_component = 65.0
            pos.append("MACD histogramı pozitif")
        else:
            macd_component = 35.0
            neg.append("MACD histogramı negatif")

    score = (rsi_component + macd_component) / 2
    return max(0.0, min(100.0, score)), pos, neg


def _ma_reaction_score(engine: MAReactionEngine) -> tuple[float, list[str], list[str]]:
    snapshot = engine.snapshot()
    pos, neg = [], []
    above_count = 0
    total = 0

    for period, snap in sorted(snapshot.items()):
        if snap.distance_pct is None:
            continue
        total += 1
        if snap.distance_pct > 0:
            above_count += 1
        role = snap.role()
        if snap.touch_today:
            pos.append(f"{period} MA'ya bugün temas ({role})")
        if snap.cross_today == "up":
            pos.append(f"{period} MA yukarı kırıldı")
        elif snap.cross_today == "down":
            neg.append(f"{period} MA aşağı kırıldı")

    if total == 0:
        return 50.0, pos, neg

    ratio = above_count / total
    score = ratio * 100.0

    alignment = engine.ma_alignment()
    if alignment == sorted(alignment):
        pos.append("MA'lar yükseliş dizilimi gösteriyor (küçükten büyüğe sıralı)")
        score = min(100.0, score + 10)
    elif alignment == sorted(alignment, reverse=True):
        neg.append("MA'lar düşüş dizilimi gösteriyor (büyükten küçüğe sıralı)")
        score = max(0.0, score - 10)

    return max(0.0, min(100.0, score)), pos, neg


def _risk_score(series: Series) -> tuple[float, list[str], list[str]]:
    """Basit bir volatilite tabanlı risk skoru (yüksek = daha riskli).
    NOT: Bu bilinçli olarak basit tutuldu; V0.6+'da likidite, spread,
    sektör korelasyonu gibi faktörlerle genişletilecek (bkz. docs/roadmap.md).
    """
    closes = series.closes
    if len(closes) < 20:
        return 50.0, [], ["Risk skoru için yeterli veri yok (< 20 bar)"]

    returns = [
        (closes[i] - closes[i - 1]) / closes[i - 1] for i in range(1, len(closes))
    ]
    recent = returns[-20:]
    mean = sum(recent) / len(recent)
    variance = sum((r - mean) ** 2 for r in recent) / len(recent)
    daily_vol = variance**0.5
    annualized_vol_pct = daily_vol * (252**0.5) * 100

    neg, pos = [], []
    # Basit ölçekleme: %20 yıllık vol -> ~20 risk puanı, %80 -> ~80 risk puanı
    risk = max(0.0, min(100.0, annualized_vol_pct))
    if annualized_vol_pct > 60:
        neg.append(f"Yıllıklandırılmış volatilite yüksek (~%{annualized_vol_pct:.0f})")
    else:
        pos.append(f"Yıllıklandırılmış volatilite makul (~%{annualized_vol_pct:.0f})")

    return risk, pos, neg


def score_symbol(
    series: Series,
    periods: tuple | None = None,
) -> ScoreBreakdown:
    """Bir hisse için açıklanabilir skor üretir.

    overall_score = teknik ve MA-reaction skorlarının ortalaması,
    risk skoru yüksekse (riskli) overall_score aşağı çekilir.
    """
    engine = MAReactionEngine(series=series, periods=periods or MAReactionEngine.periods)

    tech_score, tech_pos, tech_neg = _technical_score(series)
    ma_score, ma_pos, ma_neg = _ma_reaction_score(engine)
    risk_score, risk_pos, risk_neg = _risk_score(series)

    base = (tech_score + ma_score) / 2
    # Risk skoru 0-100 arası; 50 üzeri "riskli" kabul edilip cezalandırılır.
    risk_penalty = max(0.0, risk_score - 50) * 0.3
    overall = max(0.0, min(100.0, base - risk_penalty))

    if overall >= 65:
        suggestion = "AL adayı (daha fazla doğrulama önerilir)"
    elif overall <= 35:
        suggestion = "SAT adayı / kaçın (daha fazla doğrulama önerilir)"
    else:
        suggestion = "BEKLE"

    return ScoreBreakdown(
        symbol=series.symbol,
        technical_score=tech_score,
        ma_reaction_score=ma_score,
        risk_score=risk_score,
        overall_score=overall,
        reasons_positive=tech_pos + ma_pos + risk_pos,
        reasons_negative=tech_neg + ma_neg + risk_neg,
        suggestion=suggestion,
    )
