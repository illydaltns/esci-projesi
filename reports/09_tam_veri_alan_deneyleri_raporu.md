# Aşama 09 — Tam veri alan deneyleri (FULL-EXP2, FULL-EXP5)

Bu rapor `scripts/run_full_experiments.py` çalıştırıcısının ürettiği kayıtlardan yazılmıştır. Tüm sayılar [reports/09_full/](09_full/) altındaki CSV/JSON dosyalarından alınmıştır. Resmî test setinde hiçbir değerlendirme yapılmamıştır. Algoritma, hiperparametre, özellik temsili, sözlük tavanları ve eksik alan politikası Aşama 08 ile aynıdır.

**Özet.** Aynı 1.253.047 train ve 140.016 validation örneğinde, sorgu+başlık referansına (FULL-EXP1, Macro-F1 0,3978) göre:

- **FULL-EXP2 (+Marka):** Macro-F1 **0,4062** (+0,0084; %95 GA [+0,0057, +0,0112]).
- **FULL-EXP5 (+Bullet point):** Macro-F1 **0,4090** (+0,0112; %95 GA [+0,0083, +0,0143]).
- Complement F1 0,2204 → 0,2256 (EXP2) / **0,2385** (EXP5).
- C→E oranı %52,81 → %52,07 / %51,29. E→C oranı %3,35 → %2,89 / %2,79.
- Bullet point, Complement F1 ve iki yönlü hatalarda güven aralığı sıfırı dışlayan iyileşme gösteren tek alandır.
- Yeni akış notebook 06 referansını **140.016 tahminde 0 farkla** yeniden üretmiştir.

---

## 1. Donanım ve kaynak analizi

Ölçüm `init` komutuyla alınmıştır ([hardware.json](09_full/hardware.json)).

| Kaynak | Değer |
|---|---|
| Toplam RAM | 15,68 GiB |
| Başlangıçta kullanılabilir RAM | 6,26 GiB (diğer uygulamalar kapatıldıktan sonra ~7,2 GiB) |
| CPU | Intel Core i7-1255U, 10 fiziksel / 12 mantıksal çekirdek, AVX2 (X86_V3), AVX-512 yok |
| Disk (C:) | 120,2 GiB boş / 279,8 GiB |
| Sayfa dosyası | 10 GiB |
| Yazılım | Python **3.13.7**, numpy 2.5.4, pandas 3.1.0, scipy 1.18.1, scikit-learn 1.9.1, pyarrow 26.0.0, psutil 7.2.2, threadpoolctl 3.7.0 |

Önceki aşamalardaki arşiv ortamı Python 3.12.1 ile aynı kütüphane sürümlerini kullanır.

**Aşama 08 ölçümlerine dayalı ön değerlendirme.**

- Aşama 08, tam veride yalnızca CSR dizileri için başlık ≈ 0,50 GiB, marka koşulu ≈ 0,57 GiB ve bullet koşulu ≈ 2,47 GiB öngörmüştü. Bu değerler matris belleğidir, süreç belleği değildir.
- Asıl risk TF-IDF **fit** adımındaydı. scikit-learn'ün doğrudan fit'i, bullet alanında tam train'in %10'unda süreç belleğine +0,8 GiB, %20'sinde +1,5 GiB ekledi ([probe ölçümü](09_full/logs/subset_check_bullet.json); sklearn fit tepe RSS 2,87 GiB @ %20). Doğrusal ölçekte bu ~7,5 GiB ek bellek demektir. Kullanılabilir RAM ise ~6 GiB'tı, dolayısıyla doğrudan fit güvenli değildi.

**Güvenli çalışma bütçesi.**

- Sistemde her an en az **1,5 GiB** kullanılabilir RAM kalmalıdır.
- Her komut, 0,5 sn aralıkla süreç RSS'sini ve sistemin kullanılabilir belleğini örnekleyen bir bekçi iş parçacığı çalıştırır. Kullanılabilir bellek bu sınırın altına inerse süreç kayıtlarını yazıp kendini durdurur.
- Model eğitiminden önce bir ön kontrol yapılır: `train CSR baytı + 0,8 GiB + 1,5 GiB ≤ kullanılabilir RAM` koşulu sağlanmazsa eğitim başlamaz.
- Bütün komutlarda bekçi hiç tetiklenmedi. En düşük sistem belleği bullet blok üretimi sırasında 2,41 GiB, başlık blok üretimi sırasında 2,27 GiB olarak ölçüldü.

## 2. Bellek optimizasyonları

Yeni çalıştırıcı [scripts/run_full_experiments.py](../scripts/run_full_experiments.py) mevcut `esci_features.FieldFeatures.transform` fonksiyonunu **değiştirmeden** kullanır. Yalnızca aynı değerlerin nasıl hesaplanıp saklandığını değiştirir:

1. **Yalnızca gerekli alanlar okunur.** Her blok komutu eşleşme tablosundan 9 sütun, katalogdan yalnızca ilgili tek temiz alanı okur. Okunan ürünler, train ve validation'da kullanılanlarla sınırlıdır.
2. **Süreç düzeyinde yaşam döngüsü ayrımı.** `blocks`, `condition` ve `evaluate` ayrı süreçlerdir. Metinler, sözlükler ve matrisler süreç sonunda işletim sistemine tamamen iade edilir. Bir koşulda train matrisi eğitimden sonra silinir, validation matrisi ondan sonra kurulur.
3. **Disk bölümlü, birebir eşdeğer TF-IDF fit.**
   - Fit derlemi (her train sorgusu ve her train ürün metni ayrı belge) tekil metinler ve çokluk ağırlıkları olarak sayılır.
   - Her 20.000 tekil belgede `CountVectorizer`'ın aynı analizcisiyle ağırlıklı df ve tf hesaplanır. Terimler 128 bitlik anahtarla 64 disk bölümüne yazılır ve bölüm bölüm indirgenir.
   - `min_df=2` uygulanır. Kesim frekansında eşitlik olduğunda, scikit-learn'ün kullandığı alfabetik sıralı float32 `tfs` dizisi aynen kurulur ve aynı `(-tfs).argsort()[:max_features]` çağrısı yapılır.
   - IDF, `TfidfTransformer.fit` ile aynı float32 formülüyle hesaplanır.
   - Belge×terim matrisi hiçbir zaman bellekte tutulmaz.
4. **Parça parça dönüşüm.** `FieldFeatures.transform` 50.000 satırlık parçalara uygulanır. CSR parçaları diskte ham `float32` veri ve `int32` indeks dizileri olarak birleştirilir, SHA-256 akış hâlinde hesaplanır.
5. **Kopyasız koşul birleştirme.** Koşul matrisi için çıkış `data`, `indices` ve `indptr` dizileri önceden ayrılır. Bloklar diskten satır parçaları hâlinde okunup yerine yazılır. Böylece `sparse.hstack`'in tam boyutlu geçici kopyası oluşmaz. `csr_matrix` yapıcısının bu dizileri kopyalamadığı `np.shares_memory` ile doğrulanır.
6. **float32/CSR korunur.** scikit-learn 1.9.1 `SGDClassifier`, float32 seyrek girdiyi dönüştürmeden kullanır (`dtype=[float64, float32]`, `CSRDataset32`). Yoğun matris oluşturulmamıştır.
7. **Ölçüm.** Her aşamanın süresi, aşama içi örneklenmiş tepe RSS'si, en düşük sistem belleği ve sürecin işletim sistemi tepe çalışma kümesi (`peak_wset`) kaydedilir: [timings.csv](09_full/timings.csv), [process_memory.csv](09_full/process_memory.csv), `logs/*_memory.csv`.

Kazanç: bullet sözlüğü %20'de 2,14 GiB'ta öğrenildi (sklearn 2,87 GiB). Tam veride tüm bullet blok üretimi **4,78 GiB** tepe çalışma kümesinde tamamlandı. Doğrudan fit için tahmin, ~1,5 GiB taban belleğin üstüne ~7,5 GiB eklenerek ~9 GiB'tı.

## 3. Özellik eşdeğerliği kontrolleri

Bellek optimizasyonunun değerleri değiştirmediği üç ölçekte doğrulanmıştır.

**a) Pilot regresyonu ([logs/regress.json](09_full/logs/regress.json), 44/44 kontrol).** Kayıtlı 5.000 grup / 92.928 train ve 140.016 validation örneğiyle:

- Başlık, marka ve bullet için scikit-learn'ün doğrudan fit'i arşivlenmiş Aşama 08 sözlük ve IDF özetlerine eşittir.
- Yeni disk tabanlı fit, scikit-learn fit'iyle **sözlük ve IDF baytları bakımından birebir aynıdır.** Üç alanda da kesimde eşitlik vardı: başlıkta 5.804, markada 9.168, bullet'ta 497 terim aynı frekanstaydı. Alfabetik `argsort` taklidi bu durumu doğru çözdü.
- Parça parça diske yazılan CSR blokları, doğrudan dönüşümle SHA-256 olarak aynıdır. Başlık blokları arşivlenmiş Balanced/A matris özetleriyle de aynıdır.
- Diskten birleştirilen EXP1, EXP2 ve EXP5 matrisleri `esci_features.assemble` çıktısıyla SHA-256 olarak aynıdır.
- Bu matrislerle eğitilen SGD modellerinin tahminleri arşivlenmiş PILOT-EXP1/EXP2/EXP5 tahminleriyle **0 farkla** aynıdır.

**b) Büyük alt küme ([logs/subset_check_bullet.json](09_full/logs/subset_check_bullet.json)).** Tam train'in ilk %20'sinde (250.609 satır, 501.218 belge, 1,69 M `min_df` terimi, kesimde 189 eşit terim) bullet için yeni fit ile scikit-learn fit'i sözlük ve IDF bakımından aynıdır.

**c) Tam veri.** Başlık alanında tam train'de (2.506.094 belge, 1,79 M `min_df` terimi, kesimde 631 eşit terim) scikit-learn'ün doğrudan fit'i bu makinede de çalıştırıldı. Yeni fit ile sözlük ve IDF özetleri **aynıdır**, farklı terim sayısı 0'dır.

Satır sırası, örnek kimlikleri, etiket sırası, train-only fit ve eksik satırların sıfır olması her blokta denetlenmiştir. SGD parametreleri arşivlenmiş Balanced ayarlarına eşittir.

**d) Kullanılan alanlar.** FULL-EXP1 yalnızca sorgu ve başlığı, FULL-EXP2 ek olarak markayı, FULL-EXP5 ek olarak madde madde ürün özelliklerini (`product_bullet_point_clean`) kullanır. Bu, protokoldeki EXP 1, 2 ve 5 tanımıyla ve betikteki `CONDITIONS` sözlüğüyle uyumludur. `load_field` her blok için ürün dosyasından yalnızca ilgili sütunu okur. Açıklama sütunu bu aşamada hiç okunmamıştır. Pilot ölçekte başlık, marka ve bullet sözlükleri ile PILOT-EXP1/EXP2/EXP5 tahminleri arşivle aynıdır. Tam ölçekte FULL-EXP1 tahminleri notebook 06 ile aynıdır (Bölüm 4). Bu nedenle üç deney, aşağıda Bölüm 14'te anlatılan açıklama farkından etkilenmez.

## 4. Tam veri referansının doğrulanması

[logs/reference.json](09_full/logs/reference.json) dosyasında 18/19 kontrol geçmiştir.

**Kayıtlı tahminlerden doğrulama.** `full_validation_tahminleri.csv` dosyasından yeniden hesaplanan değerler: Accuracy 0,6552, Macro-F1 0,3978, C F1 0,2204, C Recall 0,3209, C→E 0,5281, E→C 0,0335. Hepsi verilen referansla eşleşir ve `full_config.json` ile 1e-12 içinde uyumludur.

**Notebook 06 ile karşılaştırma.**

| Kontrol | Sonuç |
|---|---|
| Validation sırası ve kimlikleri | Aynı |
| Train satırları | 1.253.047, parquet sırasında, notebook 06 ile aynı süzgeç |
| Başlık blok genişliği | 200.000 (`[Q, T, Q⊙T, \|Q−T\|]`) |
| Train CSR nnz | 61.294.276, notebook 06 ile **aynı** |
| Balanced sınıf ağırlıkları | 1e-12 içinde aynı |
| SGD parametreleri | Aynı |
| **Başlık sözlüğü SHA-256** | **Farklı**: yeni `e202890a…`, notebook 06 `d01859e9…` |

**Sözlük farkının incelenmesi.**

- Fark yeni yöntemden kaynaklanmıyor: aynı makinede scikit-learn'ün doğrudan fit'i de `e202890a…` üretiyor.
- Kesim frekansında (tf = 79) 631 eşit terim vardır, 49.854 terim kesimin üstündedir. Bu yüzden 631 terimin 146'sının seçimi `argsort` sırasına bağlıdır.
- Dört farklı eşitlik bozma kuralı (varsayılan quicksort, heapsort, stable, ters alfabetik stable) denendi; hiçbiri `d01859e9…` üretmedi.
- Notebook 06 sözlüğünün kendisi değil yalnızca özeti arşivlendiği için kesin terim farkı gösterilemiyor.

Eşdeğerlik özet düzeyinde kanıtlanamadığı için protokol gereği **FULL-EXP1 aynı yeni akışla yeniden üretildi**.

**Yeniden üretim sonucu.**

- SGD 17 turda, uyarısız eğitildi.
- Tahminler notebook 06 ile **140.016 örnekte 0 farkla** aynıdır. Bütün metrikler ve bootstrap farkları tam olarak 0'dır.
- Aynı nnz ile birlikte bu sonuç, seçilen eşit terimlerin farklı ama aynı belgelerde geçen ve dolayısıyla sayısal olarak eşdeğer sütunlar olduğunu düşündürüyor. Bu sütunlar yalnızca sıralarıyla ayrışır; modelin skorlarını değiştirmez.
- Bu son çıkarım bir yorumdur ve terim düzeyinde doğrulanmamıştır. Pratik sonuç ise ölçülmüştür: yeni akış referans modeli fonksiyonel olarak birebir üretir.

EXP2 ve EXP5 farkları, aynı ortamda yeniden üretilen FULL-EXP1'e göre hesaplanmıştır.

## 5. FULL-EXP2 sonuçları (Sorgu + Başlık + Marka)

- **Matris:** 230.001 özellik (başlık 200.000 + marka bloğu 30.001). Marka sözlüğü 10.000 terim; kesimde 79 eşit terim vardı, alfabetik argsort ile çözüldü.
- **Eksik marka:** train'de 57.230 satır (%4,57), validation'da 6.251 satır (%4,46).
- **Model:** SGD 17 tur, uyarı yok, eğitim 49,7 sn.
- **Genel metrikler:** Accuracy 0,6498, **Macro-F1 0,4062**, Weighted-F1 0,6390.

| Sınıf | Precision | Recall | F1 |
|---|---:|---:|---:|
| E | 0,7672 | 0,8172 | 0,7914 |
| S | 0,3772 | 0,2438 | 0,2961 |
| C | 0,1803 | 0,3010 | 0,2256 |
| I | 0,2949 | 0,3309 | 0,3118 |

- **C→E:** 1.600 (%52,07). **E→C:** 2.807 (%2,89).
- **Yorum:** Marka S ve I sınıflarını belirgin biçimde iyileştiriyor (F1 +0,021 / +0,013). Buna karşılık E recall −2,0 puan, C recall −2,0 puan düşüyor; C precision ise +1,3 puan artıyor.

## 6. FULL-EXP5 sonuçları (Sorgu + Başlık + Bullet point)

- **Matris:** 290.001 özellik (başlık 200.000 + bullet bloğu 90.001). Train nnz 323.472.455 (2.472,7 MiB CSR), validation nnz 35.998.878.
- **Bullet sözlüğü:** 30.000 terim. 4,75 M `min_df` terimi vardı, kesimde 40 eşit terim alfabetik argsort ile çözüldü. En yüksek terim frekansı 4.649.605'tir; float32 için tam sayı sınırı olan 2²⁴'ün altında kaldığı için float32 sıralama birebir doğrudur.
- **Eksik bullet:** train'de 147.388 satır (%11,76), validation'da 16.397 satır (%11,71).
- **Model:** SGD 17 tur, uyarı yok, eğitim 221,9 sn.
- **Genel metrikler:** Accuracy 0,6529, **Macro-F1 0,4090**, Weighted-F1 0,6404.

| Sınıf | Precision | Recall | F1 |
|---|---:|---:|---:|
| E | 0,7660 | 0,8233 | 0,7936 |
| S | 0,3754 | 0,2424 | 0,2946 |
| C | 0,1917 | 0,3157 | **0,2385** |
| I | 0,3018 | 0,3174 | 0,3094 |

- **C→E:** 1.576 (%51,29). **E→C:** 2.707 (%2,79).

## 7. Karşılaştırmalı metrik tablosu

Δ değerleri yeniden üretilen FULL-EXP1'e göredir. Tüm değerler [metrics.csv](09_full/metrics.csv) dosyasındadır.

| Koşul | Accuracy | Macro-F1 | Weighted-F1 | C Prec. | C Recall | C F1 | C→E | E→C | E Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FULL-EXP1 (notebook 06, arşiv) | 0,6552 | 0,3978 | 0,6375 | 0,1678 | 0,3209 | 0,2204 | 0,5281 | 0,0335 | 0,8372 |
| FULL-EXP1 (yeni akış) | 0,6552 | 0,3978 | 0,6375 | 0,1678 | 0,3209 | 0,2204 | 0,5281 | 0,0335 | 0,8372 |
| FULL-EXP2 (+Marka) | 0,6498 | 0,4062 | 0,6390 | 0,1803 | 0,3010 | 0,2256 | 0,5207 | 0,0289 | 0,8172 |
| FULL-EXP5 (+Bullet) | 0,6529 | **0,4090** | **0,6404** | **0,1917** | 0,3157 | **0,2385** | **0,5129** | **0,0279** | 0,8233 |
| Δ EXP2 | −0,0054 | +0,0084 | +0,0015 | +0,0125 | −0,0199 | +0,0052 | −0,0075 | −0,0045 | −0,0200 |
| Δ EXP5 | −0,0022 | +0,0112 | +0,0029 | +0,0239 | −0,0052 | +0,0181 | −0,0153 | −0,0056 | −0,0139 |

Grafikler: [full_karsilastirma.png](09_full/full_karsilastirma.png) · [full_karisiklik.png](09_full/full_karisiklik.png). Sınıf metrikleri ve karışıklık matrisleri [class_metrics.csv](09_full/class_metrics.csv) ve [confusion.csv](09_full/confusion.csv) dosyalarındadır.

## 8. Pilot ve tam veri alan katkılarının karşılaştırması

Pilot farkları Aşama 08 arşivinden, tam veri farkları yeniden üretilen FULL-EXP1'e göre hesaplanmıştır ([field_contributions.csv](09_full/field_contributions.csv)).

| Alan | Metrik | Pilot Δ | Tam veri Δ | Yön |
|---|---|---:|---:|---|
| Marka | Macro-F1 | +0,0042 | **+0,0084** | aynı |
| Marka | C F1 | −0,0071 | +0,0052 | **ters** |
| Marka | C→E | −0,0231 | −0,0075 | aynı |
| Marka | E→C | +0,0012 | −0,0045 | **ters** |
| Bullet | Macro-F1 | −0,0009 | **+0,0112** | **ters** |
| Bullet | C F1 | +0,0049 | **+0,0181** | aynı |
| Bullet | C→E | −0,0280 | −0,0153 | aynı |
| Bullet | E→C | +0,0020 | −0,0056 | **ters** |

Gözlemler:

- Pilot ölçeği alan katkılarının **büyüklüğünü ve bazı yönlerini** doğru öngörmedi. Bullet pilotta Macro-F1'i hafifçe düşürüyordu; tam veride en büyük kazancı veren alan oldu.
- İki alanda da E→C hatası pilotta artarken tam veride azaldı.
- C→E azalması iki ölçekte aynı yöndedir, ancak tam veride daha küçüktür.

## 9. Exact–Complement hata analizi

C→E paydası gerçek C sayısıdır (3.073), E→C paydası gerçek E sayısıdır (96.997). Geçiş sayıları [error_transitions.csv](09_full/error_transitions.csv) dosyasındadır.

| Geçiş (FULL-EXP1'e göre) | FULL-EXP2 | FULL-EXP5 |
|---|---:|---:|
| Referansta C→E iken doğru C | 47 | 101 |
| Referansta C→E iken S veya I hatası | 90 | 77 |
| Yeni C→E | 114 | 131 |
| Referansta E→C iken doğru E | 572 | 812 |
| Yeni E→C | 370 | 556 |
| Yanlıştan doğruya (tüm sınıflar) | 3.942 | 4.361 |
| Doğrudan yanlışa (tüm sınıflar) | 4.696 | 4.674 |

Gerçek sınıfa göre normalize edilmiş satırlar:

| Gerçek C satırı | Tahmin E | Tahmin S | Tahmin C | Tahmin I |
|---|---:|---:|---:|---:|
| FULL-EXP1 | %52,81 | %7,09 | %32,09 | %8,01 |
| FULL-EXP2 | %52,07 | %8,59 | %30,10 | %9,24 |
| FULL-EXP5 | %51,29 | %8,23 | %31,57 | %8,92 |

Yorum:

- Ek alanlar C→E oranını yalnızca 0,7–1,5 puan azalttı. Gerçek Complement ürünlerinin yarısından fazlası hâlâ Exact tahmin ediliyor.
- C→E azalmasının bir kısmı doğru C'ye değil, S/I hatalarına kayma olarak gerçekleşti. Örneğin EXP2'de 47 örnek doğru C'ye dönerken 90 örnek S veya I hatasına geçti.
- E→C azalması daha belirgindir; bu artış C precision'a yansıdı.
- Doluluk dilimleri ([availability_metrics.csv](09_full/availability_metrics.csv)): bullet dolu dilimde (2.778 gerçek C) C F1 0,2228 → 0,2412, C→E %52,84 → %51,12. Marka boş dilimde yalnızca 68 gerçek C olduğu için o dilimin oranları güvenilir değildir.

## 10. Güven aralıkları

Aynı 7.489 validation sorgu grubu üzerinde eşleştirilmiş bootstrap kullanılmıştır: 2.000 yeniden örnekleme, seed 42, tüm modeller aynı grup çekilişleriyle değerlendirilir. Sonuçlar [bootstrap_ci.csv](09_full/bootstrap_ci.csv) dosyasındadır. Bütün farklar "koşul − karşılaştırılan" biçimindedir.

| Ölçek | Karşılaştırma | Macro-F1 Δ [%95 GA] | C F1 Δ [%95 GA] | C→E Δ [%95 GA] | E→C Δ [%95 GA] |
|---|---|---|---|---|---|
| Tam | EXP2 − EXP1 | **+0,0084 [+0,0057, +0,0112]** | +0,0052 [−0,0018, +0,0117] | −0,0075 [−0,0208, +0,0043] | **−0,0045 [−0,0056, −0,0035]** |
| Tam | EXP5 − EXP1 | **+0,0112 [+0,0083, +0,0143]** | **+0,0181 [+0,0096, +0,0271]** | **−0,0153 [−0,0284, −0,0033]** | **−0,0056 [−0,0067, −0,0045]** |
| Tam | EXP5 − EXP2 | +0,0028 [−0,0005, +0,0059] | **+0,0130 [+0,0038, +0,0223]** | −0,0078 [−0,0236, +0,0072] | −0,0010 [−0,0023, +0,0002] |
| Tam | EXP1 yeni − notebook 06 | 0 [0, 0] | 0 [0, 0] | 0 [0, 0] | 0 [0, 0] |
| Pilot | EXP2 − EXP1 | **+0,0042 [+0,0006, +0,0077]** | −0,0071 [−0,0176, +0,0029] | **−0,0231 [−0,0376, −0,0085]** | **+0,0012 [+0,0003, +0,0022]** |
| Pilot | EXP5 − EXP1 | −0,0009 [−0,0046, +0,0029] | +0,0049 [−0,0060, +0,0158] | **−0,0280 [−0,0417, −0,0146]** | **+0,0020 [+0,0012, +0,0029]** |

Kalın değerlerin aralığı sıfırı dışlar. Yorum:

- Tam veride iki alan da Macro-F1'i anlamlı biçimde artırıyor.
- Yalnızca bullet; Complement F1'i, C→E'yi ve E→C'yi aynı anda anlamlı biçimde iyileştiriyor.
- Marka ile bullet arasındaki Macro-F1 farkı anlamlı değil; C F1 farkı bullet lehine anlamlı.
- Bu aralıklar yalnızca validation örneklem belirsizliğini kapsar. Eğitim seed'i belirsizliği ayrıca ölçülmemiştir.

## 11. Süre ve gerçek bellek ölçümleri

"Tepe çalışma kümesi", sürecin ömrü boyunca işletim sisteminin kaydettiği en yüksek bellek kullanımıdır (`peak_wset`). Matris belleği, CSR dizilerinin bayt toplamıdır. İkisi ayrı ayrı verilmiştir.

| Komut | Süre (sn) | Örneklenmiş tepe RSS | Tepe çalışma kümesi | En düşük sistem kullanılabilir |
|---|---:|---:|---:|---:|
| Pilot regresyonu (3 alan, 3 koşul) | 150 | 2,73 GiB | 2,99 GiB | 3,66 GiB |
| %20 bullet alt küme kontrolü | 141 | 2,80 GiB | 2,86 GiB | 3,53 GiB |
| Başlık blokları (tam) | 249 | 1,50 GiB | 1,50 GiB | 2,27 GiB* |
| Marka blokları (tam) | 24 | 0,96 GiB | 0,96 GiB | 6,29 GiB |
| Bullet blokları (tam) | 811 | 4,77 GiB | **4,78 GiB** | 2,41 GiB |
| FULL-EXP1 koşulu | 44 | 0,66 GiB | 0,71 GiB | 6,48 GiB |
| FULL-EXP2 koşulu | 51 | 0,73 GiB | 0,80 GiB | 6,48 GiB |
| FULL-EXP5 koşulu | 232 | 2,76 GiB | **2,93 GiB** | 4,54 GiB |
| Değerlendirme + bootstrap | 8 | 0,54 GiB | 0,54 GiB | 6,98 GiB |

\* Bu sırada diğer kullanıcı uygulamaları açıktı; daha sonra kapatıldılar.

Aşama ayrıntıları:

- **Bullet blokları:**
  - Ağırlıklı sayım 221,9 sn, 4,14 GiB.
  - Bölüm indirgeme 5,8 sn.
  - `min_df` terimlerinin geri kazanımı (4,75 M terim) 236,5 sn, 4,77 GiB.
  - Alfabetik argsort 7,4 sn.
  - Train dönüşümü 287,3 sn, validation dönüşümü 39,6 sn.
- **FULL-EXP5 koşulu:** train birleştirme 8,8 sn, SGD 221,9 sn, validation birleştirme 0,6 sn, tahmin 0,2 sn.
- **Ön kontrol:** EXP5 için ihtiyaç 3,2 GiB, kullanılabilir bellek 7,0 GiB.

Matris boyutları ([matrices.csv](09_full/matrices.csv)):

| Koşul | Train nnz | Train CSR | Validation nnz | Validation CSR |
|---|---:|---:|---:|---:|
| FULL-EXP1 | 61.294.276 | 472,4 MiB | 6.763.190 | 52,1 MiB |
| FULL-EXP2 | 69.406.662 | 534,3 MiB | 7.655.353 | 58,9 MiB |
| FULL-EXP5 | 323.472.455 | 2.472,7 MiB | 35.998.878 | 275,2 MiB |

Aşama 08'in tam veri CSR tahminleri tuttu: EXP2 0,57 GiB öngörülmüştü, gerçekleşen 0,52 GiB; EXP5 2,47 GiB öngörülmüştü, gerçekleşen 2,41 GiB.

SGD süreleri notebook 06'daki 1.228,5 sn'den çok daha kısadır (FULL-EXP1: 43,3 sn), aynı 17 tur ve aynı tahminlerle. Fark ortamdan kaynaklanır; nedeni bu aşamada incelenmemiştir.

## 12. Başarılı ve başarısız kontroller

Toplam **121 kontrolden 119'u başarılı** ([checks.csv](09_full/checks.csv)):

| Komut | Başarılı / toplam |
|---|---:|
| regress | 44 / 44 |
| subset_check_bullet | 11 / 11 |
| blocks_title | 11 / 12 |
| blocks_brand | 11 / 11 |
| blocks_bullet | 11 / 11 |
| reference | 18 / 19 |
| condition_FULL-EXP1 / EXP2 / EXP5 | 3 / 3 her biri |
| evaluate | 4 / 4 |

**Başarısız iki kontrol:** her ikisi de "tam train başlık sözlüğü SHA-256'sı notebook 06'ya eşit" kontrolüdür (`blocks_title` ve `reference` içinde). Bunlar bilerek durdurmayan kayıt olarak tutulmuştur. Nedeni ve sonucu Bölüm 4'te açıklanmıştır.

**Durdurma koşulu.** Bu kontrol ilk çalıştırmada süreci durdurdu. Önce yöntemin doğruluğu tam veride scikit-learn ile ayrıca doğrulandı, ardından referans yeni akışla yeniden üretildi.

Diğer kontrollerden bazıları:

- Split özetinin arşivle aynı olması; train-validation sorgu kimliği, normalize sorgu ve sorgu grubu kesişimlerinin sıfır olması.
- Kesimde float32 tam sayı doğruluğu ve 64 bit anahtarların tekilliği.
- Tüm seçili terimlerin geri kazanılması.
- Kopyasız CSR birleştirme ve tahminlerin diskten geri okunması.
- **187 korunan dosyanın** (ham ve işlenmiş veri, notebook'lar, önceki raporlar, Aşama 08 çıktıları, mevcut script'ler, README, docs) SHA-256 özetinin değişmemesi ([protected_sha256.csv](09_full/protected_sha256.csv)).

Resmî test okunmamıştır.

## 13. Oluşturulan ve değiştirilen dosyalar

**Oluşturulan:**

- [scripts/run_full_experiments.py](../scripts/run_full_experiments.py): bellek güvenli tam veri çalıştırıcısı. Komutlar sırasıyla: `init`, `regress`, `subset-check`, `blocks`, `condition`, `reference`, `evaluate`.
- `reports/09_tam_veri_alan_deneyleri_raporu.md`: bu rapor.
- `reports/09_full/` klasörü:
  - Metrik dosyaları: `metrics.csv`, `class_metrics.csv`, `confusion.csv`.
  - Tahminler: `validation_predictions.csv` (example_id ve query_group ile; notebook 06, FULL-EXP1, FULL-EXP2 ve FULL-EXP5 tahminleri).
  - Analiz dosyaları: `field_contributions.csv`, `error_transitions.csv`, `availability_metrics.csv`, `bootstrap_ci.csv`.
  - Kaynak ve kontrol kayıtları: `matrices.csv`, `timings.csv`, `process_memory.csv`, `checks.csv`, `protected_before.json`, `protected_sha256.csv`, `hardware.json`, `config.json`.
  - Vektörleştirici kayıtları: `vocabulary_title.json`, `vocabulary_brand.json`, `vocabulary_bullet.json` (terim–sütun eşlemesi ve IDF).
  - Model kayıtları: `models/FULL-EXP{1,2,5}.npz` ve `_params.json` (katsayılar, sabit terimler, sınıflar, tur sayısı, sınıf ağırlıkları).
  - Grafikler: `full_karsilastirma.png`, `full_karisiklik.png`.
  - `logs/`: komut başına JSON günlük, bellek izi CSV'si ve çalıştırma günlükleri.
- `data/cache_09/` (2,9 GB): disk CSR blokları ve tahmin dizileri. `data/` klasörü `.gitignore` kapsamında olduğu için Git'e girmez.

**Değiştirilen:** yok. Mevcut veri, split, notebook, rapor, Aşama 08 çıktıları ve script'ler değişmedi. Çalıştırmalar sırasında commit yapılmadı. Çıktılar sonradan `398ede4` commit'iyle depoya eklendi.

**Not:** `data/processed/` dosyaları bu makinede `scripts/prepare_data.py` ile ham veriden üretildi, çünkü klonda bulunmuyordu. Bu aşamada değiştirilmediler. Bu kopya Python 3.13.7 ile hazırlandı (`preparation_config.json`, `reference_values_verified: false`). Ham dosya özetleri ve `us_matches_split.parquet` özeti (`3cd36d2c…`) Aşama 08 arşiviyle aynıdır. `us_products_prepared.parquet` özeti ise farklıdır: yerelde `980378bb…`, arşivde `024b9c89…` ([08_pilot/protected_sha256.csv](08_pilot/protected_sha256.csv)). Dosya özeti hangi sütunların farklı olduğunu göstermez.

## 14. Kalan deneylerin uygulanabilirliği

Pilot oranları ile tam ölçekte başlıkta gerçekleşen ×12,4 nnz ölçeği kullanılarak tahmin edilmiştir. Tahmini train CSR değerleri:

| Koşul | Tahmini train nnz | Tahmini CSR | Ön kontrol ihtiyacı (+0,8 GiB taban, +1,5 GiB güvenlik payı) |
|---|---:|---:|---:|
| EXP3 (+Açıklama) | ~217 M | ~1,6 GiB | ~3,9 GiB |
| EXP4 (+Marka +Açıklama) | ~225 M | ~1,7 GiB | ~4,0 GiB |
| EXP6 (+Marka +Bullet) | 331,6 M (blok nnz'leri ölçülü) | 2,47 GiB | ~4,8 GiB |
| EXP7 (+Açıklama +Bullet) | ~480 M | ~3,6 GiB | ~5,9 GiB |
| EXP8 (üç alan) | ~488 M | ~3,6 GiB | ~5,9 GiB |

Değerlendirme:

- **EXP6 açıklama kullanmaz.** Gerekli bloklar bu makinede diskte hazırdır, tahmini eğitim süresi ~4 dk. Betik desteği için aşağıdaki maddeye bakın.
- **Açıklama blokları** için disk tabanlı fit gerekir. Bullet ile benzer bellek beklenir (bullet'ta 4,78 GiB tepe; açıklama metni toplamda daha kısa ama daha çeşitli bir dile sahip).
- **EXP7 ve EXP8** ~7 GiB kullanılabilir bellekle çalışabilir, ancak başka uygulamalar kapalı olmalıdır. Ön kontrol yetersiz bellekte eğitimi başlatmaz.
- **Açıklama alanında pilot tahmin farkı var.** Aşama 08 pilotu, bu makinedeki Python 3.13.7 ile hazırlanmış veri kopyasıyla `run_feature_pilot.py --output-dir` kullanılarak depo dışındaki ayrı bir klasöre yeniden çalıştırıldı. Tahminler, arşivlenmiş [08_pilot/validation_predictions.csv](08_pilot/validation_predictions.csv) ile example_id üzerinden karşılaştırıldı. 140.016 satırın hepsi iki dosyada da vardı, eksik veya fazla kayıt yoktu. PILOT-EXP1, EXP2 ve EXP5'te fark 0'dı. **PILOT-EXP3'te 388, PILOT-EXP8'de 705 pilot tahmini** farklıydı. Bu iki koşul açıklama alanını kullanan pilot koşullardır. Başlık, marka ve bullet sözlükleri arşivle aynıydı, açıklama sözlüğü farklıydı. Bu yeniden çalıştırmanın çıktıları depoda değil, yalnızca bu makinede bulunur.
- **Neden kanıtlanmadı.** Farkın, yerel ürün dosyasındaki temiz açıklama metninden geldiği düşünülüyor. Python sürümü ve `prepare_data.py` içindeki HTML temizliği (`html.parser`) olası nedenlerdir. Ancak iki ürün dosyası sütun ve değer düzeyinde karşılaştırılmadığı için kesin neden olarak sunulamaz.
- **Ekip arkadaşının bildirdiği doğrulama (09 sonrası).** Ekip arkadaşı veriyi Python 3.12.1 ile ayrı bir klasörde yeniden hazırladı. İki Parquet tablosunun satır sırası, sütunları, veri tipleri ve değerlerinin Aşama 08 arşiviyle eşleştiğini bildirdi. Bu doğrulamanın kaydı bu depoda yoktur. Kontrol yalnızca veri eşitliğini kapsar. PILOT-EXP3 ve PILOT-EXP8 için tahmin eşitliği henüz doğrulanmamıştır.
- **EXP6 için betik desteği gerekir.** Gerekli başlık, marka ve bullet blokları bu makinedeki `data/cache_09/` altında hazırdır. Ancak `run_full_experiments.py` henüz FULL-EXP6 koşulunu içermez, `CONDITIONS` sözlüğüne eklenmesi gerekir. Blokları başka bir bilgisayarda kullanmak için README'deki `blocks` komutlarıyla yeniden üretmek gerekir.
- Başlık, marka ve bullet alanları bu farktan etkilenmedi: pilot sözlükleri arşivle aynıydı ve tahmin farkı 0'dı.

## 15. Sınırlılıklar ve önerilen sonraki adım

**Sınırlılıklar:**

- **Tek eğitim seed'i (42).** Bootstrap aralıkları yalnızca validation örneklem belirsizliğini yansıtır; optimizasyon belirsizliğini kapsamaz.
- **Bileşenler ayrıştırılamaz.** Ek alan blokları metin, sorgu–alan örtüşmesi, fark ve doluluk sinyalini birlikte ekler; bunların ayrı ayrı katkısı bu tasarımla ölçülemez.
- **Ortam farkı.** Sonuçlar Python 3.13.7 ortamında üretilmiştir. Başlık, marka ve bullet temsillerinin arşivle eşdeğerliği gösterilmiştir. Başlık sözlüğü özetindeki fark fonksiyonel olarak etkisizdir (tahmin farkı 0) ancak özet düzeyinde açıklanamamıştır. Açıklama alanındaki pilot tahmin farkının nedeni kanıtlanmamıştır (Bölüm 14).
- **Doğrudan karşılaştırılamayan ölçekler.** Pilot ile tam veri arasındaki katkılar farklı ölçeklerdedir; pilot sözlükleri, IDF'ler ve sınıf ağırlıkları kendi eğitim kümesinden öğrenilmiştir.
- **Bellek ölçümünün kapsamı.** Örnekleme 0,5 sn aralıklıdır. Daha kısa ani artışlar yalnızca işletim sisteminin tepe çalışma kümesi değerinde görünür. Bellek eşlemeli dosyalar kullanılmamıştır.
- **Hata analizinin kapsamı.** Analiz sayım ve oran düzeyindedir. Örnek düzeyinde nitel inceleme yapılmamıştır.

**Önerilen sonraki adım:**

**Aşama 10'a geçiş:**

- FULL-EXP3, EXP4, EXP7 ve EXP8'den önce, doğrulanmış veri `data/processed/` altına konup PILOT-EXP3 ve PILOT-EXP8 yeniden çalıştırılacak. Tahminler Aşama 08 arşiviyle example_id üzerinden karşılaştırılacak. İki deneyde de eksik veya fazla kayıt olmaması ve tahmin farkının sıfır olması bekleniyor.
- FULL-EXP6 açıklama kullanmadığı için bu kontrolden bağımsız ilerleyebilir. Bunun için betiğe EXP6 desteği eklenmeli ve başlık, marka ve bullet blokları erişilebilir olmalı. Bloklar bu makinede hazırdır, başka bir makinede `blocks` komutlarıyla yeniden üretilir.

**Sonraki adımlar:**

1. Açıklama bloklarının çalıştırıcıya eklenmesi ve kalan koşulların (EXP3, EXP4, EXP6, EXP7, EXP8) tamamlanması.
2. Tam 2³ matrisi üzerinde, aynı sorgu grubu bootstrap'iyle ana etkilerin ve etkileşimlerin raporlanması.
3. Ana sonuçlar için en az iki ek SGD seed'iyle seed duyarlılığının ölçülmesi.

Resmî test değerlendirmesi, model seçimi tamamlanana kadar yapılmamalıdır.
