# Aşama 10 · Tam veri alan deneyleri

Beş yeni koşul 1.253.047 eğitim kaydıyla eğitildi ve aynı 140.016 doğrulama kaydında değerlendirildi. TF-IDF sözlükleri ve IDF değerleri eğitimden öğrenildi. Resmî test kullanılmadı. C → E oranının paydası gerçek etiketi C olan 3.073 doğrulama kaydıdır.

## Doğrulama sonuçları

| Deney | Alanlar | Kaynak | Accuracy | Macro-F1 | C precision | C recall | C F1 | C → E | E recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FULL-EXP1 | sorgu + başlık | [09](09_full/metrics.csv) | 65,5161% | 39,7839% | 16,7801% | 32,0859% | 22,0360% | 52,8148% | 83,7211% |
| FULL-EXP2 | sorgu + başlık + marka | [09](09_full/metrics.csv) | 64,9776% | 40,6228% | 18,0347% | 30,1009% | 22,5555% | 52,0664% | 81,7180% |
| FULL-EXP3 | sorgu + başlık + açıklama | [10](10_full/validation_predictions_FULL-EXP3.csv) | 65,5682% | 40,2842% | 17,9867% | 31,6303% | 22,9326% | 52,7823% | 83,4253% |
| FULL-EXP4 | sorgu + başlık + marka + açıklama | [10](10_full/validation_predictions_FULL-EXP4.csv) | 65,0640% | 40,9111% | 18,9626% | 29,3850% | 23,0504% | 52,5220% | 81,6778% |
| FULL-EXP5 | sorgu + başlık + bullet | [09](09_full/metrics.csv) | 65,2925% | 40,9043% | 19,1662% | 31,5652% | 23,8505% | 51,2854% | 82,3324% |
| FULL-EXP6 | sorgu + başlık + marka + bullet | [10](10_full/validation_predictions_FULL-EXP6.csv) | 64,5633% | 40,9916% | 18,0219% | 32,6717% | 23,2300% | 48,4543% | 80,5654% |
| FULL-EXP7 | sorgu + başlık + açıklama + bullet | [10](10_full/validation_predictions_FULL-EXP7.csv) | 65,7289% | 40,8643% | 19,8911% | 30,9144% | 24,2069% | 52,3593% | 83,3665% |
| FULL-EXP8 | sorgu + başlık + marka + açıklama + bullet | [10](10_full/validation_predictions_FULL-EXP8.csv) | 65,4654% | 40,9737% | 18,3739% | 31,6954% | 23,2625% | 51,0251% | 82,5562% |

En yüksek Macro-F1 FULL-EXP6 koşulunda 40,9916% oldu. C sınıfında en yüksek F1 FULL-EXP7 koşulunda 24,2069% oldu. En düşük C → E hata oranı FULL-EXP6 koşulunda 48,4543% oldu.

## Tek alan ekleme karşılaştırmaları

| Eklenen alan | Karşılaştırma | Δ Accuracy (puan) | Δ Macro-F1 (puan) | Δ C F1 (puan) | Δ C → E (puan) |
|---|---|---:|---:|---:|---:|
| marka | FULL-EXP1 → FULL-EXP2 | -0,5385 | +0,8389 | +0,5195 | -0,7485 |
| açıklama | FULL-EXP1 → FULL-EXP3 | +0,0521 | +0,5003 | +0,8967 | -0,0325 |
| bullet | FULL-EXP1 → FULL-EXP5 | -0,2235 | +1,1204 | +1,8145 | -1,5295 |
| açıklama | FULL-EXP2 → FULL-EXP4 | +0,0864 | +0,2883 | +0,4949 | +0,4556 |
| bullet | FULL-EXP2 → FULL-EXP6 | -0,4142 | +0,3688 | +0,6745 | -3,6121 |
| marka | FULL-EXP3 → FULL-EXP4 | -0,5042 | +0,6268 | +0,1178 | -0,2603 |
| bullet | FULL-EXP3 → FULL-EXP7 | +0,1607 | +0,5801 | +1,2743 | -0,4230 |
| bullet | FULL-EXP4 → FULL-EXP8 | +0,4014 | +0,0626 | +0,2121 | -1,4969 |
| marka | FULL-EXP5 → FULL-EXP6 † | -0,7292 | +0,0873 | -0,6205 | -2,8311 |
| açıklama | FULL-EXP5 → FULL-EXP7 † | +0,4364 | -0,0399 | +0,3564 | +1,0739 |
| açıklama | FULL-EXP6 → FULL-EXP8 | +0,9020 | -0,0179 | +0,0325 | +2,5708 |
| marka | FULL-EXP7 → FULL-EXP8 | -0,2635 | +0,1094 | -0,9444 | -1,3342 |

Farklar ortak doğrulama kümesindeki gözlemlerdir. Küçük farklar için istatistiksel üstünlük sonucu çıkarılmadı. † FULL-EXP5 → FULL-EXP6 ve FULL-EXP5 → FULL-EXP7 karşılaştırmalarında bullet bloğu da değiştiği için fark, yalnızca eklenen alana atfedilemez.

## Bullet referans kontrolü

10 verisiyle eğitilen ek FULL-EXP5 referansında Macro-F1 40,9050%, C F1 23,8417% ve C → E 51,3179% oldu. 09 arşivine göre 140.016 kaydın 37 tanesinde tahmin değişti. Ana tablodaki FULL-EXP5 satırı 09 arşivinden alınmıştır. [Referans ölçümleri](10_full/bullet_reference.json)

| Eklenen alan | Aynı veriyle karşılaştırma | Δ Accuracy (puan) | Δ Macro-F1 (puan) | Δ C F1 (puan) | Δ C → E (puan) |
|---|---|---:|---:|---:|---:|
| marka | FULL-EXP5 → FULL-EXP6 | -0,7299 | +0,0865 | -0,6117 | -2,8637 |
| açıklama | FULL-EXP5 → FULL-EXP7 | +0,4357 | -0,0407 | +0,3652 | +1,0413 |

## Girdi ve kontroller

- PILOT-EXP3 ve PILOT-EXP8 için ayrı ayrı 140.016 eşleşme ve sıfır eksik, fazla, yinelenen kimlik ve tahmin farkı doğrulandı. [Pilot karşılaştırması](../pilot_validation_3121/prediction_comparison.csv)
- Betik, kabul edilmiş iki Parquet dosyasını `data/processed/` altından okudu. İki dosyanın da SHA-256 özeti 08 arşiviyle eşleşti. [Girdi yolları ve özetler](10_full/input_paths.json)
- 09 arşivi Python 3.13.7 ve farklı bir ürün Parquet kopyası kullandı. Yeni koşullar Python 3.12.1 kullandı ve eşleşme Parquet dosyasının 09 ile aynı olduğu doğrulandı. Başlık ve marka alanlarının sözlük, IDF ve eğitim/doğrulama CSR özetleri 09 arşiviyle birebir eşleşti. Bu nedenle FULL-EXP1 yeniden eğitilmedi. FULL-EXP1-NB06 ayrı bir koşul olarak sayılmadı.
- Bullet sözlüğüne 7 yeni terim girdi ve iki sözlükte ortak olan 566 terimin IDF değeri değişti. Eğitim CSR öğe sayısı 262.178.179 → 262.180.010, doğrulama CSR öğe sayısı 29.235.688 → 29.236.444 oldu. 10’da bullet kullanan tüm koşullar aynı yeni bloğu kullandı. [Blok karşılaştırması](10_full/verified_blocks.json)
- Açıklama sözlüğü ve IDF değerleri 6.265 kayıtla scikit-learn’e karşı kontrol edildi. 32 kayıtlık matris kontrolünde sekiz koşulun alan seçimi, genişliği ve kimlik sırası doğrulandı. [Küçük kontrol kaydı](10_full/logs/subset_check_description.json)
- Yeni tahminler ortak doğrulama kaydıyla kimlik ve gerçek etiket üzerinden eşleştirildi. 08 ve 09 arşivleri ile kabul edilmiş veri dosyalarının aynı kaldığı doğrulandı. [Dosya özetleri](10_full/protected_sha256.csv)
- FULL-EXP8 öncesi 86.09 GiB boş disk alanı ve 3.69 GiB kullanılabilir RAM ölçüldü. Eğitim matrisinin veri ve sütun dizinleri 3.73 GiB tuttu ve diske eşlenerek işlendi. [FULL-EXP8 çalışma kaydı](10_full/logs/condition_FULL-EXP8.json)
- [Çalıştırma komutları](../README.md#aşama-10-tam-veri-deneylerinin-tamamlanması), [paketler ve donanım](10_full/hardware.json), [ayarlar](10_full/config.json), [süreler](10_full/timings.csv), [uyarılar](10_full/warnings.csv) ve [kontroller](10_full/checks.csv).
- FULL-EXP7’nin ilk denemesi kullanılabilir RAM 0,17 GiB’ye düşünce durdu. CSR dizileri parçalar halinde dosyaya yazılıp eğitim için sonradan belleğe eşlendi. Tamamlanan koşulların çıktıları doğrulandı ve yalnızca bekleyen koşullar yürütüldü. [İlk denemenin kaydı](10_full/logs/condition_FULL-EXP7_aborted_low_memory.json)
- Sonraki FULL-EXP7 denemesi eğitimde 0,16 GiB kullanılabilir RAM ile durdu. Yeniden denemede Windows, bellek baskısı sırasında yalnızca deney sürecinin çalışma kümesini küçülttü. Eğitim kayıtları, seyrek matris değerleri ve model ayarları korundu. [Kesinti kaydı](10_full/logs/condition_FULL-EXP7_aborted_fit_memory.json)
