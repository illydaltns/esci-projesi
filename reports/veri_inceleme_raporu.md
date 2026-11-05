# Amazon ESCI Veri İnceleme ve Keşif Raporu
Bu rapor `notebooks/01_veri_inceleme.ipynb` notebook'u tarafından otomatik olarak üretilmiştir. Elle düzenlemeyiniz.

## 1. Amaç ve Kapsam
Bu çalışma, Amazon ESCI (Shopping Queries Dataset) veri kümesinde dört sınıflı (Exact, Substitute, Complement, Irrelevant) sorgu–ürün ilişkilerini inceleyen veri keşfi ve araştırma tasarımı hazırlığı aşamasıdır. Henüz model eğitimi yapılmamıştır.
Ayrıntılı inceleme ABD (US) pazarında yapılmıştır. Ham veriler ve resmi test bölünmesi korunmuştur.

## 2. Veri Yapısı
Veri dosyaları: shopping_queries_dataset_examples.parquet: 2,621,288 satır, 48.91 MB; shopping_queries_dataset_products.parquet: 1,814,924 satır, 1057.49 MB.
ABD pazarında 1,818,825 eşleşme satırı (toplamın %69.39) ve 1,215,854 katalog ürünü bulunmaktadır. large_version=1 eşleşme sayısı: 1,818,825.

### Dosyalar ve Fiziksel Şema
| dosya | boyut_mb | satir_sayisi | sutun_sayisi |
| --- | --- | --- | --- |
| shopping_queries_dataset_examples.parquet | 48.91 | 2621288 | 10 |
| shopping_queries_dataset_products.parquet | 1057.49 | 1814924 | 7 |

[Tam Dosyalar Tablosu](tables/dosyalar.csv)

| product_locale | eslesme_satiri | yuzde |
| --- | --- | --- |
| es | 356410 | 13.60 |
| jp | 446053 | 17.02 |
| us | 1818825 | 69.39 |

[Tam Pazar Tablosu](tables/pazar_eslesme.csv)


## 3. Temel Bulgular
- **Sınıf Dağılımı (ABD Genel):** Exact %68.59 (1,247,558), Substitute %20.31 (369,313), Irrelevant %8.90 (161,905), Complement %2.20 (40,049).
- **İlişki Yoğunluğu:** Sorgu başına düşen ürün medyanı 16, ortalaması 18.68, %95 persentili 40'tir. En çok ürün içeren sorgu 'tv' sorgusudur (198 benzersiz ürün).
- **Resmî 40 Sınırı Gözlemi:** Dokümantasyonda 'up to 40 products' ifadesi yer almaktadır; yerel veride medyan 16, %95 persentil 40, maksimum 198'dir. 40 sınırının aşılma nedeni mevcut dokümantasyonda kesinleştirilmediği için bir gözlem olarak kaydedilmiştir.

![Sınıf Dağılımı](figures/siniflar.png)

| split | etiket | sayi | yuzde | payda |
| --- | --- | --- | --- | --- |
| genel | E | 1247558 | 68.59 | 1818825 |
| genel | S | 369313 | 20.31 | 1818825 |
| genel | I | 161905 | 8.90 | 1818825 |
| genel | C | 40049 | 2.20 | 1818825 |
| train | E | 970210 | 69.65 | 1393063 |
| train | S | 274259 | 19.69 | 1393063 |
| train | I | 119467 | 8.58 | 1393063 |
| train | C | 29127 | 2.09 | 1393063 |
| test | E | 277348 | 65.14 | 425762 |
| test | S | 95054 | 22.33 | 425762 |
| test | I | 42438 | 9.97 | 425762 |
| test | C | 10922 | 2.57 | 425762 |

[Tam Sınıflar CSV](tables/siniflar.csv)

| count | mean | std | min | 50% | 90% | 95% | 99% | max | olcum |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 97345.00 | 18.68 | 7.98 | 8.00 | 16.00 | 32.00 | 40.00 | 42.56 | 198.00 | sorgu_basina_urun |
| 1215851.00 | 1.50 | 1.68 | 1.00 | 1.00 | 2.00 | 4.00 | 8.00 | 120.00 | urun_basina_sorgu |

[Tam İlişki Yoğunluğu CSV](tables/iliski_yogunlugu.csv)


## 4. Veri Kalitesi ve Birleştirme
- **Kimlik Bütünlüğü:** example_id tekrar fazlası 0; ID çifti tekrar fazlası 0; metin çifti tekrar fazlası 0; çelişkili etiket grubu 0.
- **Çoklu Pazar Ürünleri:** product_locale.nunique() > 1 koşulunu sağlayan benzersiz product_id sayısı 11,567'dir. İlk kayıt dışındaki tekrar fazlası satır sayısı ise 12,152'dir (duplicated().sum()). Bu iki ölçü ayrı tutulmalı; product_id + product_locale ikili anahtarı zorunludur.
- **Left Join:** 1,818,825 -> 1,818,825 satır. Eşleşmeyen kayıt 0. Katalogdaki 1,215,854 üründen 3 tanesi eşleşmelerde geçmemektedir; nedeni mevcut verilerden belirlenememektedir.

| kontrol | deger | aciklama |
| --- | --- | --- |
| global_urun_sayisi | 1814924 | Global ürün katalog satırı |
| global_benzersiz_product_id | 1802772 | Global benzersiz product_id |
| birden_fazla_pazarda_gecen_benzersiz_product_id | 11567 | product_locale.nunique() > 1 olan benzersiz product_id sayısı |
| pazarlar_arasi_tekrar_fazlasi_satir | 12152 | duplicated("product_id").sum() ilk kayıt dışındaki tekrar fazlası satır sayısı |
| tum_example_id_tekrari | 0 | example_id tekrar fazlası |
| us_id_cift_tekrari | 0 | US query_id + product_id + locale çift tekrarı |
| us_metin_cift_tekrari | 0 | US query_metin + product_id çift tekrarı |
| us_celiskili_etiket_grubu | 0 | Aynı çifte farklı etiket atanmış grup sayısı |

[Tam Veri Bütünlüğü CSV](tables/veri_butunlugu.csv)

| kontrol | sayi |
| --- | --- |
| join_oncesi_eslesme_satiri | 1818825 |
| join_sonrasi_eslesme_satiri | 1818825 |
| katalogda_bulunamayan_eslesme | 0 |
| us_katalog_toplam_urun | 1215854 |
| eslesmelerde_kullanilan_urun | 1215851 |
| eslesmelerde_hic_gecmeyen_katalog_urunu | 3 |

[Tam Join Doğrulama CSV](tables/join_dogrulama.csv)


## 5. Eksik Alanlar ve Seçilim Etkisi
- **Alan Eksikliği (eşleşme düzeyi):** product_title: %0.00; product_brand: %4.59; product_description: %50.29; product_bullet_point: %11.77.
- **Complement Sınıfı:** Complement örneklerinde açıklama %45.31 eksiktir; buna karşılık özellikler (%90.84) ve marka (%97.41) çok daha yüksek oranda mevcuttur.
- **Tam Alanlı Alt Küme:** Dört alanı da dolu olan eşleşmeler kümenin %46.21'sidir (840,454 eşleşme).
- **Seçilim Yanlılığı (Selection Bias):** Tam alanlı seçim yapıldığında Exact payı %68.59'den %71.08'ye yükselmekte (+2.49 yüzde puan), Substitute ve Irrelevant düşmektedir.
- **Alanların Bulunabilirliği:** Daha sık mevcut olmak daha fazla tahmin faydası göstermek değildir; fayda kontrollü deneylerle ölçülmelidir.
- **Metodolojik Karar:** Ana deneyler tüm veri üzerinde eksikler boş bırakılarak yürütülmelidir; tam alanlı küme ile ana kümenin puanları doğrudan karşılaştırılamaz.

![Eksiklik Grafiği](figures/eksiklik.png)

| alan | eksik_sayi | payda | eksik_yuzde | mevcut_yuzde |
| --- | --- | --- | --- | --- |
| product_title | 0 | 1818825 | 0.00 | 100.00 |
| product_brand | 83450 | 1818825 | 4.59 | 95.41 |
| product_description | 914775 | 1818825 | 50.29 | 49.71 |
| product_bullet_point | 214083 | 1818825 | 11.77 | 88.23 |

[Tam Eşleşme Eksiklik CSV](tables/eslesme_duzeyi_eksiklik.csv)

| split | etiket | ana_sayi | ana_yuzde | tam_alanli_sayi | tam_alanli_yuzde | yuzde_puan_farki |
| --- | --- | --- | --- | --- | --- | --- |
| genel | E | 1247558 | 68.59 | 597431 | 71.08 | 2.49 |
| genel | S | 369313 | 20.31 | 158738 | 18.89 | -1.42 |
| genel | I | 161905 | 8.90 | 63553 | 7.56 | -1.34 |
| genel | C | 40049 | 2.20 | 20732 | 2.47 | 0.26 |
| train | E | 970210 | 69.65 | 464395 | 72.17 | 2.53 |
| train | S | 274259 | 19.69 | 117363 | 18.24 | -1.45 |
| train | I | 119467 | 8.58 | 46651 | 7.25 | -1.33 |
| train | C | 29127 | 2.09 | 15025 | 2.34 | 0.24 |
| test | E | 277348 | 65.14 | 133036 | 67.52 | 2.38 |
| test | S | 95054 | 22.33 | 41375 | 21.00 | -1.33 |
| test | I | 42438 | 9.97 | 16902 | 8.58 | -1.39 |
| test | C | 10922 | 2.57 | 5707 | 2.90 | 0.33 |

[Tam Alanlı Karşılaştırma CSV](tables/tam_alanli_karsilastirma.csv)


## 6. Metin Uzunluğu ve İçerik Kalitesi
- **Dolu Metin Uzunlukları:** product_description: katalog medyanı 744, eşleşme medyanı 788 karakter; product_bullet_point: katalog medyanı 572, eşleşme medyanı 628 karakter. Bu dağılım farkı tek başına içerik kalitesi veya nedensellik göstermez.
- **HTML Kalıntıları:** Açıklaması dolu olan ürünlerin %55.81'si (360,589 ürün) HTML etiket kalıntıları içermektedir.
- **Marka-Başlık Uyumu:** Markanın başlıkta yer alma oranı alt dize kuralıyla %71.62 (818,985 ürün), sözcük sınırı kuralıyla %71.10'dir (813,073 ürün). İki kural 5,916 üründe ayrışır; bunların 608 tanesi kısa markalıdır. Farkın tamamı kısa markalara bağlanamaz; marka adlarındaki noktalama işaretleri (Co., Inc., Ltd.) ve kelime içi alt dize mekanizmaları birlikte etkilidir. Sözcük sınırı kuralı da kusursuz gerçek eşleşme ölçüsü değildir; noktalama, marka yazım varyantları ve casefold / re.IGNORECASE farkları sonucu etkileyebilir.
- **Metin Tekrarları:** Açıklamalarda tekrarlanan farklı grup sayısı 47,347'dir (farklı metinlerin %8.74'si). Bu gruplara ait toplam ürün sayısı 151,771'dir (dolu açıklamaların %23.49'si). İlk kayıt dışındaki tekrar fazlası satır sayısı ise 104,424'dir (dolu açıklamaların %16.16'si). Tekrarların nedeni belgelenmediği için gözlem olarak sunulmuştur.

| alan | seviye | bolum | olcum | n | medyan | p90 | p95 | p99 | maksimum |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product_title | urun_duzeyi | katalog | karakter | 1215854 | 96.00 | 186.00 | 195.00 | 200.00 | 400 |
| product_title | urun_duzeyi | katalog | basit_kelime | 1215854 | 15.00 | 29.00 | 31.00 | 35.00 | 104 |
| product_brand | urun_duzeyi | katalog | karakter | 1143519 | 8.00 | 17.00 | 20.00 | 31.00 | 100 |
| product_brand | urun_duzeyi | katalog | basit_kelime | 1143519 | 1.00 | 3.00 | 3.00 | 5.00 | 19 |
| product_description | urun_duzeyi | katalog | karakter | 646059 | 744.00 | 1749.00 | 1907.00 | 1996.00 | 5545 |
| product_description | urun_duzeyi | katalog | basit_kelime | 646059 | 112.00 | 266.00 | 294.00 | 332.00 | 859 |
| product_bullet_point | urun_duzeyi | katalog | karakter | 1037078 | 572.00 | 1365.00 | 1619.00 | 2135.23 | 2503 |
| product_bullet_point | urun_duzeyi | katalog | basit_kelime | 1037078 | 91.00 | 223.00 | 265.00 | 347.00 | 512 |
| product_title | eslesme_duzeyi | genel | karakter | 1818825 | 102.00 | 189.00 | 196.00 | 200.00 | 400 |
| product_title | eslesme_duzeyi | genel | basit_kelime | 1818825 | 16.00 | 29.00 | 32.00 | 36.00 | 104 |
| product_title | eslesme_duzeyi | train | karakter | 1393063 | 102.00 | 189.00 | 196.00 | 200.00 | 400 |
| product_title | eslesme_duzeyi | train | basit_kelime | 1393063 | 16.00 | 29.00 | 32.00 | 36.00 | 104 |
| product_brand | eslesme_duzeyi | genel | karakter | 1735375 | 8.00 | 17.00 | 20.00 | 30.00 | 100 |
| product_brand | eslesme_duzeyi | genel | basit_kelime | 1735375 | 1.00 | 3.00 | 3.00 | 5.00 | 19 |
| product_brand | eslesme_duzeyi | train | karakter | 1329582 | 8.00 | 17.00 | 20.00 | 30.00 | 100 |

*(Tablo ilk 15 satırı göstermektedir. Tamamı CSV dosyasındadır.)*

[Tam Metin Uzunlukları CSV](tables/metin_uzunluklari.csv)

| alan | dolu_metin | etiket_isaretli_sayi | etiket_isaretli_yuzde | entity_isaretli_sayi | entity_isaretli_yuzde |
| --- | --- | --- | --- | --- | --- |
| product_title | 1215854 | 18 | 0.00 | 185 | 0.02 |
| product_brand | 1143519 | 1 | 0.00 | 73 | 0.01 |
| product_description | 646059 | 360589 | 55.81 | 3862 | 0.60 |
| product_bullet_point | 1037078 | 4101 | 0.40 | 6413 | 0.62 |

[Tam HTML Analizi CSV](tables/html_analizi.csv)

| alan | toplam_dolu_urun | farkli_metin_sayisi | tekrarlanan_farkli_metin_grubu | grup_orani_yuzde | tekrar_fazlasi_satir | tekrar_fazlasi_orani_yuzde | tekrarlanan_gruplardaki_toplam_urun | tekrarlanan_urun_orani_yuzde |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product_title | 1215854 | 1193661 | 14782 | 1.24 | 22193 | 1.83 | 36975 | 3.04 |
| product_brand | 1143519 | 211170 | 105034 | 49.74 | 932349 | 81.53 | 1037383 | 90.72 |
| product_description | 646059 | 541635 | 47347 | 8.74 | 104424 | 16.16 | 151771 | 23.49 |
| product_bullet_point | 1037078 | 861798 | 75777 | 8.79 | 175280 | 16.90 | 251057 | 24.21 |

[Tam Metin Tekrarları CSV](tables/metin_tekrarlari.csv)

Grup oranının paydası farklı_metin_sayisi; tekrar fazlası ve tekrarlanan ürün oranlarının paydası toplam_dolu_urun değeridir. Eksik metinler dışlanmıştır.
| product_id | product_locale | product_brand | product_title | alt_dize_eslesmesi | sozcuk_siniri_eslesmesi | marka_uzunlugu | kenarda_noktalama |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B01MZIK0PI | us | DELTA ELECTRONICS (AMERICAS) LTD. | Delta Electronics (Americas) Ltd. RAD80 Delta BreezRadiance Series 80 CFM Fan with Heater, 10.5W, 1. | True | False | 33 | True |
| B01N5Y6002 | us | DELTA ELECTRONICS (AMERICAS) LTD. | Delta Electronics (Americas) Ltd. GBR80HLED Delta BreezGreenBuilder Series 80 CFM Fan/Dimmable H, LE | True | False | 33 | True |
| B07NDLGSXZ | us | KCD | Thou Shall Not Try Me Mom 24:7 Vinyl Decal Sticker / Cars Trucks Vans SUVs Walls Cups Laptops / 5.5  | True | False | 3 | False |
| B07TTRPRQZ | us | Lights4fun, Inc. | Lights4fun, Inc. 10" x 4" TruGlow Battery Operated Flameless LED Ivory Wax Chapel Pillar Candle with | True | False | 16 | True |
| B00FTGCWJ2 | us | Nocona Belt Co. | Nocona Belt Co. Men's Tan Mexican Acorn Embose, Natural, 38 | True | False | 15 | True |
| B07BD51CZZ | us | ZALU | ZALUJMUS Compatible for AirPods Case Protective Silicone Cover and Skin for AirPods Charging Case 2  | True | False | 4 | False |
| B00DGXA5DU | us | Samsil | Samsill I08917 Earth's Choice Biobased Presentation Binder, 3 Ring Binder, Half Inch, Round Ring, Cu | True | False | 6 | False |
| B08PB7QDR4 | us | AOZITA | Aozita10 PACK Glass Mason Jars 12 oz, Regular Mouth Canning Jars with Metal Airtight Lids, Leak-Proo | True | False | 6 | False |
| B075GSGH85 | us | IS | Timer Delay Relay, AC 110V 120V Programmable Digital Cycle Delay Relay Timer Switch Module, AC 85V-2 | True | False | 2 | False |
| B01B7V39TE | us | GE | Haier 15-Cu.-Ft. French-Door Refrigerator 28" width Stainless Steel HRF15N3AGS | True | False | 2 | False |
| B07R7FKC7W | us | Youmymine | YoumymineToddler Kids Baby Girls Sleeveless T-Shirt Summer Clothes Bowknot T-Shirt Vest+Shorts Outfi | True | False | 9 | False |
| B07CPSP954 | us | AI | High Precision MT1 Shank Revolving Live Center M14x 1 with 65 mm 3 Jaws Self Centering Chuck - Lathe | True | False | 2 | False |
| B07BGDS4B1 | us | '47 | '47 Operation Hat Trick Mens Trawler Clean Up Adjustable Hattrawler Clean Up Adjustable Hat, Grey, O | True | False | 3 | True |
| B07HM7XLJG | us | '47 | '47 Operation Hat Trick Mens Movement Clean Up Adjustable Hatmovement Clean Up Adjustable Hat, Sanda | True | False | 3 | True |
| B07J715N7G | us | '47 | '47 Operation Hat Trick Mens Clean Up Adjustable Hat with Side Embroidery Clean Up Adjustable Hat wi | True | False | 3 | True |

*(Tablo ilk 15 satırı göstermektedir. Tamamı CSV dosyasındadır.)*
[Marka kurallarının ayrıştığı örnekler](tables/marka_kural_fark_ornekleri.csv)

## 7. Eğitim–Test Örtüşmeleri
- **Sorgu Örtüşmesi:** Train 74,888, test 22,458 benzersiz sorgu; ortak query_id sayısı 1. Ortak sorgular: piano (query_id=79706). Normalize metin kesişimi: 1.
- **piano İncelemesi:** toplam_kayit: 34; test_kayit_sayisi: 31; train_kayit_sayisi: 3; test_small_version_dagilimi: {1: np.int64(31)}; train_small_version_dagilimi: {0: np.int64(3)}; train_ve_test_ortak_urun_sayisi: 0.
- **Ürün Örtüşmesi:** Testteki benzersiz ürünlerin %35.38'si (127,663 ürün) train'de de yer almaktadır. Bu arama yeniden sıralama senaryolarında beklenen bir durumdur ve tek başına veri sızıntısı değildir.
- **Çift Örtüşmesi:** ID bazlı 0; metin bazlı 0.
- **Validation Tasarımı:** Test seti kesinlikle hiperparametre seçimi için kullanılmamalıdır. Validation kümesi yalnızca train içinden query_id gruplamalı (GroupShuffleSplit / GroupKFold) ayrılmalıdır.

| anahtar | train_benzersiz | test_benzersiz | kesisim_sayisi | train_ortusme_yuzde | test_ortusme_yuzde |
| --- | --- | --- | --- | --- | --- |
| query_id | 74888 | 22458 | 1 | 0.00 | 0.00 |
| tam_sorgu_metni | 74888 | 22458 | 1 | 0.00 | 0.00 |
| urun_anahtari | 982641 | 360873 | 127663 | 12.99 | 35.38 |
| id_cifti | 1393063 | 425762 | 0 | 0.00 | 0.00 |
| metin_cifti | 1393063 | 425762 | 0 | 0.00 | 0.00 |
| normalize_sorgu_metni | 74888 | 22458 | 1 | 0.00 | 0.00 |

[Tam Örtüşmeler CSV](tables/train_test_ortusmeleri.csv)

| ozellik | deger |
| --- | --- |
| toplam_kayit | 34 |
| test_kayit_sayisi | 31 |
| train_kayit_sayisi | 3 |
| test_small_version_dagilimi | {1: np.int64(31)} |
| train_small_version_dagilimi | {0: np.int64(3)} |
| train_ve_test_ortak_urun_sayisi | 0 |

[Tam Piano Analizi CSV](tables/piano_analiz_ozeti.csv)


## 8. Deneylerin Uygulanabilirliği
- **Dört Kademeli Girdi Deneyi:** 1. Sorgu+Başlık, 2. +Marka, 3. +Açıklama, 4. +Özellikler.
- **Kontrollü Şartlar:** Aynı model omurgası, aynı eğitim/doğrulama/test bölünmesi, sabit rastgele tohum ve aynı optimizasyon hiperparametreleri.
- **Kademeli Katkı vs Bağımsız Katkı:** Bu deneyler alanların kümülatif katkısını ölçer; bağımsız tekil katkı için Leave-One-Feature-Out ablasyonları gerekir.
- **Kırpılma Riski ve Token Bütçelemesi:** Sıralı birleştirmede toplam uzunluk model sınırını aşabilir; sağdan kesmede en sondaki Özellikler alanının girdi politikasına bağlı kısmi veya tam kırpılma riski vardır. Kırpılma seçilecek tokenizer, uzunluk sınırı ve alan sırasına bağlıdır; token bütçesi ve model seçimi henüz kesinleştirilmemiştir.
- **Değerlendirme Metrikleri:** Dengesiz veri nedeniyle Accuracy yetersizdir. Macro-F1, Sınıf bazlı P/R/F1, Karışıklık Matrisi ve Complement -> Exact hata oranı izlenmelidir.

## 9. Sınırlılıklar
- Ayrıntılı inceleme yalnızca ABD pazarıyla sınırlıdır; diğer dillere genelleme iddiası taşınmaz.
- Ölçülen kelime sayıları Transformer token sayıları değildir; alt-kelime tokenizer'lar daha yüksek token üretir.
- Veri setindeki resmi etiketler değiştirilmemiştir; tartışmalı görünen etiketler kesin yanlış etiket sayılamaz.
- Bu aşamada henüz model eğitilmediği için ek alanların başarıyı kesinlikle artıracağı varsayılamaz.

## 10. Sonraki Aşamada Karar Verilecekler
1. **Validation Kümesi Ayrımı:** Train içinden query_id gruplamalı doğrulama kümesinin oluşturulması.
2. **Token Bütçesi ve Kırpma Politikası:** Başlık, marka, açıklama ve özellikler için model girdi bütçesinin belirlenmesi.
3. **HTML ve Metin Ön İşleme:** Dolu açıklamalarda %55.81 HTML etiketi işareti gözlenmiştir; temizleme politikası henüz seçilmemiştir.