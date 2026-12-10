# Aşama 11 · Daha güçlü modellerin karşılaştırılması

Üç CPU adayı, 10. aşamadaki FULL-EXP6 ile aynı 1.253.047 eğitim ve 140.016 doğrulama kaydında karşılaştırıldı. Alanlar sorgu, başlık, marka ve bullet olarak sabitlendi. Resmî test değerlendirmesi yapılmadı.

## Model seçimi

Complement Naive Bayes, aşama 10’daki 320.002 sütunlu seyrek TF-IDF gösterimini parça parça kullandı. Histogram Gradient Boosting, aynı bloklardan elde edilen 32 alan özetiyle doğrusal olmayan ilişkileri öğrendi. Bu adayın farkı model ile gösterimin birlikte etkisini ölçer. TF-IDF sözlükleri ve IDF değerleri 10. aşamanın eğitimden öğrenilmiş bloklarından geldi. Ağaçların aralıkları yalnız eğitimde belirlendi. Eksik alanı olan kayıtlar korundu. [Eğitim öncesi plan](11_models/plan.md)

## Doğrulama sonuçları

| Model | Kaynak | Accuracy | Macro-F1 | C precision | C recall | C F1 | C → E | E recall | Fit (sn) | Tahmin (sn) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF + SGD | 10 arşivi | %64,5633 | %40,9916 | %18,0219 | %32,6717 | %23,2300 | %48,4543 | %80,5654 | 129.76 | 1.08 |
| TF-IDF + Complement Naive Bayes | 11 tam veri | %35,7902 | %27,9590 | %5,7748 | %69,8666 | %10,6678 | %11,4546 | %36,3609 | 14.64 | 1.18 |
| Özet özellikler + Histogram Gradient Boosting | 11 tam veri | %42,3823 | %31,2913 | %4,0749 | %37,5854 | %7,3527 | %24,9268 | %44,7828 | 27.16 | 0.80 |
| TF-IDF + LinearSVC | Colab CPU | %60,2981 | %37,6299 | %14,5537 | %19,9479 | %16,8291 | %49,7234 | %73,4806 | 10249.72 | 0.76 |

C → E paydası gerçek etiketi C olan 3.073 kayıttır. Açıklama alanı içeren FULL-EXP7’nin C F1 değeri %24,2069. Ana karşılaştırmada FULL-EXP6 kullanıldı. [10. aşama sonuçları](10_full/metrics.csv)

## Aynı alanlı SGD’ye göre farklar

| Aday | accuracy | macro_f1 | c_precision | c_recall | c_f1 | c_to_e | e_recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF + Complement Naive Bayes | -28,7731 | -13,0326 | -12,2471 | +37,1949 | -12,5622 | -36,9997 | -44,2045 |
| Özet özellikler + Histogram Gradient Boosting | -22,1810 | -9,7003 | -13,9470 | +4,9138 | -15,8773 | -23,5275 | -35,7825 |
| TF-IDF + LinearSVC | -4,2652 | -3,3617 | -3,4682 | -12,7237 | -6,4009 | +1,2691 | -7,0848 |

Bu tablodaki farklar yüzde puandır. 7.489 sorgu grubundan 2.000 eşleştirilmiş bootstrap tekrarıyla %95 güven aralıkları hesaplandı. [Tüm güven aralıkları](11_models/bootstrap_ci.csv)

| Aday | Macro-F1 farkı | %95 Macro-F1 aralığı | %95 C F1 aralığı |
|---|---:|---:|---:|
| TF-IDF + Complement Naive Bayes | -13,0326 | -13,9167 ile -12,1421 | -15,0245 ile -10,2157 |
| Özet özellikler + Histogram Gradient Boosting | -9,7003 | -10,6715 ile -8,7192 | -18,5924 ile -13,2011 |
| TF-IDF + LinearSVC | -3,3617 | -3,9469 ile -2,7503 | -8,0297 ile -4,8435 |

## Tamamlayıcı ürün sayıları

| Model | Gerçek C | Doğru C | Tam eşleşme tahmini verilen gerçek C | C tahmini |
|---|---:|---:|---:|---:|
| TF-IDF + SGD | 3073 | 1004 | 1489 | 5571 |
| TF-IDF + Complement Naive Bayes | 3073 | 2147 | 352 | 37179 |
| Özet özellikler + Histogram Gradient Boosting | 3073 | 1155 | 766 | 28344 |
| TF-IDF + LinearSVC | 3073 | 613 | 1528 | 4212 |

[Tamamlayıcı ürün sayıları](11_models/complement_counts.csv)

İki aday daha fazla gerçek tamamlayıcıyı yakaladı ve daha azını tam eşleşme sandı. Buna karşılık tamamlayıcı diye işaretledikleri ürünlerin daha küçük bir bölümü gerçekten tamamlayıcıydı. Gerçek tam eşleşmeleri yakalama oranı da iki adayda düştü. Tamamlayıcı F1’i bu nedenle C recall artışına rağmen geriledi.

## LinearSVC

LinearSVC, SGD ve Complement Naive Bayes ile aynı 320.002 sütunlu seyrek TF-IDF bloklarını kullandı. Eğitim float64 disk eşlemeli CSR ile, doğrulama ayrı süreçte seyrek parçalarla yapıldı. Primal L2 ve squared hinge ayarları eğitim öncesinde sabitlendi. [Eğitim öncesi plan](11_models/linearsvc_plan.md)

SGD’ye göre C precision -3,4682, C recall -12,7237, C F1 -6,4009, C → E +1,2691 ve E recall -7,0848 yüzde puan değişti.

Eğitimde sınıflar arasında en yüksek iterasyon sayısı 113. Yakınsama uyarısı alınmadı. Eğitim sürecinde en düşük örneklenen kullanılabilir RAM 2771.2 MiB. [Eğitim günlüğü](../linearsvc_cpu_01/logs/LinearSVC_fit.json) · [Kaynak ölçümleri](../linearsvc_cpu_01/logs/LinearSVC_fit_resources.csv)

LinearSVC’nin eğitim süresi Google Colab CPU ortamında ölçüldü. Bu aşamada metrikler ve güven aralıkları kayıtlı tahminlerden yeniden hesaplandı. [Colab tamamlanma kaydı](../linearsvc_cpu_01/completed.json) · [Tahmin günlüğü](../linearsvc_cpu_01/logs/LinearSVC.json)

## Süre ve bellek

| Model | Eğitim girdisi hazırlığı (sn) | Fit (sn) | Doğrulama özeti (sn) | Tahmin (sn) | Örneklenmiş tepe RSS (MiB) |
|---|---:|---:|---:|---:|---:|
| TF-IDF + SGD | 9.22 | 129.76 | 0.00 | 1.08 | 2764.3 |
| TF-IDF + Complement Naive Bayes | 0.00 | 14.64 | 0.00 | 1.18 | 525.5 |
| Özet özellikler + Histogram Gradient Boosting | 9.60 | 27.16 | 1.05 | 0.80 | 1075.6 |
| TF-IDF + LinearSVC | 23.12 | 10249.72 | 0.00 | 0.76 | 8386.0 |

RSS, girdi doğrulamasından sonraki aşamalarda 0,5 saniye aralıklarla örneklenen süreç belleğidir. ComplementNB fit ve tahmin sürelerine seyrek parçaları okuma dahildir. Ağaç özetleme süreleri ayrı gösterildi. Aşama 10 SGD süreleri kendi koşusundan alındı. [Çalışma süreleri](11_models/timings.csv)

## 12. aşama için çıkarım

12. aşamada öncelik TF-IDF + SGD ayarlarına verilebilir. Bu model en yüksek doğrulama Macro-F1’ini (%40,9916) verdi.

## Doğrulama ve yeniden çalıştırma

Her adayın tahmin dosyası yeniden okundu. 140.016 benzersiz kimliğin tümü referanstaki gerçek etiket ve sorgu grubuyla eşleşti. Metrikler ve karışıklık matrisi toplamları tahminlerden doğrulandı. Arşiv doğrulaması FULL-EXP6 tahmininin ve blok bildiriminin SHA-256 değerlerini çalışma günlükleriyle karşılaştırır. Parquet ve CSR dosyaları eldeyse `summarize --verify-inputs` ile bunların SHA-256 değerleri de kontrol edilebilir. [Kontroller](11_models/checks.csv) · [Ayarlar ve girdi yolları](11_models/config.json) · [Yeniden çalıştırma](../README.md#aşama-11-model-karşılaştırması)
