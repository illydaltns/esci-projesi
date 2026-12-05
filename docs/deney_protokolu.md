# E-Ticaret Aramalarında Ürün Bilgilerinin İlgililik Sınıflandırmasına ve Exact–Complement Ayrımına Etkisi

## Araştırma soruları ve hipotezler

- **RQ1** Ek ürün bilgilerinin kullanılması, ürün ilgililik sınıflandırmasının genel performansını artırıyor mu?
- **RQ2** Marka, açıklama ve ürün özelliklerinden hangisi sınıflandırma performansına daha fazla katkı sağlıyor?
- **RQ3** Ek ürün bilgilerinin kullanılması Exact ve Complement sınıfları arasındaki yanlış sınıflandırmaları azaltıyor mu?
- **RQ4** Farklı makine öğrenmesi algoritmaları kullanıldığında sınıflandırma performansı nasıl değişiyor?

- **H1** Bütün ek ürün bilgilerinin kullanılması, sorgu ve başlık referansına göre Macro-F1 performansını artırır.
- **H2** Marka, açıklama ve ürün özelliklerinin bireysel katkıları birbirinden farklıdır.
- **H3** Ek ürün bilgilerinin kullanılması Complement ürünlerinin Exact olarak yanlış sınıflandırılma oranını azaltır. Ters yöndeki E→C hatası ve Exact performansı ayrıca değerlendirilir.
- **H4** Alternatif model veya metin temsil yöntemleri mevcut TF-IDF + SGD referansına göre daha yüksek Macro-F1 sağlayabilir.

Hipotezler ileriye dönüktür. Notebook 06'daki önceki RQ1 ve H1, eğitim kapsamının 92.928 pilot satırdan 1.253.047 train satırına çıkarılmasına ilişkin ayrı bir ön deneydir. Bu ön deneyde yalnız sorgu ve başlık kullanıldı. Tek pilot örneklemi ve seed ile elde edilen validation farkı, eğitim ölçeği hipotezini bu koşullarda destekler.

## Ana deney matrisi

Üç ek ürün alanının var/yok seviyeleri, sorgu ve başlık her zaman sabitken tam faktöriyel bir **2³** tasarım oluşturur. Aşama 07'de sekiz koşul çalıştırılmadı. EXP 1'in model ve girdi referansı notebook 06'dan geliyor.

| Deney | Sorgu + Başlık | Marka | Açıklama | Özellikler |
|---|---|---|---|---|
| EXP 1 | Var | Yok | Yok | Yok |
| EXP 2 | Var | Var | Yok | Yok |
| EXP 3 | Var | Yok | Var | Yok |
| EXP 4 | Var | Var | Var | Yok |
| EXP 5 | Var | Yok | Yok | Var |
| EXP 6 | Var | Var | Yok | Var |
| EXP 7 | Var | Yok | Var | Var |
| EXP 8 | Var | Var | Var | Var |

H1 için EXP 8 ile EXP 1 karşılaştırılır. H2 için EXP 2, 3 ve 5'in EXP 1'e göre farkları, diğer alanlar kapalıyken bireysel katkıları ölçer. Bir alanın diğer alanlar açıkken katkısı ve etkileşimleri, matrisin eşleştirilmiş koşulları üzerinden ayrıca incelenebilir. H3 için iki yöndeki hata, C ve E sınıf metrikleriyle birlikte ölçülür. RQ4/H4 ayrı model karşılaştırmaları gerektirir. Bu karşılaştırmalarda aynı veri bölümleri ve karşılaştırılan koşul için aynı ürün alanları kullanılır.

## Veri protokolü

- Amazon Shopping Queries Dataset (ESCI), ABD pazarı ve büyük sürüm. Etiketler E (Exact), S (Substitute), C (Complement), I (Irrelevant).
- Train 1.253.047, validation 140.016 ve resmî test 425.762 eşleşme. Random seed 42.
- Tüm ana deneylerde aynı bölüm atamaları ve aynı `example_id` değerleri kullanılır. Eksik ürün alanları boş metinle temsil edilir ve örnekler korunur.
- Özellik dönüşümleri ve sınıf ağırlıkları yalnız train üzerinde öğrenilir. Validation üzerinde performans karşılaştırması, model ve hiperparametre seçimi yapılır. Resmî test model seçimi tamamlandıktan sonra kullanılır ve resmî atamalar korunur.
- Train–validation sorgu kimliği, normalize sorgu ve sorgu grubu kesişimleri sıfırdır. Ortak ürünler, aynı katalogda yeni sorguları sınıflandırma senaryosunda kendi başına sızıntı kanıtı oluşturmaz. Yeni ürünlere genelleme için görülmemiş ürün dilimi ayrıca ölçülür. Resmî train ile test arasında `piano` sorgusu ortaktır.

## Model protokolü

SGD referansı `loss=log_loss`, `penalty=l2`, `alpha=1e-5`, `max_iter=30`, `tol=1e-3`, `random_state=42`, `class_weight=balanced`, `early_stopping=False`, `n_jobs=1`.

Sorgu ve başlık için ortak TF-IDF, train üzerinde ayrı sorgu ve başlık belgeleriyle öğrenilir. Ayarlar `ngram_range=(1, 2)`, `max_features=50000`, `min_df=2`, `sublinear_tf=True`, `norm=l2`, `dtype=float32`, `lowercase=True` ve A token kalıbı `(?u)\b\w\w+\b`. Seyrek `[Q, T, Q*T, |Q-T|]` blokları korunur. Ek ürün alanları için ayrı bloklar planlanıyor. Sözlük boyutları, sorguyla ilişki blokları ve bellek optimizasyonu sonraki aşamada kesinleştirilecek.

## Değerlendirme protokolü

**Birincil metrik Macro-F1.** Model seçimi validation Macro-F1 üzerinden yapılır. Eşitlikte Complement F1 kullanılır.

İkincil ölçümler Accuracy, Weighted-F1, sınıf bazlı Precision, Recall ve F1, ham ve gerçek sınıfa göre normalize karışıklık matrisi, C→E ve E→C oranları, eğitim süresi ve bellek tüketimidir. C→E paydası gerçek C, E→C paydası gerçek E sayısıdır. Bellek ölçümünde örnekleme yöntemi belirtilir. Aşama sınırı RSS ölçümü gerçek tepe bellek olarak sunulmaz.

Ana deneylerden sonra aynı örneklere hizalanmış tahminlerle sorgu grubu bazında eşleştirilmiş bootstrap güven aralıkları, alan doluluğu ve train'de görülmüş/görülmemiş ürün analizleri planlanıyor.

## Kayıtlı tam veri referansı

Notebook 06'nın aynı 140.016 validation örneği üzerindeki sonuçlarıdır.

| Metrik | Değer |
|---|---:|
| Accuracy | 0,6552 |
| Macro-F1 | 0,3978 |
| Exact F1 | 0,7970 |
| Substitute F1 | 0,2750 |
| Complement F1 | 0,2204 |
| Irrelevant F1 | 0,2990 |
| Complement Recall | 0,3209 |
| C→E | 0,5281 |
| E→C | 0,0335 |

[Genel metrikler](../reports/tables/full_metrikler.csv) · [Sınıf metrikleri](../reports/tables/full_sinif_metrikleri.csv) · [Kayıtlı tahminler](../reports/tables/full_validation_tahminleri.csv)
