# Mimari

## Katmanlar

```
BIST-AI-QUANT
│
├── data/           OHLCV veri modeli + doğrulama + provider-agnostic loader
├── indicators/      Klasik teknik indikatörler (SMA, EMA, RSI, MACD, ATR, BB)
├── ma_engine/        34/55/89/144/233/377 MA Reaction Engine (proje çekirdeği)
├── decision/          Açıklanabilir skor / karar motoru
├── backtest/           Komisyon+slippage'li backtest, performans metrikleri
└── cli.py                Komut satırı arayüzü
```

## Neden bu sıralama?

Sistemin AI/multi-agent katmanına geçmeden önce **doğru ölçen bir quant
çekirdeği**ne sahip olması gerekiyor. Yanlış hesaplanan bir RSI ya da yanlış
kırılım tespiti üzerine kurulan bir AI katmanı, sadece "daha karmaşık ama
daha güvenilir olmayan" bir sistem üretir. Bu yüzden V0.1/V0.2 sadece
şunları doğru yapmaya odaklanıyor:

1. Veri gerçekten doğru mu? (`data/validation.py`)
2. İndikatörler gerçekten doğru hesaplanıyor mu? (`tests/test_indicators.py`)
3. MA Reaction Engine geçmişte gerçekten olan şeyi mi ölçüyor, yoksa
   varsayım mı yapıyor? (`tests/test_ma_engine.py`)
4. Backtest, gerçekçi maliyetleri (komisyon + slippage) hesaba katıyor mu?

## MA Reaction Engine — detay

Her MA periyodu (34, 55, 89, 144, 233, 377) için, her gün:

| Alan | Açıklama |
|---|---|
| `value` | O günkü MA değeri |
| `distance_pct` | Kapanışın MA'ya yüzdesel uzaklığı (+ üstünde, − altında) |
| `slope_pct` | MA'nın son N barlık eğimi |
| `touch` | Fiyat o gün MA'ya değdi mi (yüksek/düşük aralığı MA'yı kapsıyor mu) |
| `reaction` | Temastan sonraki N barda fiyat MA'dan uzaklaştı mı, hangi yönde |
| `cross` | O gün MA yukarı/aşağı kırıldı mı |
| `fakeout` | Kırılım M bar içinde geri alındı mı (sahte kırılım) |

Motor ayrıca her MA için **geçmiş temas sayısı**, **pozitif tepki oranı** ve
**kırılım sonrası ortalama getiri** gibi özet istatistikleri hesaplar
(`MAReactionEngine.summary()`), böylece "bu hissede 144 günlük ortalama
gerçekten anlamlı bir seviye mi?" sorusuna geçmiş veriye dayanan bir
cevap üretilebilir.

Bu istatistikler **kesinlik iddiası değildir** — geçmişte gözlenen davranışın
özetidir ve örneklem küçükse (ör. 5 temas) güvenilirliği düşüktür. Bu yüzden
`summary()` çıktısına her zaman `sample_size` dahil edilir.

## Veri katmanı: üç seviye

Proje veriyi üç ayrı seviyede ele alır, hepsi aynı `Series` modeline çıkar:

1. **`CSVSource`** — statik/geçmiş veri, backtest için en güvenilir yol.
2. **`YahooFinanceSource`** (`data/live.py`) — halka açık, **gecikmeli**
   (~15-20 dk) veri. Araştırma ve `analyze --live` / `fetch` komutları için
   kullanılır; gerçek zamanlı işlem için **uygun değildir**.
3. **`LicensedProviderSource`** (`data/live.py`) — lisanslı, gerçek-zamanlı
   sağlayıcılar (Matriks, Finnet vb.) için doldurulmaya hazır bir şablon.
   Bilinçli olarak `NotImplementedError` fırlatır; gerçek bağlantı, kullanıcının
   kendi sözleşmesine göre eklenmelidir. Bkz.
   [`docs/data-providers.md`](data-providers.md).

Üçü de aynı `LiveDataSource` / veri modeline uyduğu için, çekirdek kod
(`indicators`, `ma_engine`, `backtest`, `decision`) hangi kaynağın kullanıldığını
bilmeden çalışır — yalnızca `Series` nesnesi görür.

## Veri sağlayıcı bağımsızlığı

Borsa İstanbul, gerçek zamanlı/gösterimsiz veri kullanımı için lisanslı veri
dağıtım sözleşmesi gerektirdiğini belirtiyor. Bu yüzden `data/loader.py`
içinde tek bir soyut arayüz (`OHLCVSource`) var; CSV, bir REST API'si veya
lisanslı bir sağlayıcının SDK'sı bu arayüzü uygulayarak eklenebilir. Çekirdek
kod hangi kaynaktan geldiğini bilmez.

## Karar motoru neden "kara kutu" değil

`decision/scoring.py` içindeki `score_symbol()` fonksiyonu tek bir sayı
döndürmez; her alt bileşenin (teknik, MA reaction, risk) skorunu ve kısa
gerekçesini de döndürür. Amaç, ileride bir AI/LLM katmanı eklendiğinde bile
"neden bu skor?" sorusuna her zaman yapısal veriyle cevap verilebilmesi.

## Sıradaki fazlar

Bkz. [`roadmap.md`](roadmap.md).
