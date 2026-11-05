# Amazon ESCI Sınıf Ağırlığı Karşılaştırması
Bu rapor 04_sinif_agirligi_karsilastirma.ipynb tarafından hesaplanan sonuçlardan üretilir.

## Ne yaptık ve neden?
Kayıtlı 5,000 eğitim grubunun 92,928 eşleşmesi ve mevcut validation’ın 140,016 eşleşmesi aynen kullanıldı. Yeni örneklem/split oluşturulmadı. Yalnızca sorgu ve temiz başlık, önceki TF-IDF ve [Q,T,Q*T,|Q-T|] CSR float32 özellikleri kullanıldı. Her iki model aynı matris nesnelerini, satır sırasını ve etiket dizilerini aldı.
Araştırma sorusu: Sınıf ağırlığı Complement başarısı ve C→E hatasını değiştirirken Exact ve diğer sınıflar nasıl etkileniyor? Düşük başarının yalnızca sınıf dengesizliğinden kaynaklandığı varsayılmaz.

## Önceki pilotun yeniden üretimi
Sözlük hash eşleşmesi: True; IDF hash eşleşmesi: True. Önceki tahminlerle example_id üzerinden karşılaştırmada fark: 0. Önceki metriklerle tolerans 1e-12 içinde uyum: True. Tam yeniden üretim: True.
Ortam sürümlerinin tamamı öncekiyle aynı: True. Eğitim doğal Parquet sırasıyla korunmuştur; CSV’nin sıralanmış example_id listesi eğitim sırası olarak kullanılmamıştır. Validation kimlik, grup, gerçek etiket ve sırası önceki CSV ile birebir denetlenmiştir.
- accuracy: önceki 0.68161496; yeniden none 0.68161496; fark +0.00000000.
- macro_f1: önceki 0.27967455; yeniden none 0.27967455; fark +0.00000000.
- complement_recall: önceki 0.00553205; yeniden none 0.00553205; fark +0.00000000.
- c_to_e: önceki 0.89781972; yeniden none 0.89781972; fark +0.00000000.
- c_to_s: önceki 0.07744875; yeniden none 0.07744875; fark +0.00000000.
- c_to_i: önceki 0.01919948; yeniden none 0.01919948; fark +0.00000000.
- e_to_c: önceki 0.00031960; yeniden none 0.00031960; fark +0.00000000.
- exact_recall: önceki 0.94527666; yeniden none 0.94527666; fark +0.00000000.

## Tek değişken: sınıf ağırlığı
Önceki SGD parametreleri aynen alındı: log_loss, l2, alpha=1e-5, max_iter=30, tol=1e-3, random_state=42, early_stopping=False, class_weight None/balanced. Bütün diğer parametrelerin eşitliği doğrulandı; n_jobs ve sayısal thread sınırı da önceki config ile aynı.
Balanced formülü: n_samples / (n_classes × sınıfın pilot eğitim sayısı). Yalnızca eğitim etiketleri kullanıldı. Kayıtlar çoğaltılmadı veya azaltılmadı; bu ağırlıklar eğitimdeki hata maliyetini değiştirir.
- E: eğitim sayısı 64,712; None ağırlığı 1.0; balanced ağırlığı 0.359006.
- S: eğitim sayısı 18,356; None ağırlığı 1.0; balanced ağırlığı 1.265635.
- C: eğitim sayısı 2,007; None ağırlığı 1.0; balanced ağırlığı 11.575486.
- I: eğitim sayısı 7,853; None ağırlığı 1.0; balanced ağırlığı 2.958360.

## Aynı validation üzerindeki sonuçlar
Etiket sırası E, S, C, I. Accuracy ve Macro-F1 tüm validation üzerinden; C→E/S/I gerçek C sayısı üzerinden, E→C gerçek E sayısı üzerinden hesaplanır. Recall paydası gerçek sınıf sayısı; precision paydası o sınıfa tahmin edilen sayıdır. Zero_division=0 kullanılır.
- none: Accuracy %68.16; Macro-F1 0.2797; C Precision %24.29; C Recall %0.55; C→E %89.78; C→S %7.74; C→I %1.92; E→C %0.03; Exact Recall %94.53.
- balanced: Accuracy %64.54; Macro-F1 0.3270; C Precision %13.36; C Recall %7.35; C→E %74.45; C→S %11.78; C→I %6.41; E→C %1.05; Exact Recall %86.08.
Macro-F1 balanced−none farkı +0.0473. Yüzdelik oran farkları aşağıda yüzde puandır; göreli yüzde değişimi değildir.
- Accuracy: -3.62 yüzde puan.
- Complement Precision: -10.93 yüzde puan.
- Complement Recall: +6.80 yüzde puan.
- C→E: -15.33 yüzde puan.
- C→S: +4.04 yüzde puan.
- C→I: +4.49 yüzde puan.
- E→C: +1.02 yüzde puan.
- Exact Recall: -8.45 yüzde puan.
- none, E: precision %71.32, recall %94.53, F1 0.8130, destek 96,997, tahmin sayısı 128,555.
- none, S: precision %30.82, recall %9.26, F1 0.1424, destek 27,859, tahmin sayısı 8,368.
- none, C: precision %24.29, recall %0.55, F1 0.0108, destek 3,073, tahmin sayısı 70.
- none, I: precision %38.11, recall %9.53, F1 0.1525, destek 12,087, tahmin sayısı 3,023.
- balanced, E: precision %72.81, recall %86.08, F1 0.7889, destek 96,997, tahmin sayısı 114,682.
- balanced, S: precision %29.00, recall %15.64, F1 0.2032, destek 27,859, tahmin sayısı 15,023.
- balanced, C: precision %13.36, recall %7.35, F1 0.0949, destek 3,073, tahmin sayısı 1,692.
- balanced, I: precision %26.56, recall %18.94, F1 0.2211, destek 12,087, tahmin sayısı 8,619.
- E Recall farkı: -8.45 yüzde puan.
- S Recall farkı: +6.38 yüzde puan.
- C Recall farkı: +6.80 yüzde puan.
- I Recall farkı: +9.41 yüzde puan.

![Ağırlıksız matrisler](figures/weight_none_karisiklik.png)
![Balanced matrisler](figures/weight_balanced_karisiklik.png)
Ham ve gerçek sınıfa göre satır normalize matrisler CSV olarak da kaydedildi.

## Tahmin değişimleri ve gerçek örnekler
Genel düzelme/bozulma ile C alt grupları kesişebilir; bu beş sayı birbirini dışlayan kategorilerin toplamı değildir.
- yanlisken_dogru: 3,375 kayıt (tüm validation’ın %2.41 bölümü); gösterilen 3; örnek var.
- dogruyken_yanlis: 8,446 kayıt (tüm validation’ın %6.03 bölümü); gösterilen 3; örnek var.
- C_E_iken_dogru_C: 179 kayıt (tüm validation’ın %0.13 bölümü); gösterilen 3; örnek var.
- C_E_iken_baska_yanlis: 292 kayıt (tüm validation’ın %0.21 bölümü); gösterilen 3; örnek var.
- E_iken_yeni_C_tahmini: 985 kayıt (tüm validation’ın %0.70 bölümü); gösterilen 3; örnek var.
- yanlisken_dogru, example_id=2154521: sorgu 'weber summit s-470 grill'; başlık 'Weber 61015001 Genesis II E-315 3-Burner Liquid Propane Grill, Black'; gerçek S; none → balanced E → S.
- yanlisken_dogru, example_id=472764: sorgu 'care bear onesies for baby'; başlık 'Gerber Baby Girls 2-Pack Blanket Sleeper-Closeout, Pink/Blue Owl, 6-9 Months'; gerçek S; none → balanced E → S.
- yanlisken_dogru, example_id=2061271: sorgu 'tub mat without suction cups'; başlık 'WOOPOWER Bath Tub Mat, Houseen with Non Slip Suction Cup PVC Cushion Smooth Floor Drain Holes Machine Washable Feet Massage Shower for Home Spa Hotel Bathroom Toilet'; gerçek I; none → balanced E → I.
- dogruyken_yanlis, example_id=40965: sorgu '100% human wigs 12 in without the bang'; başlık 'Human Hair Wigs With Bangs Wigs Brazilian Virgin Body Wave Human Hair Wigs For Black Women Short Wavy Bob Wigs With Bangs Natural Black Color (12 Inch)'; gerçek S; none → balanced S → I.
- dogruyken_yanlis, example_id=698875: sorgu "don't look back you're not going that way"; başlık "Qinqingo Oblong Rectangle Arrow Decorative Throw Pillow Case Don't Look Back You're Not Going That Way Cotton Linen Cushion Cases for Couch Bed Sofa Bohemia Style 12x20 Inch"; gerçek E; none → balanced E → S.
- dogruyken_yanlis, example_id=990545: sorgu 'heat pump systems'; başlık 'DAIKIN 12,000 BTU 17 SEER Wall-Mounted Ductless Mini-Split A/C Heat Pump System Maxwell 15-ft Installation Kit (230V)'; gerçek E; none → balanced E → S.
- C_E_iken_dogru_C, example_id=1261546: sorgu 'lowrance hook2 4 gps'; başlık 'Lowrance Hook2 5 Cover'; gerçek C; none → balanced E → C.
- C_E_iken_dogru_C, example_id=213138: sorgu 'apple headphones'; başlık 'Phone Headphone Adapter, 3.5 mm Headphone Adapter Jack Converter/Audio Cable Compatible for phone'; gerçek C; none → balanced E → C.
- C_E_iken_dogru_C, example_id=1124833: sorgu 'kamado big joe iii'; başlık 'KAMaster 3 in 1 Cast Iron Cap for Kamado Joe Classic and Big Joe Grills Vented Chimney Cap Top Must-Have Kamado Joe Accessories Replacement with Daisy Wheel and Rain Cap'; gerçek C; none → balanced E → C.
- C_E_iken_baska_yanlis, example_id=461439: sorgu 'canon rebel t7i body'; başlık 'Canon EOS Rebel T7i DSLR Camera with 18-55mm Lens (USA Model) (1894C002) with 32GB Memory Card, Premium Soft Case, and More - Starter Bundle'; gerçek C; none → balanced E → S.
- C_E_iken_baska_yanlis, example_id=1881737: sorgu 'sophia the first costume for girls'; başlık "Cinderella Baby Girls Soft Crystal Plastic Shoes Children's Princess Shoes(Toddler/Little Kid) Purple"; gerçek C; none → balanced E → I.
- C_E_iken_baska_yanlis, example_id=194901: sorgu 'american crew shampoo and conditioner for men'; başlık 'AMERICAN CREW Crew Fortifying Shampoo, 3.3 Fl Oz'; gerçek C; none → balanced E → S.
- E_iken_yeni_C_tahmini, example_id=1375571: sorgu 'mizani hair products shampoo and conditioner'; başlık 'MIZANI Coconut Souffle Light Moisturizing Hairdress, 8 Oz'; gerçek E; none → balanced S → C.
- E_iken_yeni_C_tahmini, example_id=895840: sorgu 'genuine mercedes benz accessories'; başlık 'Gaocar Auto Parts Car Key case for Mercedes-Benz,Genuine Leather Car Smart Key Chain Keychain Holder Metal Hook and Keyring Zipper Bag for Remote Key Fob - Black (for Mercedes-Benz)'; gerçek E; none → balanced E → C.
- E_iken_yeni_C_tahmini, example_id=1606532: sorgu 'polaris backup valve'; başlık 'G53 Mechanism for Compatible with Polaris 180, 280, 380 Backup Valve Replacement G52 Backup Valve Pool Cleaner Replacement Part'; gerçek E; none → balanced E → C.
Örnekler önce example_id ile sıralanıp random_state=42 ile seçildi. Ağırlıkların karar sınırını değiştirmesi, sözcüksel örtüşme veya ürün/aksesuar bağlamı olası açıklamalar olabilir; bu örnekler kesin neden ya da yanlış etiket kanıtı değildir.

## Kazanımlar, maliyetler ve yorum sınırı
Complement Recall değişimi +6.80 yüzde puan; Precision değişimi -10.93 yüzde puan. Exact Recall değişimi -8.45 yüzde puan, Accuracy değişimi -3.62 yüzde puan; Macro-F1 farkı +0.0473. Bunlar birlikte değerlendirilmelidir.
Balanced gerçek C satırında C→S %11.78, C→I %6.41; bunlar doğru Complement kazanımı değildir. C→E düşüşü tek başına balanced modeli daha iyi ilan etmeye yetmez. Precision düşüşü yeni yanlış C tahminleriyle, Exact kaybı ise E satırının tamamıyla birlikte okunmalıdır.
Nihai model veya ağırlık politikası seçilmedi. Tek örneklem/tek seed istatistiksel üstünlük veya genel neden kanıtı değildir. Ağırlıklandırma etkisi bu sabit temsil ve durdurma kuralı altında ölçülmüştür; dengesizliği diğer temsil yetersizliklerinden kesin ayırmaz.

## Süre, iterasyon ve uyarılar
- veri_okuma_birlestirme: 8.860 saniye; aşama sınırı RSS 198.0 → 877.0 MiB (gerçek tepe RAM değildir).
- tfidf_fit_pilot_train: 4.765 saniye; aşama sınırı RSS 879.9 → 978.6 MiB (gerçek tepe RAM değildir).
- tfidf_transform_pilot_train: 3.449 saniye; aşama sınırı RSS 979.0 → 998.0 MiB (gerçek tepe RAM değildir).
- tfidf_transform_validation: 5.239 saniye; aşama sınırı RSS 998.0 → 1023.8 MiB (gerçek tepe RAM değildir).
- iliski_ozellikleri_train: 0.075 saniye; aşama sınırı RSS 1023.8 → 1062.7 MiB (gerçek tepe RAM değildir).
- iliski_ozellikleri_validation: 0.097 saniye; aşama sınırı RSS 1043.8 → 1092.9 MiB (gerçek tepe RAM değildir).
- none_egitim: 2.407 saniye; aşama sınırı RSS 760.5 → 762.7 MiB (gerçek tepe RAM değildir).
- none_validation_tahmini: 0.033 saniye; aşama sınırı RSS 762.7 → 762.7 MiB (gerçek tepe RAM değildir).
- balanced_egitim: 2.614 saniye; aşama sınırı RSS 763.4 → 766.6 MiB (gerçek tepe RAM değildir).
- balanced_validation_tahmini: 0.034 saniye; aşama sınırı RSS 766.6 → 766.6 MiB (gerçek tepe RAM değildir).
- son_butunluk_kontrolu: 4.276 saniye; aşama sınırı RSS 551.8 → 654.6 MiB (gerçek tepe RAM değildir).
- none: gerçekleşen tur 15; uyarı sayısı 0.
- balanced: gerçekleşen tur 15; uyarı sayısı 0.

## Kontroller ve dosyalar
62 bütünlük kontrolü geçti. Aynı kayıtlı örnekler, tam validation, tek TF-IDF fit, ortak sözlük/IDF ve aynı seyrek matrisler doğrulandı. Model farkı yalnızca class_weight. Ağırlıklar yalnızca pilot train etiketlerinden hesaplandı. Kimlik/sıra/sayı ve matris toplamları doğru. Önceki veri, notebook, rapor, pilot CSV/PNG/config dosyalarının SHA-256 değerleri değişmedi; split atamaları ayrıca tekrar okundu. Test değerlendirilmedi.
Notebook: notebooks/04_sinif_agirligi_karsilastirma.ipynb; config: reports/weight_config.json. Büyük matris veya model dosyası kaydedilmedi.

## Sonraki tek kontrollü deney önerisi
Aynı örneklem, TF-IDF, özellikler ve diğer ayarları koruyarak yalnızca SGD random_state değerini önceden belirlenen 43 yapıp None/balanced karşılaştırmasını tekrarlamak; gözlenen ödünleşmenin optimizasyon seed’ine duyarlılığını sınamak. Burada bu ek eğitim başlatılmadı; marka deneyi, tokenizasyon değişikliği ve tam eğitim yapılmadı.

## Ayrıntılı tablolar
- [weight_orneklem.csv](tables/weight_orneklem.csv)
- [weight_temsil_yeniden_uretim.csv](tables/weight_temsil_yeniden_uretim.csv)
- [weight_matrisler.csv](tables/weight_matrisler.csv)
- [weight_sinif_agirliklari.csv](tables/weight_sinif_agirliklari.csv)
- [weight_model_calistirma.csv](tables/weight_model_calistirma.csv)
- [weight_uyarilar.csv](tables/weight_uyarilar.csv)
- [weight_none_karisiklik_ham.csv](tables/weight_none_karisiklik_ham.csv)
- [weight_none_karisiklik_satir_normalize.csv](tables/weight_none_karisiklik_satir_normalize.csv)
- [weight_balanced_karisiklik_ham.csv](tables/weight_balanced_karisiklik_ham.csv)
- [weight_balanced_karisiklik_satir_normalize.csv](tables/weight_balanced_karisiklik_satir_normalize.csv)
- [weight_metrikler.csv](tables/weight_metrikler.csv)
- [weight_sinif_metrikleri.csv](tables/weight_sinif_metrikleri.csv)
- [weight_validation_tahminleri.csv](tables/weight_validation_tahminleri.csv)
- [weight_tahmin_yeniden_uretim.csv](tables/weight_tahmin_yeniden_uretim.csv)
- [weight_onceki_tahmin_farklari.csv](tables/weight_onceki_tahmin_farklari.csv)
- [weight_metrik_yeniden_uretim.csv](tables/weight_metrik_yeniden_uretim.csv)
- [weight_metrik_farklari.csv](tables/weight_metrik_farklari.csv)
- [weight_sinif_farklari.csv](tables/weight_sinif_farklari.csv)
- [weight_tahmin_degisimleri.csv](tables/weight_tahmin_degisimleri.csv)
- [weight_degisim_ornekleri.csv](tables/weight_degisim_ornekleri.csv)
- [weight_tum_tahmin_gecisleri.csv](tables/weight_tum_tahmin_gecisleri.csv)
- [weight_ortam_karsilastirma.csv](tables/weight_ortam_karsilastirma.csv)
- [weight_kontroller.csv](tables/weight_kontroller.csv)
- [weight_sure_bellek.csv](tables/weight_sure_bellek.csv)
- [weight_korunan_sha256.csv](tables/weight_korunan_sha256.csv)