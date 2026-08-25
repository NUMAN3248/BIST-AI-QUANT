# Veri Sağlayıcıları

Bu proje, veri katmanını bilinçli olarak **provider-agnostic** (sağlayıcıdan
bağımsız) tasarlar: çekirdek kod (`indicators/`, `ma_engine/`, `backtest/`,
`decision/`) verinin nereden geldiğini bilmez, yalnızca `Series` nesnesini
görür. Bu sayede farklı veri kaynakları arasında geçiş yalnızca `data/`
katmanında bir adaptör değişikliği gerektirir.

## 1. Geçmiş/statik veri: CSV (`CSVSource`)

Backtest ve araştırma için en basit yol. Kendi lisanslı kaynağınızdan
indirdiğiniz veriyi `date,open,high,low,close,volume` formatında bir CSV'ye
koyup doğrudan kullanabilirsiniz. Bkz. `data/loader.py`.

## 2. Gecikmeli/halka açık veri: `YahooFinanceSource`

```bash
pip install "bist-ai-quant[live]"
```

```python
from bist_ai_quant.data.live import YahooFinanceSource

source = YahooFinanceSource()
series = source.fetch_history("PARSAN", lookback_days=500)
quote = source.fetch_latest_quote("PARSAN")
```

**Ne için uygun:** Araştırma, geliştirme, backtest'e hızlı veri hazırlama,
kişisel/eğitim amaçlı analiz.

**Ne için uygun DEĞİL:** Gerçek zamanlı algoritmik/otomatik alım-satım.
Yahoo Finance verisi genelde **15-20 dakika gecikmelidir** ve kullanım
şartları ticari/yüksek-frekanslı otomasyon için tasarlanmamıştır.

BIST hisseleri Yahoo Finance'te `.IS` uzantısıyla bulunur
(`PARSAN` → `PARSAN.IS`); `to_yahoo_symbol()` bunu otomatik yapar.

## 3. Gerçek zamanlı / algoritmik kullanım: `LicensedProviderSource` (şablon)

Borsa İstanbul, gerçek zamanlı verinin **lisanslı veri dağıtıcıları**
üzerinden dağıtıldığını ve otomatik/algoritmik alım-satım sistemlerinde
**gösterimsiz veri kullanımı için Borsa İstanbul ile veri dağıtım sözleşmesi**
gerektiğini belirtir.

Bu nedenle proje, herhangi bir lisanslı sağlayıcıya (Matriks, Finnet,
Forinvest, Fintables vb.) **önceden bağlı gelmez**. `data/live.py` içindeki
`LicensedProviderSource` sınıfı bilinçli olarak `NotImplementedError`
fırlatır — kendi sözleşmeniz/API anahtarınız/dokümantasyonunuza göre
kalıtıp doldurmanız gerekir.

### Kendi adaptörünüzü eklemek için

1. `LicensedProviderSource`'u kalıtan yeni bir sınıf yazın
   (ör. `data/providers/matriks.py`).
2. `fetch_history` ve `fetch_latest_quote` metodlarını, sağlayıcınızın API
   dokümantasyonuna göre doldurun; dönen veriyi mutlaka `Bar`/`Series`'e
   dönüştürüp `series.validate()` çağırın.
3. API anahtarınızı **asla** koda yazmayın — ortam değişkeni kullanın
   (`os.environ["MATRIKS_API_KEY"]`) ve `.env` dosyanızı `.gitignore`'a
   ekleyin (zaten ekli).
4. Testlerinizi gerçek API'yi çağırmadan, mock/fake response'larla yazın.

## Genel uyarı

Hangi kaynağı kullanırsanız kullanın, o kaynağın kendi kullanım
şartlarına/lisansına uymak ve (gerçek zamanlı/algoritmik kullanım söz
konusuysa) Borsa İstanbul'un ilgili şartlarını sağlamak **kullanıcının
sorumluluğundadır**. Bu proje hiçbir veri kaynağının lisans uygunluğunu
garanti etmez.
