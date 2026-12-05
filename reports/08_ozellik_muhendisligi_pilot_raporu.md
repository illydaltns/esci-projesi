# Aşama 08 — Özellik mühendisliği ve pilot doğrulama

## 1. Özellik mühendisliği tasarımı

Beş koşul, kayıtlı 5.000 sorgu grubuna ait 92.928 train eşleşmesini ve 140.016 validation eşleşmesini kullanır. `example_id`, etiket ve satır sırası koşullar arasında sabittir. Her alanın seyrek bloğu bölüm başına bir kez hesaplanır. Bir koşulun birleştirilmiş train matrisi eğitimden sonra bırakılır, ardından validation matrisi kurulur. Resmî test ve tam train modeli bu akışa dahil değildir.

## 2. Oluşturulan ve değiştirilen dosyalar

- [Özellik modülü](../scripts/esci_features.py) train üzerinde fit, satır hizalı dönüşüm ve CSR blok birleştirme sağlar.
- [Pilot çalıştırıcısı](../scripts/run_feature_pilot.py) kayıtlı örnekleri okur, referans denetimini ve pilot koşullarını yürütür, sonuçları yeni bir dizine yazar.
- [Pilot çıktıları](08_pilot/) karşılaştırmalı CSV, sınıf metrikleri, karışıklık matrisleri, kimlikli tahminler, sözlükler, ayarlar ve kaynak ölçümlerini içerir.

Çalıştırma için proje kökünde `./.venv/Scripts/python.exe -X utf8 -B scripts/run_feature_pilot.py --output-dir reports/08_pilot_yeni` kullanılabilir. Çıktı dizini yeni olmalıdır.

## 3. Mevcut referansın yeniden üretim kontrolü

Yeni akış, ek alanların eğitiminden önce kaydedilmiş Balanced/A sözlük ve IDF özetlerini, train ve validation CSR matris özetlerini ve her validation örneğinin tahminini karşılaştırır. Bu denetim başarısız olursa ek alan koşulları çalıştırılmaz.

Bu çalıştırmada bütün özetler eşleşti ve **140.016 tahminde 0 fark** bulundu. Accuracy 0,6454, Macro-F1 0,3270, C Recall 0,0735, C F1 0,0949, C→E 0,7445 ve E→C 0,0105 yeniden üretildi. [Kontroller](08_pilot/checks.csv) · [Kimlikli tahminler](08_pilot/validation_predictions.csv)

## 4. Ek özellik bloklarının matematiksel tanımları

Başlık referansı `[Q, T, Q ⊙ T, |Q − T|]`. Her ek alan F için `Q_F` ve `F`, o alana özel **aynı** sözlük ve IDF ile dönüştürülür. `m_F`, temiz alan metni boşsa 0, doluysa 1. Birleştirilen blok `[F, Q_F ⊙ F, |m_F Q_F − F|, m_F]`. Son sütun ayrı bir doluluk özelliğidir. Alan açma veya kapama, diğer alanların sözlüğünü ya da bloklarını değiştirmez.

## 5. TF-IDF sözlük boyutları ve ayarları

Sözlükler yalnızca pilot train'de, sorgular ve ilgili ürün metinleri ayrı belge olarak fit edilir. Aynı metnin eşleşmelerdeki tekrarları korunur. A tokenizasyonu `(?u)\b\w\w+\b`, sözcük unigram ve bigram, `min_df=2`, `sublinear_tf=True`, L2 normalizasyonu ve float32 kullanılır. Sözlük tavanları başlık 50.000, marka 10.000, açıklama 50.000 ve bullet point 30.000. Bunlar başlangıç kapasitesidir. [Çalıştırma ayarları](08_pilot/config.json)

Bu örneklemde dört sözlük gerçek boyut olarak kendi tavanına ulaştı. Sırasıyla 200.000, 30.001, 150.001 ve 90.001 özellik sütunu üretildi. Sözlüklerin terim–sütun eşlemeleri ve IDF değerleri [başlık](08_pilot/vocabulary_title.json), [marka](08_pilot/vocabulary_brand.json), [açıklama](08_pilot/vocabulary_description.json) ve [bullet point](08_pilot/vocabulary_bullet.json) için kaydedildi. Tüm SGD koşulları arşivdeki Balanced/A parametrelerinin tamamını kullandı.

## 6. Eksik alan politikası

Boş temiz metin aynı seyrek uzayda sıfır vektörüdür. Mutlak fark için sorgu satırı dolulukla maskelenir, dolayısıyla boş alanda `|Q_F|` sinyali oluşmaz. Alanın tüm bloğu sıfırdır. Dolu ama sözlük dışı bir metinde doluluk sütunu 1 kalır ve fark bloğu sorguyu taşıyabilir. Bu, doluluk politikasının bilinçli bir sonucudur. Eksik alan nedeniyle örnek elenmez. Alanın sözcüksel katkısıyla doluluk sinyalinin katkısını bu pilot tek başına ayırmaz.

Validation'da marka 6.251 (%4,46), açıklama 70.448 (%50,31), bullet point 16.397 (%11,71) satırda boş. Marka eklenince Macro-F1 marka dolu/boş diliminde sırasıyla 0,3271 → 0,3294 ve 0,3020 → 0,3092 oldu. C F1 iki dilimde de düştü. Marka boş diliminde yalnızca 68 gerçek C var. Açıklama eklenince Macro-F1 açıklama dolu/boş diliminde sırasıyla 0,3302 → 0,3187 ve 0,3232 → 0,3202 oldu. Boş alanın satır bloğu sıfır olsa da koşulun SGD katsayıları bütün pilot train'de yeniden öğreniliyor. Bu dilim farkları betimleyicidir. [Doluluk sayımları](08_pilot/availability.csv) · [Doluluk dilimi metrikleri](08_pilot/availability_metrics.csv)

## 7. Beş pilot deneyin karşılaştırmalı sonuçları

Beş koşulda da SGD Balanced/A ayarları sabit kaldı. Δ, koşul değeri eksi referans değeridir.

| Koşul | Ek alan | Accuracy | Macro-F1 | Δ Macro-F1 | Weighted-F1 |
|---|---|---:|---:|---:|---:|
| PILOT-EXP1 | — | 0,64540 | 0,32700 | 0 | 0,60810 |
| PILOT-EXP2 | Marka | 0,63111 | 0,33115 | +0,00415 | 0,60524 |
| PILOT-EXP3 | Açıklama | 0,64818 | 0,32003 | −0,00697 | 0,60840 |
| PILOT-EXP5 | Bullet point | 0,63674 | 0,32611 | −0,00089 | 0,60510 |
| PILOT-EXP8 | Üç alan | 0,63221 | 0,32372 | −0,00328 | 0,60374 |

Marka en yüksek pilot Macro-F1'ı verdi. Açıklama accuracy'yi ve Weighted-F1'ı hafif yükseltirken Macro-F1'ı düşürdü. Üç alanlı koşulun Macro-F1'ı başlık referansının altında kaldı. [Tüm metrikler ve referans farkları](08_pilot/metrics.csv) · [Karşılaştırma grafiği](08_pilot/pilot_karsilastirma.png)

## 8. Sınıf bazlı performans

Validation destekleri her koşulda E 96.997, S 27.859, C 3.073 ve I 12.087. Precision, Recall, F1 ve destek sınıf bazında CSV'de kayıtlı. Aşağıda F1 değerleri yer alıyor.

| Koşul | E | S | C | I |
|---|---:|---:|---:|---:|
| PILOT-EXP1 | 0,7889 | 0,2032 | 0,0949 | 0,2211 |
| PILOT-EXP2 | 0,7766 | 0,2269 | 0,0878 | 0,2333 |
| PILOT-EXP3 | 0,7902 | 0,2087 | 0,0750 | 0,2062 |
| PILOT-EXP5 | 0,7815 | 0,2219 | 0,0997 | 0,2013 |
| PILOT-EXP8 | 0,7770 | 0,2263 | 0,0734 | 0,2182 |

Marka koşulunda S ve I kazanımları, E ve C kayıplarını Macro-F1'da aştı. Bullet point, C F1'ı artıran tek ek alan koşuluydu. [Sınıf metrikleri](08_pilot/class_metrics.csv)

## 9. Exact–Complement hata analizi

C→E oranı 3.073 gerçek C, E→C oranı 96.997 gerçek E üzerinden hesaplanır.

| Koşul | C Recall | C→E sayı (oran) | E→C sayı (oran) |
|---|---:|---:|---:|
| PILOT-EXP1 | %7,35 | 2.288 (%74,45) | 1.016 (%1,05) |
| PILOT-EXP2 | %7,00 | 2.217 (%72,14) | 1.136 (%1,17) |
| PILOT-EXP3 | %5,21 | 2.366 (%76,99) | 713 (%0,74) |
| PILOT-EXP5 | %8,33 | 2.202 (%71,66) | 1.212 (%1,25) |
| PILOT-EXP8 | %5,01 | 2.273 (%73,97) | 657 (%0,68) |

Marka ve bullet point, C→E'yi azaltırken E→C'yi artırdı. Marka ile C Recall düşerken bullet point ile yükseldi. Üç alanlı koşul iki hata oranını da düşürdü, ancak C Recall **%7,35 → %5,01** geriledi. Referansın C→E hatalarından 26'sı EXP8'de doğru C'ye döndü. Referansın E→C hatalarından 454'ü doğru E'ye döndü. İki yönlü hata oranları diğer yanlış sınıflara geçişler ve sınıf recall'ı ile birlikte okunmalı. [Ham ve normalize matrisler](08_pilot/confusion.csv) · [Matris grafiği](08_pilot/pilot_karisiklik.png)

## 10. Bellek ve süre ölçümleri

| Koşul | Sütun | Train nnz / MiB | Validation nnz / MiB | SGD fit (sn) | Koşulda ölçülen en yüksek sınır RSS (MiB) |
|---|---:|---:|---:|---:|---:|
| PILOT-EXP1 | 200.000 | 4.933.997 / 38,0 | 6.435.769 / 49,6 | 5,63 | 1.451 |
| PILOT-EXP2 | 230.001 | 5.617.693 / 43,2 | 7.209.928 / 55,5 | 5,46 | 1.690 |
| PILOT-EXP3 | 350.001 | 17.505.459 / 133,9 | 25.035.956 / 191,5 | 7,01 | 1.762 |
| PILOT-EXP5 | 290.001 | 24.509.616 / 187,3 | 35.475.968 / 271,2 | 17,22 | 1.842 |
| PILOT-EXP8 | 470.003 | 37.764.774 / 288,5 | 54.850.314 / 419,0 | 19,35 | 1.993 |

| Alan | TF-IDF fit train (sn) | Train transform + CSR (sn) | Validation transform + CSR (sn) |
|---|---:|---:|---:|
| Başlık | 10,65 | 5,72 | 8,55 |
| Marka | 1,83 | 1,71 | 2,43 |
| Açıklama | 28,46 | 17,36 | 25,04 |
| Bullet point | 38,37 | 24,37 | 36,00 |

Transform ölçümü, TF-IDF dönüşümü ile alanın seyrek ilişki bloklarının üretimini birlikte zamanlar. CSR belleği `data + indices + indptr` baytlarının toplamıdır. EXP8 train ve validation sparsity değerleri %99,9135 ve %99,9167. Bütün matrislerin sparsity ve bileşen ölçümleri CSV'de mevcut. Aşama sınırı RSS'nin en yüksek gözlemi yaklaşık 1,95 GiB. Fit, transform ve matris birleştirme sırasında gerçek süreç tepe belleği ölçülmedi. EXP5 train birleştirmesinde 265,25 sn'lik bir duvar saati aykırılığı kaydedildi. EXP8'in aynı adımı 0,47 sn sürdü. Aykırılığın nedeni doğrulanamadı ve süre kaydı korundu. [Matris ölçümleri](08_pilot/matrices.csv) · [Süre ve RSS](08_pilot/timings.csv)

## 11. Tam veri deneyleri için yaklaşık kaynak değerlendirmesi

Tam train 13,48 kat daha büyük. Pilot satırı başına CSR maliyeti sabit varsayılırsa tam train için başlık yaklaşık 0,50 GiB, marka eklenmiş koşul 0,57 GiB, açıklama koşulu 1,76 GiB, bullet point koşulu 2,47 GiB ve üç alanlı koşul 3,80 GiB CSR gerektirir. EXP8 validation boyutu pilot maliyetinde yaklaşık 0,41 GiB. Bu akışta bütün alan blokları iki bölüm için bellekte tutulurken bir tam train EXP8 matrisi ayrıca oluşturulursa sadece CSR dizilerinin toplamı yaklaşık **8,0 GiB** olabilir. Bu hesaba metinler, sözlükler, geçici seyrek kopyalar ve eğitim belleği dahil değildir.

Basit satır ölçeklemesi EXP8 SGD fit için yaklaşık 4,35 dakika verir. Ancak aynı yöntem başlık için 1,27 dakika verirken notebook 06'da başlığın tam train SGD fit'i **20,48 dakika** sürdü. Bu yüzden doğrusal süre tahmini tam ölçek için bütçe olarak kullanılmamalı. Pilot ölçümleri, maliyetin esas olarak açıklama ve bullet point'te toplandığını ve en pahalı koşulun kaynak denetimi gerektirdiğini gösteriyor. [Tam veri baseline ölçümü](tables/full_sure_bellek.csv) · [Pilot CSR ölçümü](08_pilot/matrices.csv)

## 12. Başarılı ve başarısız doğrulama kontrolleri

Çalıştırma günlüğünde **34 başarılı, 0 başarısız** kontrol var. Bölümler, pilot grup üyelikleri, train/validation kimlik ve etiket sırası, train-only fit politikası, boş alanlarda sıfır blok, CSR float32, sonlu değerler, ortak referans matrisi, SGD ayarları ve çıktı tahminlerinin geri okuması doğrulandı. Tüm koşullarda sıfır model uyarısı kaydedildi. Ayrı küçük kontrolde boş satır ve doluluk sütunu doğrulandı, yanlış fit bölümü ve ters satır sırası reddedildi. Notebook 01–06, ham ve işlenmiş veri, önceki tahminler ve önceki raporlar dahil 164 korunan dosyanın SHA-256 değerleri eşleşti. [Kontroller](08_pilot/checks.csv) · [Uyarılar](08_pilot/warnings.csv) · [Dosya özetleri](08_pilot/protected_sha256.csv)

## 13. Mevcut teknik sorunlar ve sınırlılıklar

Pilot tek train örneklemi ve tek tohum kullanıyor. Ek bloklar aynı anda metin, sözcük örtüşmesi, fark ve doluluk sinyali eklediği için bu bileşenlerin bireysel etkileri ayrıştırılamıyor. Sorgu gruplu güven aralıkları hesaplanmadı. Beş koşul tam faktöriyel etkileşimleri ölçmeye yetmez. Sözlük tavanları optimize edilmedi. TF-IDF dönüşümü ve CSR inşası ayrı ayrı zamanlanmadı. Daha geniş eğitim verisinde sözlük ve nnz dağılımları değişebilir. Geçici terim sözlüğü ve matris birleştirme sırasındaki tepe RAM, bu ölçümlerden belirlenemez.

## 14. Ana sekiz deneye geçme önerisi

**Özellik altyapısı ve referans eşitliği pilotta doğrulandı.** Tam faktöriyel deneyler için bu temsil sabit bir başlangıç sağlar. İlk tam ölçekli çalıştırmada en büyük koşulun tepe RSS'sini ölçmek ve gerekirse blokları diskten sırayla yüklemek veya train ve validation bloklarını ayrı yaşam döngülerinde tutmak uygun. Tek pilotta marka en yüksek Macro-F1'ı, bullet point en yüksek Complement F1'ı verdi. Sonuçlar ana hipotezler hakkında kesin bir karar vermek için yeterli değil. Bu aşamada tam veri deneyleri, alternatif model, hiperparametre araması veya resmî test değerlendirmesi çalıştırılmadı.
