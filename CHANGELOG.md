# Changelog

Bu proje [Semantic Versioning](https://semver.org/lang/tr/)'ı takip eder.

## [0.3.0] — Canlı veri katmanı

### Eklenenler
- `data/live.py`: `LiveDataSource` soyut arayüzü
- `YahooFinanceSource`: BIST hisseleri (`.IS` uzantısı) için gecikmeli
  (araştırma amaçlı) geçmiş veri ve anlık fiyat çekimi; TTL cache + rate
  limiter dahil
- `LicensedProviderSource`: lisanslı, gerçek-zamanlı sağlayıcılar için
  doldurulmaya hazır şablon sınıf (bilinçli olarak `NotImplementedError`)
- CLI: `fetch` komutu (canlı veriyi CSV'ye kaydeder), `analyze`/`backtest`
  komutlarına `--live` ve `--lookback-days` bayrakları
- `docs/data-providers.md`: hangi veri kaynağının ne için uygun olduğu,
  lisans/kullanım şartları, kendi adaptörünüzü ekleme rehberi
- 8 yeni test (`test_live_data.py`) — gerçek ağ çağrısı yapmadan, mock
  `yfinance` yanıtlarıyla
- Yeni opsiyonel bağımlılık grubu: `pip install -e ".[live]"`

## [0.2.0] — İlk açık kaynak sürüm

### Eklenenler
- Veri modeli ve doğrulama (`data/models.py`, `data/loader.py`)
- Temel teknik indikatörler: SMA, EMA, RSI, MACD, ATR, Bollinger Bantları
- **MA Reaction Engine**: 34/55/89/144/233/377 için temas, tepki, kırılım,
  sahte kırılım ve geçmiş başarı istatistikleri
- Açıklanabilir skor/karar motoru (`decision/scoring.py`)
- Komisyon + slippage dahil basit backtest motoru ve performans metrikleri
- CLI (`analyze`, `backtest` komutları)
- Unit testler ve GitHub Actions CI (lint + pytest, 3 Python sürümü)
- Sentetik örnek veri (`examples/sample_parsan.csv`)

### Bilinçli olarak eklenmeyenler
- Canlı BIST veri bağlantısı, broker/execution entegrasyonu
- KAP/haber analizi, fundamental modül, multi-agent AI katmanı
- Walk-forward / Monte Carlo doğrulama

(Bkz. `docs/roadmap.md` — sıradaki fazlar.)
