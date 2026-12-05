# Amazon ESCI Tam Veri Baseline Raporu (RQ1 Deneyi)

Bu rapor `notebooks/06_tam_veri_baseline.ipynb` tarafından hesaplanan gerçek validation sonuçlarından üretilmiştir.

Aşama 07'de E→C geçişlerinin tanımları ve çıkarımlar, kayıtlı tahminler üzerinden düzeltildi. Notebook yeniden çalıştırılırsa ürettiği rapor bu açıklamaların üzerine yazabilir. Bu rapordaki RQ1/H1 eğitim ölçeği ön deneyine aittir. Ana araştırma soruları [deney protokolünde](../docs/deney_protokolu.md) tanımlıdır.

## 1. Araştırma Sorusu, Hipotez ve Kapsam
- **Araştırma Sorusu (RQ1):** Eğitim veri miktarı, TF-IDF + SGD modelinin dört sınıflı sınıflandırma başarısını ve özellikle Complement sınıfındaki hatalarını nasıl etkiler?
- **Hipotez (H1):** Tam train üzerinde eğitilen modelin Macro-F1 değerinin pilot modele göre daha yüksek olması beklenmektedir. (Bu bir hipotezdir; kanıtlarla test edilmiştir).
- **Veri Kapsamı:**
  - **Tam Train:** 1,253,047 eşleşme satırı (67,399 sorgu grubu). Pilot eğitim kümesine (92,928 satır, 5.000 grup) göre **13.48 kat** daha büyüktür.
  - **Validation:** 140,016 eşleşme satırı (7,489 sorgu grubu). Pilot ile birebir aynı validation kümesidir.
  - **Test Kümesi:** 425.762 satır dondurulmuştur; hiçbir modelleme veya tahmin için okunmamıştır.
- **Model ve Temsil:** `query` ve `product_title_clean` metinleri üzerinde öğrenilen 50.000 özellikli TF-IDF (Tokenizasyon A: `(?u)\b\w\w+\b`) ve `[Q, T, Q*T, |Q-T|]` 200.000 boyutlu seyrek CSR blokları.
- **Sınıflandırıcı:** `SGDClassifier(loss="log_loss", penalty="l2", alpha=1e-5, max_iter=30, tol=1e-3, random_state=42, class_weight="balanced", n_jobs=1)` (Gerçekleşen tur: 17).

## 2. Eğitim Verisi ve Sözlük Karşılaştırması
- **Ortak Terim Sayısı:** 32,577 terim (%65.15).
- **Yalnızca Pilotta Kalan Terim:** 17,423 terim.
- **Tam Veriyle Yeni Giren Terim:** 17,423 terim.
- **Eğitim Sınıf Dağılımı ve Ağırlıklar:**
  - **E (Exact):** Tam train 873,213 (%69.69), Ağırlık: 0.3587 (Pilot: 0.3590)
  - **S (Substitute):** Tam train 246,400 (%19.66), Ağırlık: 1.2714 (Pilot: 1.2656)
  - **C (Complement):** Tam train 26,054 (%2.08), Ağırlık: 12.0236 (Pilot: 11.5755)
  - **I (Irrelevant):** Tam train 107,380 (%8.57), Ağırlık: 2.9173 (Pilot: 2.9584)

## 3. Aynı Validation Üzerinde Pilot — Tam Veri Karşılaştırması

| Metrik | Pilot Balanced (N=92.928) | Tam Veri Balanced (N=1.253.047) | Fark | Fark (Yüzde Puan) |
| :--- | :---: | :---: | :---: | :---: |
| accuracy | 0.6454 | 0.6552 | +0.0098 | +0.98 pp |
| macro_f1 | 0.3270 | 0.3978 | +0.0708 | +7.08 pp |
| complement_recall | 0.0735 | 0.3209 | +0.2473 | +24.73 pp |
| complement_precision | 0.1336 | 0.1678 | +0.0342 | +3.42 pp |
| c_to_e | 0.7445 | 0.5281 | -0.2164 | -21.64 pp |
| c_to_s | 0.1178 | 0.0709 | -0.0469 | -4.69 pp |
| c_to_i | 0.0641 | 0.0801 | +0.0159 | +1.59 pp |
| e_to_c | 0.0105 | 0.0335 | +0.0230 | +2.30 pp |
| exact_recall | 0.8608 | 0.8372 | -0.0236 | -2.36 pp |

### Sınıf Bazlı Performans Değişimi

| Sınıf | Precision (Pilot -> Tam) | Recall (Pilot -> Tam) | F1 (Pilot -> Tam) | Tahmin Sayısı (Pilot -> Tam) |
| :---: | :---: | :---: | :---: | :---: |
| **E** | 0.7281 -> 0.7605 (+0.0324) | 0.8608 -> 0.8372 (-0.0236) | 0.7889 -> 0.7970 (+0.0081) | 114,682 -> 106,784 (-7,898) |
| **S** | 0.2900 -> 0.3833 (+0.0933) | 0.1564 -> 0.2144 (+0.0580) | 0.2032 -> 0.2750 (+0.0718) | 15,023 -> 15,585 (+562) |
| **C** | 0.1336 -> 0.1678 (+0.0342) | 0.0735 -> 0.3209 (+0.2473) | 0.0949 -> 0.2204 (+0.1255) | 1,692 -> 5,876 (+4,184) |
| **I** | 0.2656 -> 0.3030 (+0.0375) | 0.1894 -> 0.2951 (+0.1057) | 0.2211 -> 0.2990 (+0.0779) | 8,619 -> 11,771 (+3,152) |

## 4. Karışıklık Matrisi Analizi

![Tam Veri Karışıklık Matrisi](figures/full_karisiklik.png)

### Satır Normalize Karışıklık Matrisi (Gerçek Sınıf Dağılımı)
| Gerçek Sınıf | Tahmin E | Tahmin S | Tahmin C | Tahmin I |
| :---: | :---: | :---: | :---: | :---: |
| **E** (96,997) | **83.72%** | 7.92% | 3.35% | 5.01% |
| **S** (27,859) | 63.81% | **21.44%** | 3.63% | 11.12% |
| **C** (3,073) | 52.81% | 7.09% | **32.09%** | 8.01% |
| **I** (12,087) | 51.11% | 14.16% | 5.22% | **29.51%** |

## 5. Tahmin Değişimleri ve Dinamikler
- **Yanlışken Doğru Olan Kayıtlar:** 13,947 adet (Validation kümesinin %9.96 kadarı).
- **Doğruyken Yanlış Olan Kayıtlar:** 12,580 adet (Validation kümesinin %8.98 kadarı).
- **Pilot C->E iken Tam Veride Doğru C Olanlar:** 631 adet.
- **Pilot C->E iken Tam Veride Başka Yanlışa Düşenler (C->S veya C->I):** 266 adet.
- **Pilot modelin toplam E→C hatası:** 1.016.
- **Tam veri modelinin toplam E→C hatası:** 3.248. Bunun 2.822'si yeni hata, 426'sı pilotta da görülen ve devam eden hatadır.
- **Pilot E→C olup tam veride doğru E tahmin edilenler:** 499. Kalan 91 örnekte C tahmini S (49) veya I (42) hatasına dönüşmüştür. Böylece 590 örnekte E→C geçişi ortadan kalkmış, 499'unda doğru sınıfa dönülmüştür.

## 6. Süre ve Bellek Gözlemleri
- **Toplam Veri Okuma ve Birleştirme:** 14.27 saniye.
- **TF-IDF Fit (1.25M satır = 2.5M metin):** 74.34 saniye.
- **TF-IDF Transform (Train):** 51.07 saniye.
- **İlişki Özellikleri İnşası (Train X):** 1.16 saniye.
- **SGD Eğitimi (1.25M satır, 200k özellik, 4 sınıf OvR):** 1228.52 saniye (Gerçekleşen tur: 17).
- **Validation Tahmini (140k satır):** 0.07 saniye.
- **Train CSR Matrisi Belleği:** 472.42 MiB (NNZ: 61,294,276).
- **En Yüksek RSS:** 2141.6 MiB (Aşama sınırlarında ölçülmüştür; tepe RAM değildir).

## 7. Araştırma Soruları ve Hipotez Değerlendirmesi

### 1. Tam veri kullanımı Macro-F1 üzerinde nasıl bir etki yarattı?
- Pilot modelin Macro-F1 değeri **0.3270** iken, tam veri modelinde **0.3978** olarak gerçekleşmiştir (Fark: **+0.0708**, +7.08 yüzde puan).
- Eğitim kapsamı 13,48 kat genişletilen uçtan uca boru hattı, bu validation setinde Macro-F1'da +0,0708 fark göstermiştir. Sözlük, IDF ve sınıf ağırlıkları ilgili eğitim verisinden yeniden öğrenilmiştir. Sınıf bazında en büyük F1 artışları Complement, Irrelevant ve Substitute sınıflarında gözlenmiştir.

### 2. Complement sınıfında iyileşme oldu mu?
- Pilot modelde Complement Recall **%7.35**, Precision **%13.36**, F1 **0.0949** idi.
- Tam veri modelinde Complement Recall **%32.09** (+24.73 pp), Precision **%16.78** (+3.42 pp), F1 **0.2204** (+0.1255) olmuştur.
- Eğitimdeki Complement örneği sayısı da 2.007'den 26.054'e çıkmıştır. Sonuç, tam eğitim hattının tek pilot örneklemle karşılaştırmasını yansıtır.

### 3. Complement -> Exact hatası azaldı mı?
- Pilot modelde gerçek Complement kayıtlarının %74.45 kadarı hatalı biçimde Exact olarak tahmin ediliyordu.
- Tam veri modelinde bu oran **%52.81** seviyesine inmiştir (Fark: **-21.64 yüzde puan**).
- Bu azalma, gerçek Complement örneklerinin başarıyla tanınarak doğru C tahminine dönüştüğünü doğrulamaktadır (631 vaka doğrudan C->E'den doğru C'ye geçmiştir). Bununla birlikte %52.81 halen çok yüksek bir hata oranıdır ve leksikal örtüşmenin sınırlarını göstermektedir.

### 4. Exact sınıfının performansı nasıl değişti?
- Pilot modelde Exact Recall **%86.08**, Precision **%72.81**, F1 **0.7889** idi.
- Tam veri modelinde Exact Recall **%83.72** (-2.36 pp), Precision **%76.05** (+3.24 pp), F1 **0.7970** (+0.0081) olmuştur.
- Exact sınıfının Recall değeri hafif düşerken (%86.08 -> %83.72), Precision değeri yükselmiş (%72.81 -> %76.05) ve dengeli F1 skoru (0.7889 -> 0.7970) korunmuştur.

### 5. Tam verinin hesaplama maliyeti ne oldu?
- 1.253.047 eşleşme ve 200.000 özellik üzerinde uçtan uca boru hattı 22 dakika civarında tamamlanmıştır (TF-IDF fit: 74.3s, SGD fit: 1228.5s).
- Seyrek CSR veri yapısı dense yapılmadığı için bellek kullanımı kontrol altında kalmıştır (Train matrisi 472.4 MiB). Bu bulgu, CPU kaynaklarının tam ölçekli doğrusal deneyler için elverişli olduğunu göstermektedir.

### 6. RQ1/H1 için hangi bulgular elde edildi ve hangi sınırlılıklar var?
- **Bu validation karşılaştırması eğitim ölçeği hipotezini destekliyor.** Tam train Macro-F1 değeri (0.3978), kayıtlı pilot modelden (0.3270) 0.0708 yüksek.
- **Sınırlılıklar:** Karşılaştırma tek bir pilot örneklemi ve tek bir rastgele tohum (`seed=42`) üzerinden yapılmıştır. Ayrıca model hâlâ yalnızca sorgu ve başlık alanlarını kullanmakta, marka, özellik ve açıklama alanlarını içermemektedir.

### 7. Sonraki alan katkısı deneylerine geçmek için teknik bir engel var mı?
- Train ile validation arasında ortak sorgu kimliği, normalize sorgu veya sorgu grubu yoktur. Bu iki bölümde 49.554 ortak ürün kimliği vardır. Mevcut katalogda yeni sorguları sınıflandırma senaryosunda ürün örtüşmesi kendi başına veri sızıntısı kanıtı oluşturmaz. Yeni ürünlere genelleme görülmemiş ürünlerde ayrıca ölçülmelidir.
- Resmî train ve test arasında `piano` (`query_id=79706`) ortaktır. Resmî test atamaları korunur. EXP 1–8, ayrı alan blokları kesinleştirildikten sonra planlanan ana deney matrisidir.

## 8. Bütünlük ve Tekrar Üretilebilirlik
- Toplam **18** bütünlük kontrolünün tamamı başarılı olmuştur.
- Önceki veri, split, EDA ve pilot raporlarının SHA-256 özetleri değişmemiştir.
- Test daha önce EDA ve veri hazırlama denetimlerinde incelenmiştir. Bu model deneyinde test tahmini veya performans ölçümü yapılmamıştır.
- Ayrıntılı kontrol ve metrik tabloları `reports/tables/full_*.csv` ve görsel `reports/figures/full_karisiklik.png` altında saklanmıştır.
