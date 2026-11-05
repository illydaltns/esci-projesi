# Amazon ESCI TF-IDF Tokenizasyon Kontrolü
Bu rapor 05_tokenizasyon_kontrolu.ipynb tarafından hesaplanan sonuçlardan üretilmiştir.

## Amaç ve kontrollü tasarım
Soru: Tek karakterli sözcük/sayı parçalarının korunması sorgu+başlık modelini ve Complement–Exact hatalarını değiştiriyor mu?
04 aşamasındaki 92,928 eğitim eşleşmesi (5,000 grup) ve 140,016 validation eşleşmesi aynı sırayla kullanıldı. Yalnızca query ve product_title_clean modele girdi. Kayıtlı kimlikler/gruplar okundu; yeni örneklem veya split oluşturulmadı.
A: '(?u)\\b\\w\\w+\\b'; B: '(?u)\\b\\w+\\b'. Tek değişken token_pattern. Her koşulun sözlük/IDF’si yalnızca aynı pilot eğitim belgelerinde bir kez öğrenildi; validation sadece transform edildi.
Her iki model class_weight=balanced ve random_state=42 kullanır. Önceki SGD ayarları (log_loss, l2, alpha=1e-5, max_iter=30, tol=1e-3, early_stopping=False dahil) aynıdır. TF-IDF unigram+bigram, max_features=50.000, min_df=2, sublinear_tf=True, float32 ve L2 norm sabittir. Lowercase=True; stopword silme/kökleme yoktur. Her eşleşmenin sorgusu ve başlığı ayrı belge sayılır, tekrarlar korunur. İlişki blokları [Q,T,Q*T,|Q-T|] CSR’dir.

## A koşulunun 04 balanced yeniden üretimi
Validation tahmin farkı: 0. Metrik uyumu (mutlak tolerans 1e-12): True. Sözlük, IDF, eğitim ve validation özellik matrislerinin hashleri 04 ile birebir eşleşti. Eğitim sıra/etiket hashleri ve validation kimlik/grup/etiket/sırası doğrulandı.

## Gerçek eğitim metinlerinde token farkları
Örnekler sonuçlara bakılmadan eğitim başlıklarındaki ondalık/tireli kod/tek karakter biçimlerinden ilk iki example_id alınarak seçildi. Tam sorgu, başlık, ürün kimliği ve token listeleri token_gercek_metin_ornekleri.csv içindedir. Aşağıda eşleşen kısa parça gösterilir.
- ondalik_sayi, example_id=4015, ürün=B07MWBP276: '3.25'; A=["25"], B=["3", "25"]. Başlığa eklenen tek karakter parçaları: ["3"].
- ondalik_sayi, example_id=4016, ürün=B07MW6GTDC: '3.25'; A=["25"], B=["3", "25"]. Başlığa eklenen tek karakter parçaları: ["3"].
- tireli_kod, example_id=15199, ürün=B07496Q3D2: 'G-072'; A=["072"], B=["g", "072"]. Başlığa eklenen tek karakter parçaları: ["g"].
- tireli_kod, example_id=15517, ürün=B075FH545Z: 'F-150'; A=["150"], B=["f", "150"]. Başlığa eklenen tek karakter parçaları: ["f"].
- tek_karakter, example_id=744, ürün=B07Z7S9W2J: 's'; A=[], B=["s"]. Başlığa eklenen tek karakter parçaları: ["s"].
- tek_karakter, example_id=745, ürün=B0814PH3ZS: '2'; A=[], B=["2"]. Başlığa eklenen tek karakter parçaları: ["2"].
B, noktalamayı korumaz ve tireli model kodlarını/ondalık sayıları bütün tutmaz; yalnızca yeni tek karakterli parçaları tutar. Buradaki tokenlar sözlük filtresi öncesidir. min_df ve max_features nedeniyle hepsi son sözlüğe girmeyebilir. Yeni unigramlar bigramları da değiştirir.

## Özellik boyutu ve sözlük
- A: sözlük 50,000; sınıflandırıcı boyutu 200,000; sözlükte tek karakter unigram 0; bigram 35,213.
- B: sözlük 50,000; sınıflandırıcı boyutu 200,000; sözlükte tek karakter unigram 40; bigram 35,537.
Ortak sözlük özelliği: 45,979; yalnızca A: 4,021; yalnızca B: 4,021. Sabit max_features altında yeni terimler bazı eski terimlerin yerini alabilir. IDF ve L2 normalizasyonu da değişebileceğinden sonucu yalnızca birkaç yeni katsayının etkisi diye ayıramayız.

## Validation metrikleri
Etiket sırası E,S,C,I. C→E/S/I paydası gerçek C; E→C paydası gerçek E. Recall paydası gerçek sınıf, precision paydası o sınıfa tahmin sayısıdır. Zero_division=0 kullanılır.
- A: Accuracy %64.54; Macro-F1 0.3270; Complement Precision %13.36, Recall %7.35, F1 0.0949; C→E %74.45; E→C %1.05; Exact Recall %86.08; C tahmin sayısı 1,692.
- B: Accuracy %64.87; Macro-F1 0.3298; Complement Precision %12.82, Recall %6.77, F1 0.0886; C→E %74.91; E→C %1.02; Exact Recall %86.27; C tahmin sayısı 1,622.
Macro-F1 farkı B−A: +0.0028; C tahmin sayısı farkı: -70.
- Accuracy farkı: +0.33 yüzde puan (göreli yüzde değişimi değildir).
- Complement Precision farkı: -0.53 yüzde puan (göreli yüzde değişimi değildir).
- Complement Recall farkı: -0.59 yüzde puan (göreli yüzde değişimi değildir).
- C→E farkı: +0.46 yüzde puan (göreli yüzde değişimi değildir).
- E→C farkı: -0.03 yüzde puan (göreli yüzde değişimi değildir).
- Exact Recall farkı: +0.19 yüzde puan (göreli yüzde değişimi değildir).
- A, E: precision=0.7281, recall=0.8608, F1=0.7889; destek=96,997, tahmin=114,682.
- A, S: precision=0.2900, recall=0.1564, F1=0.2032; destek=27,859, tahmin=15,023.
- A, C: precision=0.1336, recall=0.0735, F1=0.0949; destek=3,073, tahmin=1,692.
- A, I: precision=0.2656, recall=0.1894, F1=0.2211; destek=12,087, tahmin=8,619.
- B, E: precision=0.7307, recall=0.8627, F1=0.7912; destek=96,997, tahmin=114,522.
- B, S: precision=0.2998, recall=0.1656, F1=0.2133; destek=27,859, tahmin=15,387.
- B, C: precision=0.1282, recall=0.0677, F1=0.0886; destek=3,073, tahmin=1,622.
- B, I: precision=0.2741, recall=0.1924, F1=0.2261; destek=12,087, tahmin=8,485.

![A karışıklık matrisleri](figures/token_A_karisiklik.png)
![B karışıklık matrisleri](figures/token_B_karisiklik.png)
Ham ve gerçek sınıfa göre satır normalize matrisler CSV olarak da kaydedildi.

## Complement ve diğer sınıflardaki karşılık
- E precision: B−A +0.26 yüzde puan.
- E recall: B−A +0.19 yüzde puan.
- S precision: B−A +0.98 yüzde puan.
- S recall: B−A +0.92 yüzde puan.
- C precision: B−A -0.53 yüzde puan.
- C recall: B−A -0.59 yüzde puan.
- I precision: B−A +0.86 yüzde puan.
- I recall: B−A +0.31 yüzde puan.
C→E: A %74.45, B %74.91. C→S: A %11.78, B %12.27; C→I: A %6.41, B %6.05. Başka yanlış sınıfa kayma doğru C kazanımı değildir. Exact Recall, precision ve genel Macro-F1 birlikte değerlendirilmelidir.
- yanlisken_dogru: 2,885 kayıt. Bu kategoriler kesişebilir.
- dogruyken_yanlis: 2,424 kayıt. Bu kategoriler kesişebilir.
- A_C_E_iken_B_dogru_C: 15 kayıt. Bu kategoriler kesişebilir.
- A_C_E_iken_B_baska_yanlis: 75 kayıt. Bu kategoriler kesişebilir.
- gercek_E_yeni_C_tahmini: 151 kayıt. Bu kategoriler kesişebilir.

## Eğitim süresi ve uyarılar
- A: eğitim 2.586 saniye; validation tahmini 0.052 saniye; tur 15; uyarı 0.
- B: eğitim 2.537 saniye; validation tahmini 0.035 saniye; tur 15; uyarı 0.
TF-IDF fit/transform ve özellik kurma süreleri ayrıca token_sure_bellek.csv içinde bulunur. RSS aşama sınırlarında anlıktır; gerçek tepe RAM değildir. Matrisler dense yapılmadı; boyut/nnz/CSR baytları token_matrisler.csv içinde kayıtlıdır.

## Çıkarımlar ve sınırlar
Bu sabit pilotta B−A Macro-F1 farkı +0.0028, Complement F1 farkı -0.0063, Exact Recall farkı +0.19 yüzde puandır. Etkinin yönü ve büyüklüğü yukarıdaki diğer sınıf sonuçlarıyla birlikte okunmalıdır.
Bu tek çalıştırma istatistiksel üstünlük, genel neden, tam eğitim verisinde üstünlük veya marka/açıklama/özelliklerin faydası hakkında kanıt değildir. Token kuralı ile birlikte seçilen sözlük üyeleri, IDF, bigramlar ve normalize ağırlıklar değişir. Noktalama anlamını veya tam semantik anlamayı kazandığımız iddia edilmez. Validation üzerinde iki önceden tanımlanmış koşul karşılaştırılmıştır; seçime bağlı iyimserlik olabilir. Test sonuçları henüz yoktur.

## Sonraki alan karşılaştırmaları için temsil önerisi
Bu pilotta B, Macro-F1 ve Complement F1 ölçütlerini birlikte koruyamadı. Şimdilik mevcut A temsilini sabitlemek ve B için genellenebilir üstünlük iddiasında bulunmamak daha uygundur.
Bu bir sonraki karşılaştırmalar için geçici protokol önerisidir; tüm görevlerde en iyi tokenizer iddiası değildir. Precision ve Exact/diğer sınıflardaki ödünleşmeler yukarıda açıkça verilmiştir. Seçilen token kuralı, TF-IDF sözlük sınırı, veri/split, model ve ağırlık ayarları sorgu+başlık / +marka / +açıklama / +özellikler koşullarında aynı tutulmalıdır. Her model aynı eğitim belgeleri kapsamı için tanımlanmış sözlük öğrenme protokolünü kullanmalı; validation/test üzerinden sözlük öğrenilmemelidir. Bu aşamada ek alan veya yeni deney eğitimi başlatılmadı.

## Bütünlük ve çıktı dosyaları
77 kontrol geçti. Önceki veri, split, 01–04 notebook/rapor/config/CSV/PNG dosyaları SHA-256 ile aynı kaldı. Eğitim/validation sıra ve kimlikleri, A yeniden üretimi, yalnızca token_pattern değişimi ve tahmin CSV geri okuması doğrulandı. Test değerlendirilmedi.
Notebook: notebooks/05_tokenizasyon_kontrolu.ipynb. Deney ayarları/sürümler: tables/token_deney_ayarlari.csv. Büyük matris, model veya yedek kaydedilmedi.

## Ayrıntılı tablolar
- [token_orneklem.csv](tables/token_orneklem.csv)
- [token_sinif_agirliklari.csv](tables/token_sinif_agirliklari.csv)
- [token_gercek_metin_ornekleri.csv](tables/token_gercek_metin_ornekleri.csv)
- [token_temsil.csv](tables/token_temsil.csv)
- [token_matrisler.csv](tables/token_matrisler.csv)
- [token_model_calistirma.csv](tables/token_model_calistirma.csv)
- [token_uyarilar.csv](tables/token_uyarilar.csv)
- [token_sozluk_farki.csv](tables/token_sozluk_farki.csv)
- [token_A_karisiklik_ham.csv](tables/token_A_karisiklik_ham.csv)
- [token_A_karisiklik_satir_normalize.csv](tables/token_A_karisiklik_satir_normalize.csv)
- [token_B_karisiklik_ham.csv](tables/token_B_karisiklik_ham.csv)
- [token_B_karisiklik_satir_normalize.csv](tables/token_B_karisiklik_satir_normalize.csv)
- [token_metrikler.csv](tables/token_metrikler.csv)
- [token_sinif_metrikleri.csv](tables/token_sinif_metrikleri.csv)
- [token_validation_tahminleri.csv](tables/token_validation_tahminleri.csv)
- [token_A_tahmin_yeniden_uretim.csv](tables/token_A_tahmin_yeniden_uretim.csv)
- [token_A_metrik_yeniden_uretim.csv](tables/token_A_metrik_yeniden_uretim.csv)
- [token_metrik_farklari.csv](tables/token_metrik_farklari.csv)
- [token_sinif_farklari.csv](tables/token_sinif_farklari.csv)
- [token_tahmin_degisimleri.csv](tables/token_tahmin_degisimleri.csv)
- [token_ortam.csv](tables/token_ortam.csv)
- [token_kontroller.csv](tables/token_kontroller.csv)
- [token_sure_bellek.csv](tables/token_sure_bellek.csv)
- [token_korunan_sha256.csv](tables/token_korunan_sha256.csv)
- [token_deney_ayarlari.csv](tables/token_deney_ayarlari.csv)