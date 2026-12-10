# Aşama 12 — SGD hiperparametre optimizasyonu

## Deney düzeni

Altı ayar birleşimi, FULL-EXP6’nın sorgu, başlık, marka ve madde madde ürün özelliklerinden (bullet) oluşan 320.002 sütunlu seyrek TF-IDF gösterimiyle karşılaştırıldı. Beş yeni adayın her biri eğitim kümesindeki 1.253.047 kaydın tamamını kullandı. Karşılaştırma 140.016 doğrulama kaydı üzerinde yapıldı. Resmî test 14. aşamaya bırakıldı.

[Deney protokolünde](../../docs/deney_protokolu.md) 12. aşamaya özel bir arama planı yer almadığı için arama `alpha` ve `loss` ile sınırlandı. FULL-EXP6’nın gerçek çalışma kaydındaki `alpha=1e-5` değerinin 0,1, 1 ve 10 katı, `log_loss` ve `hinge` ile eşleştirildi. Tüm parametreler eğitimden önce kaydedildi. L2 cezası, dengeli sınıf ağırlıkları, rastgelelik tohumu 42, en çok 30 iterasyon, `tol=0.001` ve diğer SGD parametreleri referanstan alındı. Seçimde tam hassasiyetli Macro-F1, eşitlikte daha yüksek C F1 ve ardından daha düşük C → E kullanıldı. Üçünün de eşit olması durumunda plandaki sıra geçerliydi ve referans ilk sıradaydı. [Deney planı](plan.json) · [Referans parametreleri](../10_full/models/FULL-EXP6_params.json) · [Referans çalışma kaydı](../10_full/logs/condition_FULL-EXP6.json)

11. aşama README’sindeki Python 3.13 yönergesi, dört modelin tablolarını ve raporunu kayıtlı tahminlerden yeniden üretmek içindir. FULL-EXP6’nın eğitimi ve bu aşamadaki SGD eğitimleri Python 3.12.1, NumPy 2.5.4, pandas 3.1.0, SciPy 1.18.1, scikit-learn 1.9.1, PyArrow 26.0.0, psutil 7.2.2 ve threadpoolctl 3.7.0 kullandı. SGD için `n_jobs=1` ve sayısal kütüphaneler için iş parçacığı sınırı 4 olarak korundu. [Ortam ve girdi doğrulaması](provenance.json)

## Doğrulama

Hazırlanmış Parquet dosyalarının ve altı seyrek bloğun içeriği SHA-256 ile arşive karşı denetlendi. Eğitim ve doğrulama kimlik sıraları, etiket sıraları ve eğitim sınıf ağırlıkları referansla eşleşti. Eğitim matrisi diske eşlemeli CSR olarak birleştirildi. Adayların tahmin CSV’leri geri okundu. Eksik, fazla veya yinelenen kimlik, boş tahmin, geçersiz sınıf, gerçek etiket farkı ve sorgu grubu farkı denetlendi. Metrikler dosyalardan yeniden hesaplandı. FULL-EXP6 değerleri tam hassasiyette 10. aşama çalışma kaydı ve 11. aşama sonuç tablosuyla eşleşti. [Girdi ve blok kayıtları](provenance.json) · [11. aşama metrikleri](../11_models/metrics.csv)

## Doğrulama sonuçları

| Aday | loss | alpha | Accuracy | Macro-F1 | C precision | C recall | C F1 | C → E | E recall | Eğitim (sn) | İterasyon | Uyarı |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [FULL-EXP6](../10_full/logs/condition_FULL-EXP6.json) | log_loss | 1e-05 | %64,5633 | %40,9916 | %18,0219 | %32,6717 | %23,2300 | %48,4543 | %80,5654 | 129,76 | 17 | 0 |
| [SGD-log_loss-1e-06](SGD-log_loss-1e-06/run.json) | log_loss | 1e-06 | %61,4980 | %39,2118 | %17,8500 | %23,2346 | %20,1895 | %47,8685 | %75,1972 | 247,10 | 20 | 0 |
| [SGD-log_loss-1e-04](SGD-log_loss-1e-04/run.json) | log_loss | 1e-04 | %66,5988 | %38,9620 | %19,5759 | %32,4439 | %24,4183 | %58,0540 | %87,5048 | 81,89 | 8 | 0 |
| [SGD-hinge-1e-06](SGD-hinge-1e-06/run.json) | hinge | 1e-06 | %62,1308 | %38,8778 | %13,5115 | %29,7755 | %18,5881 | %47,7058 | %76,3271 | 164,94 | 30 | 1 |
| [SGD-hinge-1e-05](SGD-hinge-1e-05/run.json) | hinge | 1e-05 | %63,9270 | %39,2141 | %14,0743 | %35,8933 | %20,2200 | %45,9486 | %80,7994 | 123,94 | 18 | 0 |
| [SGD-hinge-1e-04](SGD-hinge-1e-04/run.json) | hinge | 1e-04 | %64,8747 | %36,2703 | %12,8240 | %43,3127 | %19,7889 | %48,3567 | %85,7666 | 88,16 | 17 | 0 |

C → E, gerçek etiketi C olan ürünlerin tam eşleşme (E) olarak işaretlenme oranıdır. Paydası 3.073’tür. [Tam hassasiyetli metrikler](metrics.csv) · [Tahmin kontrolleri](checks.csv)

## Seçim ve referansa göre fark

**FULL-EXP6** seçildi. Ayarları `loss=log_loss` ve `alpha=1e-05`, doğrulama Macro-F1 değeri **%40,9916**.

| Metrik | FULL-EXP6 | Seçilen ayar | Fark (yüzde puan) |
| --- | --- | --- | --- |
| Accuracy | %64,5633 | %64,5633 | +0,0000 |
| Macro-F1 | %40,9916 | %40,9916 | +0,0000 |
| C precision | %18,0219 | %18,0219 | +0,0000 |
| C recall | %32,6717 | %32,6717 | +0,0000 |
| C F1 | %23,2300 | %23,2300 | +0,0000 |
| C → E | %48,4543 | %48,4543 | +0,0000 |
| E recall | %80,5654 | %80,5654 | +0,0000 |

| Model | Gerçek tamamlayıcı | Doğru C | C iken E tahmini |
| --- | --- | --- | --- |
| FULL-EXP6 | 3.073 | 1.004 | 1.489 |

Beş yeni adayın Macro-F1 değeri FULL-EXP6’nın altında kaldı. En fazla tamamlayıcı ürünü `hinge, alpha=1e-4` yakaladı (1.331). Bu adayın C → E hata sayısı 1.486, C F1 değeri %19,7889 ve Macro-F1 değeri %36,2703 oldu.

`hinge, alpha=1e-6` koşusu plandaki 30 iterasyon sınırına ulaştı ve yakınsama uyarısı verdi. Bu koşunun tahminleri ve metrikleri doğrulandı. [Çalışma kaydı](SGD-hinge-1e-06/run.json)

Ayar seçimi ve karşılaştırma aynı doğrulama kümesinde yapıldığı için sonuç bir doğrulama bulgusudur. Seçilen model referansla aynı olduğu için eşleştirilmiş güven aralığı hesabına gerek kalmadı.

## 13. aşama girdileri

- [Seçilen modelin NPZ dosyası](../10_full/models/FULL-EXP6.npz)
- [Doğrulanmış tahmin CSV’si](../10_full/validation_predictions_FULL-EXP6.csv), `FULL-EXP6` sütunu
- [Ayarlar, dosya yolları ve SHA-256 özetleri](selected.json)

Kaydedilen model geri yüklenerek aynı doğrulama bloklarında 140.016 tahminin tamamı yeniden üretildi ve CSV’deki tahminlerle birebir eşleşti.
