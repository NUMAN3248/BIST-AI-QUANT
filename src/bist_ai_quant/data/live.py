"""Canlı / gecikmeli veri katmanı.

Bu modül iki farklı sınıf bilinçli olarak ayrılmıştır:

1. ``YahooFinanceSource``
   Halka açık, GECİKMELİ (genelde 15-20 dk) veri sunan, kişisel/araştırma
   amaçlı yaygın kullanılan bir kaynak. BIST hisseleri Yahoo Finance'te
   ``.IS`` uzantısıyla bulunur (ör. ``THYAO.IS``, ``GARAN.IS``). Bu adaptör
   GERÇEK ZAMANLI ALGORİTMİK İŞLEM için uygun DEĞİLDİR; yalnızca araştırma,
   backtest'e veri hazırlama ve geliştirme/test amaçlıdır. Yahoo Finance'in
   kendi kullanım şartlarına (ticari olmayan, makul istek sıklığı vb.) uymak
   kullanıcının sorumluluğundadır.

2. ``LicensedProviderSource``
   Gerçek zamanlı / algoritmik kullanım için Borsa İstanbul'un lisanslı veri
   dağıtım şartlarına uygun bir sağlayıcıya (Matriks, Finnet, Forinvest,
   Fintables vb.) bağlanmak üzere hazırlanmış bir ŞABLONdur. Uç noktaları,
   kimlik doğrulamasını ve alan eşlemesini KENDİ sözleşmeniz/API
   dokümantasyonunuza göre doldurmanız gerekir — bu proje hiçbir sağlayıcıya
   önceden bağlı değildir ve olmamalıdır.

Her iki sınıf da aynı ``LiveDataSource`` arayüzünü uygular, böylece çekirdek
kod (indikatörler, MA Reaction Engine, backtest) hangi kaynaktan geldiğini
bilmeden çalışmaya devam eder.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone

from .models import Bar, DataValidationError, Series

# BIST hisseleri için yaygın kullanılan halka açık kaynaklardaki sembol soneki.
YAHOO_BIST_SUFFIX = ".IS"


class LiveDataSource(ABC):
    """Canlı/gecikmeli veri kaynaklarının uygulaması gereken arayüz."""

    @abstractmethod
    def fetch_history(self, symbol: str, lookback_days: int = 500) -> Series:
        """Son `lookback_days` günlük OHLCV geçmişini döndürür."""
        raise NotImplementedError

    @abstractmethod
    def fetch_latest_quote(self, symbol: str) -> Quote:
        """Sembolün en güncel (gecikmeli olabilir) fiyat bilgisini döndürür."""
        raise NotImplementedError


@dataclass(frozen=True)
class Quote:
    symbol: str
    price: float
    as_of: datetime
    is_delayed: bool
    source_name: str


class RateLimiter:
    """Çok basit, istek-başına bekleme uygulayan hız sınırlayıcı.

    Halka açık ücretsiz kaynaklara nazik davranmak (ve engellenmemek) için
    kullanılır. Lisanslı bir sağlayıcıya geçildiğinde, sağlayıcının kendi
    rate-limit kurallarına göre ayarlanmalıdır.
    """

    def __init__(self, min_interval_seconds: float = 1.0):
        self.min_interval_seconds = min_interval_seconds
        self._last_call: float | None = None

    def wait(self) -> None:
        if self._last_call is not None:
            elapsed = time.monotonic() - self._last_call
            remaining = self.min_interval_seconds - elapsed
            if remaining > 0:
                time.sleep(remaining)
        self._last_call = time.monotonic()


class _SimpleTTLCache:
    """Bellek-içi, süreli (TTL) basit önbellek. Aynı sembolü kısa sürede
    tekrar tekrar çekmemek için kullanılır."""

    def __init__(self, ttl_seconds: float = 60.0):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple] = {}

    def get(self, key: str):
        entry = self._store.get(key)
        if entry is None:
            return None
        value, ts = entry
        if time.monotonic() - ts > self.ttl_seconds:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value) -> None:
        self._store[key] = (value, time.monotonic())


def to_yahoo_symbol(bist_symbol: str) -> str:
    """'PARSAN' -> 'PARSAN.IS'. Zaten sonek varsa dokunmaz."""
    symbol = bist_symbol.strip().upper()
    if symbol.endswith(YAHOO_BIST_SUFFIX):
        return symbol
    return f"{symbol}{YAHOO_BIST_SUFFIX}"


class YahooFinanceSource(LiveDataSource):
    """Yahoo Finance üzerinden GECİKMELİ BIST verisi çeker.

    Gerektirir: ``pip install "bist-ai-quant[live]"`` (yfinance + requests).

    Kullanım şartları: Bu, ticari/gerçek-zamanlı algoritmik işlem için değil,
    araştırma ve geliştirme amaçlıdır. Yahoo'nun kendi kullanım şartlarına
    uyulmalıdır; istekleri makul sıklıkta yapmak için `RateLimiter` kullanılır.
    """

    def __init__(
        self,
        rate_limiter: RateLimiter | None = None,
        cache_ttl_seconds: float = 60.0,
    ):
        try:
            import yfinance  # noqa: F401
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "YahooFinanceSource için 'yfinance' gerekli. "
                "Kurulum: pip install \"bist-ai-quant[live]\""
            ) from exc

        self._rate_limiter = rate_limiter or RateLimiter(min_interval_seconds=1.0)
        self._cache = _SimpleTTLCache(ttl_seconds=cache_ttl_seconds)

    def fetch_history(self, symbol: str, lookback_days: int = 500) -> Series:
        import yfinance as yf

        yahoo_symbol = to_yahoo_symbol(symbol)
        cache_key = f"history:{yahoo_symbol}:{lookback_days}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        self._rate_limiter.wait()
        ticker = yf.Ticker(yahoo_symbol)
        period = self._lookback_to_period(lookback_days)
        df = ticker.history(period=period, interval="1d")

        if df is None or df.empty:
            raise DataValidationError(
                f"Yahoo Finance '{yahoo_symbol}' için veri döndürmedi. "
                "Sembol adını ve BIST .IS uzantısını kontrol edin."
            )

        bars = []
        for idx, row in df.iterrows():
            dt = idx.date() if hasattr(idx, "date") else idx
            bars.append(
                Bar(
                    symbol=symbol.upper(),
                    dt=dt,
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row["Volume"]),
                )
            )

        bars.sort(key=lambda b: b.dt)
        series = Series(symbol=symbol.upper(), bars=bars)
        series.validate()

        self._cache.set(cache_key, series)
        return series

    def fetch_latest_quote(self, symbol: str) -> Quote:
        import yfinance as yf

        yahoo_symbol = to_yahoo_symbol(symbol)
        self._rate_limiter.wait()
        ticker = yf.Ticker(yahoo_symbol)
        fast_info = getattr(ticker, "fast_info", None)

        price = None
        if fast_info is not None:
            price = fast_info.get("lastPrice") or fast_info.get("last_price")

        if price is None:
            hist = ticker.history(period="1d", interval="1m")
            if hist is None or hist.empty:
                raise DataValidationError(f"'{yahoo_symbol}' için anlık fiyat alınamadı.")
            price = float(hist["Close"].iloc[-1])

        return Quote(
            symbol=symbol.upper(),
            price=float(price),
            as_of=datetime.now(timezone.utc),
            is_delayed=True,
            source_name="Yahoo Finance (gecikmeli)",
        )

    @staticmethod
    def _lookback_to_period(lookback_days: int) -> str:
        if lookback_days <= 30:
            return "1mo"
        if lookback_days <= 90:
            return "3mo"
        if lookback_days <= 180:
            return "6mo"
        if lookback_days <= 365:
            return "1y"
        if lookback_days <= 365 * 2:
            return "2y"
        if lookback_days <= 365 * 5:
            return "5y"
        return "max"


class LicensedProviderSource(LiveDataSource):
    """Lisanslı, gerçek-zamanlı bir BIST veri sağlayıcısı için ŞABLON.

    Bu sınıf KASITLI OLARAK çalışmaz (`NotImplementedError` fırlatır).
    Kendi lisanslı sağlayıcınızın (Matriks, Finnet, Forinvest, Fintables vb.)
    API dokümantasyonuna göre `fetch_history` ve `fetch_latest_quote`
    metodlarını doldurup projeye eklemeniz gerekir.

    Örnek iskelet:

        class MatriksSource(LicensedProviderSource):
            def __init__(self, api_key: str, base_url: str):
                self.api_key = api_key
                self.base_url = base_url

            def fetch_history(self, symbol, lookback_days=500):
                # requests.get(f"{self.base_url}/history", params=..., headers=...)
                # yanıtı Bar/Series'e dönüştür, Series.validate() çağır
                ...

            def fetch_latest_quote(self, symbol):
                ...

    ÖNEMLİ: Gerçek zamanlı/algoritmik kullanım için Borsa İstanbul ile veri
    dağıtım sözleşmesi ve/veya sağlayıcı lisansı gerekebilir. Bu projeyi
    canlı emirle birleştirmeden önce kendi hukuki/ticari yükümlülüklerinizi
    doğrulayın (bkz. `docs/data-providers.md`).
    """

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key
        self.base_url = base_url

    def fetch_history(self, symbol: str, lookback_days: int = 500) -> Series:
        raise NotImplementedError(
            "LicensedProviderSource bir şablondur. Kendi lisanslı sağlayıcınıza "
            "göre bu sınıfı kalıtarak fetch_history/fetch_latest_quote'u doldurun. "
            "Bkz. docs/data-providers.md"
        )

    def fetch_latest_quote(self, symbol: str) -> Quote:
        raise NotImplementedError(
            "LicensedProviderSource bir şablondur. Bkz. docs/data-providers.md"
        )
