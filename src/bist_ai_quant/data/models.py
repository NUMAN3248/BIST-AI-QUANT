"""OHLCV veri modeli ve temel doğrulama.

Bu modül, hangi kaynaktan geldiğine bakılmaksızın (CSV, API, lisanslı sağlayıcı)
fiyat verisini tek bir standart forma sokar ve bariz hataları (negatif fiyat,
ters yüksek/düşük, eksik bar vb.) yakalar.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


class DataValidationError(ValueError):
    """Veri doğrulama sırasında yakalanan hatalar için."""


@dataclass(frozen=True)
class Bar:
    """Tek bir günlük (veya herhangi bir zaman dilimli) mum."""

    symbol: str
    dt: date
    open: float
    high: float
    low: float
    close: float
    volume: float

    def validate(self) -> None:
        if self.high < self.low:
            raise DataValidationError(
                f"{self.symbol} {self.dt}: high ({self.high}) < low ({self.low})"
            )
        for name, value in (
            ("open", self.open),
            ("high", self.high),
            ("low", self.low),
            ("close", self.close),
        ):
            if value <= 0:
                raise DataValidationError(
                    f"{self.symbol} {self.dt}: {name} pozitif olmalı, geldi: {value}"
                )
            if not (self.low <= value <= self.high):
                raise DataValidationError(
                    f"{self.symbol} {self.dt}: {name}={value} [low={self.low}, "
                    f"high={self.high}] aralığının dışında"
                )
        if self.volume < 0:
            raise DataValidationError(
                f"{self.symbol} {self.dt}: hacim negatif olamaz ({self.volume})"
            )


@dataclass
class Series:
    """Tek bir sembol için, tarihe göre artan sıralı bar listesi."""

    symbol: str
    bars: list[Bar]

    def validate(self) -> None:
        if not self.bars:
            raise DataValidationError(f"{self.symbol}: boş seri")
        prev_dt = None
        for bar in self.bars:
            if bar.symbol != self.symbol:
                raise DataValidationError(
                    f"Seri sembolü {self.symbol} ama bar sembolü {bar.symbol}"
                )
            bar.validate()
            if prev_dt is not None and bar.dt <= prev_dt:
                raise DataValidationError(
                    f"{self.symbol}: tarihler artan sırada olmalı "
                    f"({prev_dt} -> {bar.dt})"
                )
            prev_dt = bar.dt

    @property
    def closes(self) -> list[float]:
        return [b.close for b in self.bars]

    @property
    def highs(self) -> list[float]:
        return [b.high for b in self.bars]

    @property
    def lows(self) -> list[float]:
        return [b.low for b in self.bars]

    @property
    def volumes(self) -> list[float]:
        return [b.volume for b in self.bars]

    @property
    def dates(self) -> list[date]:
        return [b.dt for b in self.bars]

    def __len__(self) -> int:
        return len(self.bars)
