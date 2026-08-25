# Roadmap

Bu proje aşamalı olarak büyütülmek üzere tasarlandı. Her faz, önceki fazın
testleri geçmeden bir sonrakine geçmemeyi hedefler.

- [x] **V0.1 — Quant çekirdeği**: veri modeli, doğrulama, temel indikatörler
      (SMA/EMA/RSI/MACD/ATR/Bollinger), unit testler.
- [x] **V0.2 — MA Reaction Engine**: 34/55/89/144/233/377 için temas / tepki /
      kırılım / sahte kırılım / geçmiş başarı istatistikleri.
- [x] **V0.3 — Decision Engine (v1)**: açıklanabilir, ağırlıklı skor birleştirme.
- [x] **V0.4 — Backtest motoru (v1)**: komisyon + slippage, temel metrikler.
- [x] **V0.5 — Canlı/gecikmeli veri katmanı**: `YahooFinanceSource` (araştırma
      amaçlı, gecikmeli) + `LicensedProviderSource` şablonu (lisanslı,
      gerçek-zamanlı sağlayıcılar için) + CLI `--live`/`fetch` desteği.
- [ ] **V0.6 — Walk-forward + Monte Carlo**: eğitim/test/out-of-sample ayrımı,
      işlem sırası rastgeleleştirme ile sağlamlık testi.
- [ ] **V0.7 — Fundamental modül**: bilanço/gelir tablosu oranları
      (F/K, PD/DD, FD/FAVÖK, net borç/FAVÖK) + sektör karşılaştırması.
- [ ] **V0.8 — KAP/Haber modülü**: KAP açıklamalarının yapılandırılmış
      (etki skoru, süre, belirsizlik) şekilde işlenmesi.
- [ ] **V0.9 — Multi-agent katman**: Technical/Bull/Bear/Risk ajanlarının
      birbirine karşı çalıştığı, model-agnostic bir orkestrasyon katmanı.
- [ ] **V1.0 — Paper trading**: gerçek zamanlı (lisanslı) veri + sanal portföy,
      gerçek emir göndermeden performans takibi.
- [ ] **V1.1 — Broker-agnostic execution katmanı**: `execution/` klasörü
      altında soyut bir `BrokerAdapter` arayüzü; gerçek broker entegrasyonu
      ancak lisans/sözleşme/API şartları netleştikten sonra eklenir ve
      varsayılan olarak `LIVE_TRADING=False` kalır.

## Bilinçli olarak ertelenen kararlar

- **Hangi broker/API?** MatriksIQ gibi seçenekler değerlendirilebilir, ancak
  gerçek emir öncesi güncel lisans/yetki/sözleşme şartları doğrulanmadan
  hiçbir entegrasyon `main` dalına eklenmeyecek.
- **Hangi veri sağlayıcı?** `data/loader.py` bilinçli olarak provider-agnostic
  bırakıldı; gerçek zamanlı/algoritmik kullanım için Borsa İstanbul'un
  lisanslı veri dağıtım şartlarına uygun bir kaynak seçilmesi kullanıcının
  sorumluluğundadır.
