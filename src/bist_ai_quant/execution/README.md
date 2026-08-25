# execution/ (placeholder)

Bu klasör bilinçli olarak boş bırakıldı.

Broker/emir gönderme entegrasyonu (`BrokerAdapter` soyut arayüzü, MatriksIQ
veya başka bir sağlayıcı implementasyonu), ancak:

1. Backtest + walk-forward + Monte Carlo + paper trading fazları tamamlanana,
2. Kullanılacak broker'ın API/lisans/sözleşme şartları netleşene,

kadar buraya eklenmeyecek. Detaylar için `docs/roadmap.md`.

`LIVE_TRADING` bayrağı, bu klasör dolduktan sonra bile varsayılan olarak
`False` kalmalıdır.
