import sys
import types

import pytest

from bist_ai_quant.data.live import (
    LicensedProviderSource,
    RateLimiter,
    _SimpleTTLCache,
    to_yahoo_symbol,
)


def test_to_yahoo_symbol_appends_suffix():
    assert to_yahoo_symbol("parsan") == "PARSAN.IS"


def test_to_yahoo_symbol_does_not_double_suffix():
    assert to_yahoo_symbol("PARSAN.IS") == "PARSAN.IS"


def test_rate_limiter_waits_minimum_interval(monkeypatch):
    calls = []
    fake_time = [0.0]

    def fake_monotonic():
        return fake_time[0]

    def fake_sleep(seconds):
        fake_time[0] += seconds
        calls.append(seconds)

    monkeypatch.setattr("bist_ai_quant.data.live.time.monotonic", fake_monotonic)
    monkeypatch.setattr("bist_ai_quant.data.live.time.sleep", fake_sleep)

    limiter = RateLimiter(min_interval_seconds=2.0)
    limiter.wait()  # ilk çağrı bekletmemeli
    fake_time[0] += 0.5
    limiter.wait()  # 1.5 sn daha beklemeli

    assert calls == [1.5]


def test_ttl_cache_expires(monkeypatch):
    fake_time = [0.0]
    monkeypatch.setattr("bist_ai_quant.data.live.time.monotonic", lambda: fake_time[0])

    cache = _SimpleTTLCache(ttl_seconds=10.0)
    cache.set("k", "v")
    assert cache.get("k") == "v"

    fake_time[0] += 11.0
    assert cache.get("k") is None


def test_licensed_provider_source_raises_not_implemented():
    source = LicensedProviderSource(api_key="dummy", base_url="https://example.com")
    with pytest.raises(NotImplementedError):
        source.fetch_history("PARSAN")
    with pytest.raises(NotImplementedError):
        source.fetch_latest_quote("PARSAN")


def _install_fake_yfinance(monkeypatch, rows):
    """yfinance modülünü sahte bir sürümle değiştirir; ağa çıkmaz."""
    import pandas as pd

    fake_module = types.ModuleType("yfinance")

    class FakeTicker:
        def __init__(self, symbol):
            self.symbol = symbol
            self.fast_info = {"lastPrice": rows[-1]["Close"]}

        def history(self, period="1y", interval="1d"):
            index = pd.to_datetime([r["date"] for r in rows])
            df = pd.DataFrame(
                {
                    "Open": [r["Open"] for r in rows],
                    "High": [r["High"] for r in rows],
                    "Low": [r["Low"] for r in rows],
                    "Close": [r["Close"] for r in rows],
                    "Volume": [r["Volume"] for r in rows],
                },
                index=index,
            )
            return df

    fake_module.Ticker = FakeTicker
    monkeypatch.setitem(sys.modules, "yfinance", fake_module)
    return fake_module


def test_yahoo_finance_source_fetch_history(monkeypatch):
    rows = [
        {"date": "2024-01-02", "Open": 10, "High": 11, "Low": 9, "Close": 10.5, "Volume": 1000},
        {"date": "2024-01-03", "Open": 10.5, "High": 11.5, "Low": 10, "Close": 11, "Volume": 1200},
    ]
    _install_fake_yfinance(monkeypatch, rows)

    from bist_ai_quant.data.live import YahooFinanceSource

    source = YahooFinanceSource(rate_limiter=RateLimiter(min_interval_seconds=0))
    series = source.fetch_history("PARSAN", lookback_days=30)

    assert len(series) == 2
    assert series.symbol == "PARSAN"
    assert series.bars[0].close == 10.5
    assert series.bars[1].close == 11.0


def test_yahoo_finance_source_uses_cache(monkeypatch):
    rows = [
        {"date": "2024-01-02", "Open": 10, "High": 11, "Low": 9, "Close": 10.5, "Volume": 1000},
    ]
    fake_module = _install_fake_yfinance(monkeypatch, rows)
    call_count = {"n": 0}
    original_ticker = fake_module.Ticker

    def counting_ticker(symbol):
        call_count["n"] += 1
        return original_ticker(symbol)

    fake_module.Ticker = counting_ticker

    from bist_ai_quant.data.live import YahooFinanceSource

    source = YahooFinanceSource(rate_limiter=RateLimiter(min_interval_seconds=0), cache_ttl_seconds=60)
    source.fetch_history("PARSAN", lookback_days=30)
    source.fetch_history("PARSAN", lookback_days=30)  # cache'ten gelmeli

    assert call_count["n"] == 1


def test_yahoo_finance_source_missing_yfinance_raises(monkeypatch):
    monkeypatch.setitem(sys.modules, "yfinance", None)
    monkeypatch.delitem(sys.modules, "yfinance", raising=False)

    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "yfinance":
            raise ImportError("no module named yfinance")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    from bist_ai_quant.data.live import YahooFinanceSource

    with pytest.raises(ImportError):
        YahooFinanceSource()
