# Sunum: “Aradığın şey mi, yanında satılan mı?”

Veri madenciliği dersi final sunumu için kaydırmalı (scrollytelling) web sunumu. 22 sahneden oluşur; aşağı kaydırdıkça sahne değişir. Sunumdaki tüm sayılar [src/data.js](src/data.js) dosyasında, kaynak dosya yollarıyla birlikte durur. 7. sahnedeki TF-IDF değerleri ve tahminler eğitilmiş modelden çıkarılmıştır ([src/demo_pairs.json](src/demo_pairs.json)).

## Sunumu açma (internet gerekmez)

`dist/index.html` dosyasına çift tıklayın. Bu tek dosya; kodu, stilleri ve fontları içinde taşır.

| Tuş | İşlev |
|---|---|
| ↓ / boşluk / PageDown | sonraki sahne |
| ↑ / PageUp | önceki sahne |
| Home / End | ilk / son sahne |
| Enter | sahnenin animasyonunu yeniden oynat |
| N | konuşmacı notları (izleyiciler de görür) |
| F | tam ekran |
| 0 / 6 | 13. sahnede EXP1 / EXP6 |
| 1 / 2 / 3 | 13. sahnede marka / açıklama / özellikler alanını aç-kapat |

Sağdaki noktalara tıklayarak da istediğiniz sahneye gidebilirsiniz. Sunum 1280×720 için tasarlandı; başka çözünürlüklerde oranı koruyarak ölçeklenir. İşletim sisteminde "hareketi azalt" ayarı açıksa animasyonlar kapanır.

## Geliştirme

```powershell
npm install
npm run dev      # canlı önizleme: http://localhost:5173
npm run build    # dist/index.html üretir
npm run shots    # dist'i file:// ile açar, her sahnenin 1280x720 görüntüsünü screenshots/ klasörüne kaydeder ve çakışma kontrolü yapar
```

`npm run shots` her sahne için şunları kontrol eder: ekranda tek bir sahne metninin görünmesi, görseldeki yazıların metin sütununa, birbirine ya da görsel alanın dışına taşmaması, konsolda hata olmaması. Ayrıca hızlı tuş basışlarıyla baştan sona bir geçiş yapar. Playwright'ın beklediği tarayıcı kurulu değilse, `ms-playwright` klasöründeki mevcut Chromium'u kullanır (ya da `CHROMIUM_PATH` ortam değişkeni ile bir yol verilebilir).

## Dosyalar

- `src/scenes.js`: grafikler, etkileşimler ve test karşılaştırması
- `src/deck.js` — 22 sahnenin sırası
- `src/journey.js` — proje aşamaları ve demo
- `src/main.js`: kaydırma, klavye, sahne geçişleri ve kare döngüsü (her sahne ayrı `try/catch` içinde)
- `src/notes.json`: konuşmacı notları
- `src/data.js`: tüm sayılar ve kaynakları
- `scripts/shoot.mjs`: ekran görüntüsü ve yerleşim kontrolü

## Bilerek gösterilmeyenler

- **Kayıp (loss) eğrisi:** Eğitim sırasında kaydedilmedi. 13. sahne bunun yerine sekiz deneyin gerçek doğrulama sonuçlarını gösterir.
- **Aşırı öğrenme (overfitting) grafiği:** Gösterilmedi; elimizde buna dair ölçüm yok.
- **2. sahnedeki arama sonuçları:** Temsilîdir; ekranda da böyle etiketlenmiştir.

## Prova

7. sahne TF-IDF, 13. sahne sekiz deney, 14. sahne gelişim, 18. sahne test, 19. sahne demo. Hazır örnek çevrimdışı çalışır. Canlı bağlantı için proje kökünden `python app/server.py` çalıştırın. N ile açılan notlar sunum ekranında görünür. [Konuşma taslağı](konusma_taslagi.md)
