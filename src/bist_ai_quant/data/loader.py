"""Veri yükleme katmanı — provider-agnostic.

Bu modül bilinçli olarak "hangi veri kaynağı" sorusuna bağlanmaz. `OHLCVSource`
soyut arayüzünü uygulayan herhangi bir sınıf (CSV, REST API, lisanslı bir
sağlayıcının SDK'sı) çekirdek kodla sorunsuz çalışır.

Gerçek zamanlı / algoritmik kullanım için, kullandığınız veri kaynağının
Borsa İstanbul'un veri dağıtım şartlarına uygun, lisanslı bir kaynak olması
sizin sorumluluğunuzdadır.
"""

from __future__ import annotations

import csv
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path

from .models import Bar, Series


class OHLCVSource(ABC):
    """Herhangi bir veri kaynağının uygulaması gereken minimal arayüz."""

    @abstractmethod
    def load(self, symbol: str) -> Series:
        """Verilen sembol için tarihe göre artan sıralı bir Series döndürür."""
        raise NotImplementedError


class CSVSource(OHLCVSource):
    """Yerel CSV dosyasından OHLCV verisi okur.

    Beklenen kolonlar: date, open, high, low, close, volume
    (tarih formatı: YYYY-MM-DD, artan sırada değilse otomatik sıralanır)
    """

    def __init__(self, path: str | Path, date_format: str = "%Y-%m-%d"):
        self.path = Path(path)
        self.date_format = date_format

    def load(self, symbol: str) -> Series:
        if not self.path.exists():
            raise FileNotFoundError(f"CSV bulunamadı: {self.path}")

        bars = []
        with self.path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            required = {"date", "open", "high", "low", "close", "volume"}
            missing = required - {h.strip().lower() for h in (reader.fieldnames or [])}
            if missing:
                raise ValueError(f"CSV'de eksik kolon(lar): {sorted(missing)}")

            for row in reader:
                row = {k.strip().lower(): v for k, v in row.items()}
                dt = datetime.strptime(row["date"].strip(), self.date_format).date()
                bars.append(
                    Bar(
                        symbol=symbol,
                        dt=dt,
                        open=float(row["open"]),
                        high=float(row["high"]),
                        low=float(row["low"]),
                        close=float(row["close"]),
                        volume=float(row["volume"]),
                    )
                )

        bars.sort(key=lambda b: b.dt)
        series = Series(symbol=symbol, bars=bars)
        series.validate()
        return series
