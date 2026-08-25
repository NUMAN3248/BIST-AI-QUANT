"""MA Reaction Engine — 34/55/89/144/233/377 hareketli ortalama davranış analizi.

Bu modül, kullanıcı tarafından özellikle istenen bir gereksinimi karşılar:
klasik "fiyat MA'nın üstünde mi altında mı" sorusunun ötesine geçip, fiyatın bu
ortalamalara **geçmişte nasıl tepki verdiğini** istatistiksel olarak ölçmek.

Her periyot için takip edilen olaylar:
    - touch     : Günün yüksek/düşük aralığı MA'yı kapsıyor (fiyat MA'ya değdi)
    - cross_up  : Kapanış, bir önceki güne göre MA'nın altından üstüne geçti
    - cross_down: Kapanış, bir önceki güne göre MA'nın üstünden altına geçti
    - fakeout   : Bir kırılım, `fakeout_window` bar içinde geri alındıysa

Ve temastan/kırılımdan sonraki `reaction_window` bar içindeki fiyat hareketi
"pozitif" (yukarı) ya da "negatif" (aşağı) olarak etiketlenir.

Önemli: Bu istatistikler geçmiş veriye dayanan **tanımlayıcı** özetlerdir,
gelecekteki performansın garantisi değildir. `sample_size` küçükse
(örn. < 8-10 gözlem) yorum yaparken temkinli olunmalıdır.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..data.models import Series
from ..indicators.moving_averages import ema, slope_pct

DEFAULT_PERIODS = (34, 55, 89, 144, 233, 377)


@dataclass
class MAReactionSnapshot:
    """Belirli bir MA periyodunun, serinin SON gününe ait anlık durumu."""

    period: int
    value: float | None
    distance_pct: float | None   # kapanışın MA'ya yüzdesel uzaklığı (+ üstünde)
    slope_pct: float | None      # son 5 barlık eğim
    touch_today: bool
    cross_today: str | None      # "up" | "down" | None

    def role(self) -> str:
        """Basit, insan-okunur rol etiketi (destek / direnç / kritik)."""
        if self.distance_pct is None:
            return "veri yetersiz"
        if self.distance_pct > 1.5:
            return "destek"
        if self.distance_pct < -1.5:
            return "direnç"
        return "kritik"


@dataclass
class MAReactionSummary:
    """Bir MA periyodu için TÜM geçmiş üzerinden hesaplanan özet istatistikler."""

    period: int
    touches: int = 0
    positive_reactions: int = 0
    negative_reactions: int = 0
    breakouts_up: int = 0
    breakouts_down: int = 0
    fakeouts: int = 0

    @property
    def sample_size(self) -> int:
        return self.touches

    @property
    def positive_reaction_rate(self) -> float | None:
        if self.touches == 0:
            return None
        return self.positive_reactions / self.touches * 100.0

    def as_dict(self) -> dict[str, object]:
        return {
            "period": self.period,
            "touches": self.touches,
            "positive_reactions": self.positive_reactions,
            "negative_reactions": self.negative_reactions,
            "positive_reaction_rate_pct": self.positive_reaction_rate,
            "breakouts_up": self.breakouts_up,
            "breakouts_down": self.breakouts_down,
            "fakeouts": self.fakeouts,
            "sample_size": self.sample_size,
        }


@dataclass
class MAReactionEngine:
    series: Series
    periods: tuple = DEFAULT_PERIODS
    reaction_window: int = 5    # temastan sonra kaç bar bakılacak
    fakeout_window: int = 3     # kırılımın sahte sayılması için kaç bar içinde geri alınmalı
    touch_tolerance_pct: float = 0.3  # MA'ya bu yüzdeden yakınsa "değdi" say

    _ma_cache: dict[int, list[float | None]] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        closes = self.series.closes
        for p in self.periods:
            self._ma_cache[p] = ema(closes, p)

    # ------------------------------------------------------------------ #
    # Anlık (son gün) durum
    # ------------------------------------------------------------------ #
    def snapshot(self) -> dict[int, MAReactionSnapshot]:
        idx = len(self.series) - 1
        return {p: self._snapshot_at(p, idx) for p in self.periods}

    def _snapshot_at(self, period: int, idx: int) -> MAReactionSnapshot:
        ma_values = self._ma_cache[period]
        ma_val = ma_values[idx]
        bar = self.series.bars[idx]

        distance = None
        touch = False
        cross = None

        if ma_val is not None:
            distance = (bar.close - ma_val) / ma_val * 100.0
            touch = self._touches(idx, period)
            cross = self._cross_direction(idx, period)

        slope = slope_pct(ma_values, idx, lookback=5)

        return MAReactionSnapshot(
            period=period,
            value=ma_val,
            distance_pct=distance,
            slope_pct=slope,
            touch_today=touch,
            cross_today=cross,
        )

    # ------------------------------------------------------------------ #
    # Geçmiş özet istatistikleri
    # ------------------------------------------------------------------ #
    def summary(self) -> dict[int, MAReactionSummary]:
        return {p: self._summarize_period(p) for p in self.periods}

    def _summarize_period(self, period: int) -> MAReactionSummary:
        ma_values = self._ma_cache[period]
        n = len(self.series)
        result = MAReactionSummary(period=period)

        for idx in range(n):
            if ma_values[idx] is None:
                continue

            if self._touches(idx, period):
                result.touches += 1
                reaction = self._future_reaction(idx, period)
                if reaction is True:
                    result.positive_reactions += 1
                elif reaction is False:
                    result.negative_reactions += 1

            direction = self._cross_direction(idx, period)
            if direction == "up":
                result.breakouts_up += 1
                if self._is_fakeout(idx, period, "up"):
                    result.fakeouts += 1
            elif direction == "down":
                result.breakouts_down += 1
                if self._is_fakeout(idx, period, "down"):
                    result.fakeouts += 1

        return result

    # ------------------------------------------------------------------ #
    # Yardımcılar
    # ------------------------------------------------------------------ #
    def _touches(self, idx: int, period: int) -> bool:
        ma_val = self._ma_cache[period][idx]
        if ma_val is None:
            return False
        bar = self.series.bars[idx]
        if bar.low <= ma_val <= bar.high:
            return True
        # tolerans: MA barın dışında ama çok yakınsa da "temas" say
        nearest = bar.low if ma_val < bar.low else bar.high
        return abs(nearest - ma_val) / ma_val * 100.0 <= self.touch_tolerance_pct

    def _cross_direction(self, idx: int, period: int) -> str | None:
        if idx == 0:
            return None
        ma_values = self._ma_cache[period]
        ma_today, ma_yday = ma_values[idx], ma_values[idx - 1]
        if ma_today is None or ma_yday is None:
            return None
        close_today = self.series.bars[idx].close
        close_yday = self.series.bars[idx - 1].close
        was_below = close_yday < ma_yday
        is_above = close_today > ma_today
        if was_below and is_above:
            return "up"
        was_above = close_yday > ma_yday
        is_below = close_today < ma_today
        if was_above and is_below:
            return "down"
        return None

    def _future_reaction(self, idx: int, period: int) -> bool | None:
        """Temastan sonraki `reaction_window` bar içinde fiyat MA'dan yukarı mı
        (True), aşağı mı (False) uzaklaştı? Yeterli veri yoksa None."""
        n = len(self.series)
        end = idx + self.reaction_window
        if end >= n:
            return None
        ma_val = self._ma_cache[period][idx]
        if ma_val is None:
            return None
        future_close = self.series.bars[end].close
        return future_close > ma_val

    def _is_fakeout(self, idx: int, period: int, direction: str) -> bool:
        n = len(self.series)
        ma_values = self._ma_cache[period]
        for offset in range(1, self.fakeout_window + 1):
            j = idx + offset
            if j >= n:
                return False
            ma_j = ma_values[j]
            if ma_j is None:
                continue
            close_j = self.series.bars[j].close
            if direction == "up" and close_j < ma_j:
                return True
            if direction == "down" and close_j > ma_j:
                return True
        return False

    # ------------------------------------------------------------------ #
    # Sıralama / kümelenme
    # ------------------------------------------------------------------ #
    def ma_alignment(self) -> list[int]:
        """MA'ları son gündeki değerlerine göre büyükten küçüğe sıralar.
        Örn. [377, 233, 144, 89, 55, 34] -> güçlü düşüş dizilimi
             [34, 55, 89, 144, 233, 377] -> güçlü yükseliş dizilimi (ribbon)."""
        idx = len(self.series) - 1
        vals = [(p, self._ma_cache[p][idx]) for p in self.periods]
        vals = [(p, v) for p, v in vals if v is not None]
        vals.sort(key=lambda pv: pv[1], reverse=True)
        return [p for p, _ in vals]
