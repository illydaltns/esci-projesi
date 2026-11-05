# Amazon ESCI Sorgu + Başlık Temel Model Pilotu
Bu rapor notebooks/03_baseline_pilot.ipynb tarafından gerçek sonuçlardan otomatik üretilir.

## Amaç ve kapsam
Yalnızca query ve product_title_clean kullanıldı. Pilot train: 92,928 eşleşme, 5,000 sorgu grubu; validation: 140,016 eşleşme, 7,489 grup. Ana train 1,253,047 satırdır. Test modelleme için okunmadı; test tahmini/metriği yoktur.
Sıralanmış train query_group değerlerinden RandomState(42) ile yerine koymadan 5.000 grup seçildi; bütün eşleşmeleri korundu. Etiket bazlı örnekleme/dengeleme yapılmadı. Bu sonuç tam train ile eğitilmiş nihai model sonucu değildir.

## Örneklem ve sınıflar
- E: pilot 64,712 (%69.64); ana train %69.69; fark -0.05 yüzde puan; validation 96,997.
- S: pilot 18,356 (%19.75); ana train %19.66; fark +0.09 yüzde puan; validation 27,859.
- C: pilot 2,007 (%2.16); ana train %2.08; fark +0.08 yüzde puan; validation 3,073.
- I: pilot 7,853 (%8.45); ana train %8.57; fark -0.12 yüzde puan; validation 12,087.
- pilot_train: boş sorgu 0, boş başlık 0; null yok.
- validation: boş sorgu 0, boş başlık 0; null yok.

## Sayısal temsil ve sınırları
TF-IDF sözlüğü 50,000 özellikten oluşur. Sözlük/IDF yalnızca 185,856 pilot eğitim belgesinden öğrenildi; her eşleşmede sorgu ve başlık ayrı belge sayıldı, tekrarlar korundu. Validation sadece transform edildi; sözlük/IDF değişmezliği doğrulandı.
Word unigram+bigram; max_features=50.000, min_df=2, sublinear_tf=True, float32, L2 norm; lowercase=True, strip_accents=None, stop_words=None. Token kalıbı (?u)\b\w\w+\b en az iki karakterli parçaları alır; noktalama ayırıcıdır. Kökleme yapılmaz. Bunlar pilot başlangıç ayarlarıdır.
- 'USB 3.0' → ["usb"].
- 'RTX 3060 12 GB' → ["rtx", "3060", "12", "gb"].
- 'X-123' → ["123"].
- '5 mm / 2.5 kg; >= 2' → ["mm", "kg"].
- 'ABO0229 IA1163 400-24039' → ["abo0229", "ia1163", "400", "24039"].
Q ve T sorgu/başlığı ayrı tutar; Q*T ortak terim ağırlığını, |Q-T| ayrışmayı gösterir. [Q,T,Q*T,|Q-T|] yatay CSR bloklarıdır. Bunlar tam anlamsal anlama sağlamaz; noktalama ve tek karakter ayrıntıları kaybolabilir. Kimlik, etiket veya split model metnine eklenmedi.
[TF-IDF davranışının resmî açıklaması](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html).

## Modeller ve validation sonuçları
DummyClassifier(strategy=most_frequent) ve SGDClassifier(loss=log_loss, penalty=l2, alpha=1e-5, max_iter=30, tol=1e-3, random_state=42, early_stopping=False, class_weight=None) kullanıldı. SGD n_jobs=1; sayısal kütüphane thread sınırı 4. Ayar taraması, sınıf ağırlığı veya eşik optimizasyonu yoktur. Etiket sırası E, S, C, I.
- dummy: Accuracy 0.6928; Macro-F1 0.2046; Complement Recall %0.00; C→E %100.00; E→C %0.00; Exact Recall %100.00.
- sgd: Accuracy 0.6816; Macro-F1 0.2797; Complement Recall %0.55; C→E %89.78; E→C %0.03; Exact Recall %94.53.
- dummy, E: precision=0.6928, recall=1.0000, F1=0.8185, destek=96,997, tahmin sayısı=140,016.
- dummy, S: precision=0.0000, recall=0.0000, F1=0.0000, destek=27,859, tahmin sayısı=0.
- dummy, C: precision=0.0000, recall=0.0000, F1=0.0000, destek=3,073, tahmin sayısı=0.
- dummy, I: precision=0.0000, recall=0.0000, F1=0.0000, destek=12,087, tahmin sayısı=0.
- sgd, E: precision=0.7132, recall=0.9453, F1=0.8130, destek=96,997, tahmin sayısı=128,555.
- sgd, S: precision=0.3082, recall=0.0926, F1=0.1424, destek=27,859, tahmin sayısı=8,368.
- sgd, C: precision=0.2429, recall=0.0055, F1=0.0108, destek=3,073, tahmin sayısı=70.
- sgd, I: precision=0.3811, recall=0.0953, F1=0.1525, destek=12,087, tahmin sayısı=3,023.
SGD–Dummy Macro-F1 farkı +0.0751; accuracy farkı -0.0111. Bunlar aynı validation üzerindeki tek pilotun betimleyici farklarıdır; istatistiksel üstünlük iddiası değildir.
SGD gerçek C satırı: E %89.78, S %7.74, C %0.55, I %1.92. Dummy Exact Recall %100.00, SGD %94.53. C→E azalması tek başına yeterli değildir; C→S/I yön değiştirmeleri ve Exact kayıpları birlikte incelenmelidir.
Tahmin edilmeyen sınıflarda precision ve sıfıra bölünen metrikler zero_division=0 ile sıfırdır. Destek ve tahmin sayıları ayrıca verilir.
SGD gerçekleşen eğitim turu: 15. Kaydedilen uyarı sayısı: 0.

![Dummy karışıklık matrisleri](figures/pilot_dummy_karisiklik.png)
![SGD karışıklık matrisleri](figures/pilot_sgd_karisiklik.png)
Ham ve gerçek sınıfa göre normalize matrisler CSV olarak da kaydedildi. C→E paydası gerçek C sayısı; E→C paydası gerçek E sayısıdır.

## Hata örnekleri ve yorum sınırı
- C_to_E: 2,759 kayıt; gösterilen 3. örnek var.
- E_to_C: 31 kayıt; gösterilen 3. örnek var.
- dogru_C: 17 kayıt; gösterilen 3. örnek var.
- S_to_E: 24,523 kayıt; gösterilen 3. örnek var.
- I_to_E: 9,584 kayıt; gösterilen 3. örnek var.
- C_to_E, example_id=216912: sorgu 'apple watch series 3'; başlık 'LEOMARON Compatible with Apple Watch Bands 40mm 38mm for Women Men, Breathable Silicone Sport Band for iWatch Series SE 6 5 4 3 2 1, Bue Gray'; gerçek C, tahmin E.
- C_to_E, example_id=1002805: sorgu 'high tech'; başlık 'iFixit Pro Tech Toolkit - Electronics, Smartphone, Computer & Tablet Repair Kit'; gerçek C, tahmin E.
- C_to_E, example_id=1978447: sorgu 'teens period kit'; başlık 'Hahan Cotton Teens Girls Period Underwear Leak Proof Start Period Kit Panties for Teen XS'; gerçek C, tahmin E.
- E_to_C, example_id=1753707: sorgu 's 100 motorcycle cleaner'; başlık 'S100 Motorcycle Wheel Cleaner'; gerçek E, tahmin C.
- E_to_C, example_id=1395834: sorgu 'motorcycle cap grendae'; başlık 'Krator Motorcycle Black Tire Wheel Grenade Valve Caps Compatible with Kawasaki KLX KX KL 110 125 140 250 300 450 650'; gerçek E, tahmin C.
- E_to_C, example_id=1452091: sorgu 'nintendo ds'; başlık 'DS Lite Charger Kit, AC Power Adapter Charger and Stylus Pen for Nintendo DS Lite Systems, Wall Travel Charger Power Cord Charging Cable 5.2V 450mA'; gerçek E, tahmin C.
- dogru_C, example_id=73313: sorgu '20 volt weed eater dewalt'; başlık "DeWalt OEM 90599025 25' Replacement String Trimmer Replacement Spool DCST920"; gerçek C, tahmin C.
- dogru_C, example_id=267932: sorgu 'backwash connector'; başlık 'Hayward SPX1091Z2 Hose Male Insert Adapter Replacement for Select Hayward Sand Filters (2 Pack)'; gerçek C, tahmin C.
- dogru_C, example_id=1248388: sorgu 'logitech mx master 3'; başlık 'Hermitshell Hard Travel Black Case for Logitech MX Master 3 Advanced Wireless Mouse-2.0 Upgrade Version No Shake'; gerçek C, tahmin C.
- S_to_E, example_id=1455868: sorgu 'no chew spray for dogs'; başlık 'Davis Dog and Cat Chlorhexidine Spray, 4 Percent, 8-Ounce'; gerçek S, tahmin E.
- S_to_E, example_id=358357: sorgu 'blissey pillow case'; başlık 'Silk Pillowcase for Hair and Skin, Lacette 25 Momme 100% 6A Soft Silk Pillow Case with Hidden Zipper, 600 Thread Count, A Side Silk, B Side Microfiber, 1PC (Standard 20x26, Champagne)'; gerçek S, tahmin E.
- S_to_E, example_id=1006264: sorgu 'hisense tv'; başlık 'SAMSUNG QN65Q60RAFXZA Flat 65" QLED 4K Q60 Series (2019) Ultra HD Smart TV with HDR and Alexa Compatibility'; gerçek S, tahmin E.
- I_to_E, example_id=902187: sorgu 'gifts for 7 year old boy'; başlık 'My Big Fat Zombie Goldfish Boxed Set: (My Big Fat Zombie Goldfish; The Seaquel; Fins of Fury)'; gerçek I, tahmin E.
- I_to_E, example_id=1706111: sorgu 'remington bore bright'; başlık 'Real Avid Bore Light, Magnetic, High Intensity LED Bore Illuminator with 5” Flexible Neck for Hands Free Operation and Illuminating Hard to See Areas, New & Improved'; gerçek I, tahmin E.
- I_to_E, example_id=573471: sorgu 'compressor wire terminal repair kit'; başlık 'Sopoby 250pcs Heat Shrink Wire Connectors Marine Electrical Terminals Kit Waterproof Automotive Ring Terminal Connectors Set with Case'; gerçek I, tahmin E.
Kelime örtüşmesi ürün türü/aksesuar ilişkisini tek başına çözmez. Eksik bağlam, eşanlamlar veya sözcüksel ezber olası açıklamalardır; örneklerden neden kesinleştirilemez. Model hatası yanlış etikete kanıt sayılmaz.

## Süre ve bellek
- veri_okuma_birlestirme: 7.15 saniye; RSS önce/sonra 197.9/931.9 MiB.
- tfidf_fit_pilot_train: 4.71 saniye; RSS önce/sonra 933.0/1013.3 MiB.
- tfidf_transform_pilot_train: 3.07 saniye; RSS önce/sonra 1013.3/1032.2 MiB.
- tfidf_transform_validation: 4.56 saniye; RSS önce/sonra 1032.2/1058.1 MiB.
- iliski_ozellikleri_train: 0.08 saniye; RSS önce/sonra 1058.1/1097.4 MiB.
- iliski_ozellikleri_validation: 0.10 saniye; RSS önce/sonra 1078.6/1126.7 MiB.
- dummy_egitim: 0.04 saniye; RSS önce/sonra 1101.2/1100.9 MiB.
- dummy_validation_tahmini: 0.00 saniye; RSS önce/sonra 1100.9/1100.9 MiB.
- sgd_egitim: 2.53 saniye; RSS önce/sonra 1100.9/1104.2 MiB.
- sgd_validation_tahmini: 0.03 saniye; RSS önce/sonra 1104.2/1104.2 MiB.
- son_butunluk_kontrolu: 4.57 saniye; RSS önce/sonra 589.9/682.1 MiB.
- train_Q: 92,928 × 50,000; nnz=553,242; CSR yaklaşık 4.58 MiB.
- train_T: 92,928 × 50,000; nnz=1,914,369; CSR yaklaşık 14.96 MiB.
- train_QxT: 92,928 × 50,000; nnz=219,479; CSR yaklaşık 2.03 MiB.
- train_abs_Q_T: 92,928 × 50,000; nnz=2,246,907; CSR yaklaşık 17.50 MiB.
- train_X: 92,928 × 200,000; nnz=4,933,997; CSR yaklaşık 38.00 MiB.
- validation_Q: 140,016 × 50,000; nnz=553,433; CSR yaklaşık 4.76 MiB.
- validation_T: 140,016 × 50,000; nnz=2,665,140; CSR yaklaşık 20.87 MiB.
- validation_QxT: 140,016 × 50,000; nnz=283,472; CSR yaklaşık 2.70 MiB.
- validation_abs_Q_T: 140,016 × 50,000; nnz=2,933,724; CSR yaklaşık 22.92 MiB.
- validation_X: 140,016 × 200,000; nnz=6,435,769; CSR yaklaşık 49.64 MiB.
İki son özellik matrisinin toplam CSR belleği 87.63 MiB. Aşama sınırlarında görülen en yüksek RSS 1126.7 MiB; bu gerçek tepe RAM değildir. Matris hesabı yalnızca data/indices/indptr dizileridir; metin, sözlük ve eğitim geçici nesneleri ayrıca bellek tüketir.
Ana train/pilot satır oranı 13.48. Yalnızca SGD fit süresini bu oranla çarpan kaba doğrusal senaryo 34.2 saniyedir; kesin süre değildir. Sözlük/nnz dağılımı, tur sayısı ve donanım yükü değişebilir; okuma/TF-IDF fit maliyeti bu çarpıma dahil değildir. Tam train eğitimine geçilmedi.

## Bütünlük ve tekrar üretilebilirlik
48 kontrol geçti. Many-to-one birleşimde kayıp/çoğalma veya eşleşmeyen ürün yok. Pilot/validation grupları ayrık; sorgu/başlık null değil. Tahmin CSV sayısı doğrulandı. Önceki veri, EDA ve hazırlama hashleri aynı; train/validation atamaları ayrıca tekrar okunup doğrulandı. Test kayıtlarında tahmin/değerlendirme yapılmadı.
reports/pilot_config.json örneklem, veri SHA-256, TF-IDF/özellik/model ayarları ve sürümleri içerir. Model veya büyük matris dosyası kaydedilmedi. pilot_secilen_ornekler.csv ve pilot_secilen_gruplar.csv seçimi tekrar kurmaya olanak verir.

## Sonraki aşama önerisi
Önce sınıf bazlı hata yönlerini ve sözcüksel temsil sınırlarını değerlendirin. Dört alan deneyi veya tam train eğitimi için sabit karşılaştırma protokolü ve maliyet kararı verin. Tek seed/örneklem belirsizliği ölçmez; yayın katkısı veya genellenebilir üstünlük iddiası çıkarılmamalıdır. Testi bu sonuçlara göre açmayın.

## Ayrıntılı tablolar
- [pilot_orneklem_ozeti.csv](tables/pilot_orneklem_ozeti.csv)
- [pilot_secilen_ornekler.csv](tables/pilot_secilen_ornekler.csv)
- [pilot_secilen_gruplar.csv](tables/pilot_secilen_gruplar.csv)
- [pilot_sinif_dagilimi.csv](tables/pilot_sinif_dagilimi.csv)
- [pilot_token_ornekleri.csv](tables/pilot_token_ornekleri.csv)
- [pilot_matrisler.csv](tables/pilot_matrisler.csv)
- [pilot_uyarilar.csv](tables/pilot_uyarilar.csv)
- [pilot_dummy_karisiklik_ham.csv](tables/pilot_dummy_karisiklik_ham.csv)
- [pilot_dummy_karisiklik_satir_normalize.csv](tables/pilot_dummy_karisiklik_satir_normalize.csv)
- [pilot_sgd_karisiklik_ham.csv](tables/pilot_sgd_karisiklik_ham.csv)
- [pilot_sgd_karisiklik_satir_normalize.csv](tables/pilot_sgd_karisiklik_satir_normalize.csv)
- [pilot_metrikler.csv](tables/pilot_metrikler.csv)
- [pilot_sinif_metrikleri.csv](tables/pilot_sinif_metrikleri.csv)
- [pilot_validation_tahminleri.csv](tables/pilot_validation_tahminleri.csv)
- [pilot_hata_turleri.csv](tables/pilot_hata_turleri.csv)
- [pilot_hata_ornekleri.csv](tables/pilot_hata_ornekleri.csv)
- [pilot_kontroller.csv](tables/pilot_kontroller.csv)
- [pilot_sure_bellek.csv](tables/pilot_sure_bellek.csv)
- [pilot_girdi_sha256.csv](tables/pilot_girdi_sha256.csv)