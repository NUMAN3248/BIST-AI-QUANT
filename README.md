# BIST-AI-QUANT

Borsa İstanbul (BIST) hisseleri için **araştırma + backtest** amaçlı, açık kaynaklı,
broker'dan bağımsız bir kantitatif analiz çatısı (framework).

> ⚠️ **Önemli:** Bu proje şu an **araştırma / backtest** aşamasındadır.
> Canlı emir gönderen bir modül **içermez** ve `LIVE_TRADING` her zaman kapalıdır.
> Hiçbir çıktısı yatırım tavsiyesi değildir. Gerçek para ile işlem yapmadan önce
> kendi sorumluluğunuzda, lisanslı bir veri sağlayıcısı ve aracı kurum API'si
> ile kapsamlı testler yapmanız gerekir.

## Bu sürümde neler var (V0.1 + V0.2 + V0.3)

- **Veri modeli & doğrulama** (`data/`): OHLCV verisini standart bir formata sokar,
  eksik/bozuk mum, negatif fiyat, ters yüksek/düşük gibi hataları yakalar.
- **Canlı/gecikmeli veri katmanı** (`data/live.py`): `YahooFinanceSource` ile
  BIST hisseleri için gecikmeli (araştırma amaçlı) geçmiş veri ve anlık fiyat
  çekilebilir. Lisanslı, gerçek-zamanlı sağlayıcılar için doldurulmaya hazır
  bir `LicensedProviderSource` şablonu da dahildir. Detaylar:
  [`docs/data-providers.md`](docs/data-providers.md).
- **Teknik indikatör motoru** (`indicators/`): SMA, EMA, RSI, MACD, ATR, Bollinger,
  hacim ortalaması.
- **MA Reaction Engine** (`ma_engine/`): Senin istediğin
  **34 / 55 / 89 / 144 / 233 / 377** hareketli ortalama grubunu, sadece "üstünde mi
  altında mı" değil; **temas, tepki, kırılım, sahte kırılım, retest, eğim ve
  geçmiş başarı oranı** olarak analiz eder.
- **Backtest motoru** (`backtest/`): Komisyon + slippage dahil basit ama gerçekçi
  bir backtest çekirdeği, temel performans metrikleri (CAGR, Sharpe, max drawdown,
  win rate, profit factor).
- **Karar/skor motoru** (`decision/`): Modülleri tek bir açıklanabilir skora
  birleştirir (kara kutu değil — her alt skor görülebilir).
- **CLI** (`cli.py`): `analyze`, `backtest` ve `fetch` komutları; `--live`
  bayrağıyla doğrudan Yahoo Finance'ten veri çekilebilir.
- **Testler** ve **GitHub Actions CI** (lint + pytest her push'ta otomatik çalışır,
  canlı veri testleri gerçek ağ çağrısı yapmadan mock ile çalışır).

## Bu sürümde OLMAYANLAR (bilinçli olarak)

- Canlı BIST verisi bağlantısı (Borsa İstanbul, gerçek zamanlı veri dağıtımını
  lisanslı veri sağlayıcıları üzerinden yapıyor; bu yüzden veri katmanı
  **provider-agnostic** tasarlandı — kendi lisanslı kaynağınızı `data/loader.py`
  içindeki arayüze göre bağlayabilirsiniz).
- Broker/emir gönderme entegrasyonu (`execution/` klasörü placeholder olarak
  eklendi, bilinçli olarak boş bırakıldı).
- KAP/haber AI ajanı, çoklu-model (multi-agent) orkestrasyon, fundamental analiz.
  Bunlar `docs/roadmap.md` içinde sıradaki fazlar olarak tanımlı.

## Kurulum

```bash
git clone <bu-repo>
cd BIST-AI-QUANT
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Canlı/gecikmeli veri (Yahoo Finance) desteği için ayrıca:
pip install -e ".[live]"
```

## Hızlı kullanım

```bash
# Örnek (sentetik) veriyle bir hisseyi analiz et
python -m bist_ai_quant.cli analyze --file examples/sample_parsan.csv --symbol PARSAN

# Basit backtest çalıştır
python -m bist_ai_quant.cli backtest --file examples/sample_parsan.csv --symbol PARSAN

# --- Canlı/gecikmeli veri (Yahoo Finance, araştırma amaçlı) ---
# Önce: pip install -e ".[live]"

# Doğrudan gecikmeli veriyle analiz et (BIST .IS uzantısı otomatik eklenir)
python -m bist_ai_quant.cli analyze --symbol THYAO --live

# Gecikmeli veriyi çekip kendi CSV'nize kaydedin (sonra offline kullanın)
python -m bist_ai_quant.cli fetch --symbol GARAN --out garan.csv --lookback-days 500
python -m bist_ai_quant.cli backtest --file garan.csv --symbol GARAN
```

> `--live` bayrağı **gecikmeli** (genelde 15-20 dk) veri kullanır ve yalnızca
> araştırma/geliştirme amaçlıdır — gerçek zamanlı algoritmik işlem için uygun
> değildir. Detaylar ve lisanslı sağlayıcı seçenekleri için bkz.
> [`docs/data-providers.md`](docs/data-providers.md).

Kendi verinizle kullanmak için CSV'nin şu kolonlara sahip olması yeterli:
`date, open, high, low, close, volume` (tarih artan sırada, günlük bar).

## Mimari

Detaylar için bkz. [`docs/architecture.md`](docs/architecture.md) ve
[`docs/roadmap.md`](docs/roadmap.md).

```
Veri (CSV / provider adapter)
   → Doğrulama
   → İndikatör Motoru (RSI, MACD, ATR, Bollinger...)
   → MA Reaction Engine (34/55/89/144/233/377)
   → Decision Engine (açıklanabilir skor)
   → Backtest Motoru (komisyon + slippage + walk-forward'a hazır)
```

## Lisans

MIT — bkz. [`LICENSE`](LICENSE). Kullandığınız harici veri/broker API'lerinin
kendi lisans ve kullanım şartlarına uymak sizin sorumluluğunuzdadır.

## Yasal uyarı

Bu proje bir **eğitim / araştırma aracıdır**, finansal tavsiye değildir.
Geçmiş performans gelecekteki sonuçların garantisi değildir. BIST'te işlem
yapmak sermaye kaybı riski taşır.
