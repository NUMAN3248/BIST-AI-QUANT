# Katkı Rehberi

1. Bir issue açarak neyi/neden değiştirmek istediğinizi kısaca anlatın.
2. `pip install -e ".[dev]"` ile geliştirme ortamını kurun.
3. Değişikliğinizi yapmadan önce ilgili modülün testlerine bakın; yeni
   davranış ekliyorsanız önce testi yazmanız (TDD) önerilir.
4. `pytest` ve `ruff check src tests` yerel olarak geçmeden PR açmayın.
5. `LIVE_TRADING` / canlı emir ile ilgili hiçbir kod, ilgili roadmap fazı
   (bkz. `docs/roadmap.md`) tamamlanmadan ve açıkça tartışılmadan `main`'e
   eklenmemelidir.
6. Finansal/istatistiksel iddialar (ör. "%X başarı oranı") içeren her
   değişiklik, hangi veri/örneklem üzerinden hesaplandığını açıkça
   belirtmelidir.

## Kod stili

- Python 3.10+, tip ipuçları (type hints) kullanın.
- Harici bağımlılık eklemeden önce gerçekten gerekli mi diye düşünün;
  çekirdek paket bilinçli olarak saf Python'dur.
- `ruff` lint kurallarına uyun (`pyproject.toml` içinde tanımlı).
