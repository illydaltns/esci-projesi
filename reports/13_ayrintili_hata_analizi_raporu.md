# Aşama 13 · Ayrıntılı hata analizi

12. aşamada seçilen **FULL-EXP6** (sorgu + başlık + marka + bullet, TF-IDF + dengeli SGD) modelinin doğrulama hataları, referans **FULL-EXP1** (sorgu + başlık) ile karşılaştırılarak incelendi. Analiz yalnızca kayıtlı doğrulama tahminlerini kullanır ([10_full/validation_predictions.csv](10_full/validation_predictions.csv)). Yeni model eğitilmedi, resmî test etiketleri okunmadı. Güven aralıkları 7.489 sorgu grubu üzerinden 2.000 eşleştirilmiş bootstrap tekrarıyla (seed 42) hesaplandı.

Komut: `python -B scripts/stage13_error_analysis.py` · Çıktılar: [13_errors/](13_errors/)

## 1. Genel tablo

| Sınıf | Destek | FULL-EXP1 F1 | FULL-EXP6 F1 | FULL-EXP6 precision | FULL-EXP6 recall |
|---|---:|---:|---:|---:|---:|
| E | 96.997 | 0,7970 | 0,7880 | 0,7712 | 0,8057 |
| S | 27.859 | 0,2750 | 0,3038 | 0,3704 | 0,2575 |
| C | 3.073 | 0,2204 | 0,2323 | 0,1802 | 0,3267 |
| I | 12.087 | 0,2990 | 0,3155 | 0,2965 | 0,3371 |

FULL-EXP6'nın gerçek sınıfa göre normalize karışıklık matrisi:

| Gerçek \ Tahmin | E | S | C | I |
|---|---:|---:|---:|---:|
| E | **%80,6** | %10,2 | %3,1 | %6,1 |
| S | %58,3 | **%25,8** | %3,5 | %12,4 |
| C | %48,5 | %9,3 | **%32,7** | %9,6 |
| I | %45,1 | %16,4 | %4,8 | **%33,7** |

Hataların baskın yönü azınlık sınıflarından **E'ye doğrudur**: S'nin %58'i, C'nin %48'i ve I'nın %45'i E olarak tahmin edildi. C sınıfı tüm verinin yalnızca %2,2'sidir. Gerçek C'lerin 1.004'ü doğru, 1.489'u E olarak tahmin edildi. [Ham matris](13_errors/confusion_FULL-EXP6.csv) · [Normalize matris](13_errors/confusion_FULL-EXP6_normalized.csv) · [Sınıf metrikleri](13_errors/class_metrics.csv)

**FULL-EXP1 → FULL-EXP6 geçişleri.** Modelin 5.473 hatayı düzelttiği, 6.807 doğru tahmini ise bozduğu görüldü. Net kayıp E sınıfından gelir (2.418 düzeltilen, 5.479 bozulan). S ve I sınıflarında net kazanç vardır (S: +1.202, I: +507). C sınıfında 162 düzeltme ve 144 bozulma ile net +18 doğru vardır. Accuracy'deki 0,95 puanlık düşüş ile Macro-F1'deki 1,21 puanlık artış bu yeniden dağılımın sonucudur. [Geçiş tablosu](13_errors/transitions.csv)

## 2. 2³ tasarımında alan etkileri ve güven aralıkları

Sekiz koşulun tamamı aynı doğrulama kümesinde bulunduğundan, her alanın **ana etkisi** (alan açık dört koşulun ortalaması eksi kapalı dört koşulun ortalaması) ve **ikili etkileşimler** hesaplandı. Değerler yüzde puandır; kalın değerlerin %95 aralığı sıfırı içermez.

| Etki | Macro-F1 | C F1 | C → E | E → C | Accuracy |
|---|---:|---:|---:|---:|---:|
| Marka | **+0,42** [0,19; 0,63] | −0,23 [−0,73; 0,27] | **−1,29** [−2,24; −0,39] | −0,05 [−0,13; 0,03] | **−0,51** |
| Açıklama | **+0,18** [0,03; 0,33] | +0,45 [−0,01; 0,91] | **+1,02** [0,25; 1,76] | **−0,22** [−0,28; −0,17] | **+0,37** |
| Bullet | **+0,53** [0,31; 0,76] | **+0,99** [0,29; 1,67] | **−1,77** [−2,75; −0,77] | **−0,13** [−0,21; −0,05] | −0,02 |
| Marka × Açıklama | −0,05 | −0,18 | **+0,50** | +0,03 | **+0,12** |
| Marka × Bullet | **−0,32** | **−0,55** | **−0,79** | **+0,35** | +0,01 |
| Açıklama × Bullet | **−0,21** | −0,25 | **+0,81** | **+0,05** | **+0,30** |

Bulgular:

- **Bullet en güçlü alandır.** Macro-F1, C F1, C → E ve E → C'nin dördünü birden anlamlı yönde iyileştiren tek alandır.
- **Marka**, C → E hatasını azaltır ve Macro-F1'i artırır ancak C F1 üzerinde anlamlı etkisi yoktur ve accuracy'yi düşürür.
- **Açıklama** accuracy'yi ve E → C'yi iyileştirir ama **C → E hatasını artırır**: uzun açıklama metni C ürünlerini sorguyla daha "benzer" gösteriyor.
- **Etkileşimler negatif ya da çatışmalıdır.** Marka ve bullet birlikteyken Macro-F1 ve C F1 kazancı tek tek eklemelerin toplamından küçüktür (alanlar kısmen aynı bilgiyi taşır). Buna karşın Marka × Bullet etkileşimi C → E'yi ek olarak azaltır; FULL-EXP6'nın en düşük C → E'ye (%48,5) sahip olmasının nedeni budur.
- Referansa göre ikili farklarda FULL-EXP6: Macro-F1 **+1,21** [0,83; 1,57], C F1 **+1,19** [0,22; 2,09], C → E **−4,36** [−5,83; −2,93], E → C **−0,25** [−0,38; −0,13], accuracy **−0,95** [−1,20; −0,71].

[Tüm aralıklar](13_errors/bootstrap_ci.csv)

## 3. Hataların yoğunlaştığı dilimler

Dilimler ham alanlardan hesaplandı: ham başlık, ham marka, ham doluluk bayrakları ve train'deki ürün kimlikleri. Temizlenmiş metin sütunları kullanılmadı.

| Dilim | Gerçek C | C → E (EXP1 → EXP6) | C recall (EXP1 → EXP6) | Macro-F1 (EXP6) |
|---|---:|---:|---:|---:|
| Başlıkta aksesuar/uyumluluk ipucu **yok** | 1.088 | %62,4 → %56,4 | %13,3 → %16,0 | 0,385 |
| Başlıkta ipucu **var** | 1.985 | %47,6 → %44,1 | %42,4 → %41,8 | 0,416 |
| Sorgu sözcüklerinin başlıktaki payı (0,5; 1) | 613 | %63,0 → %60,5 | %25,8 → %24,5 | 0,366 |
| Pay = 1 (tüm sorgu sözcükleri başlıkta) | 722 | %52,1 → %48,9 | %44,6 → %45,8 | 0,363 |
| Pay = 0 | 454 | %50,4 → %43,6 | %25,8 → %27,1 | 0,387 |
| Ürün train'de görülmemiş | 1.889 | %54,8 → %51,0 | %31,7 → %31,1 | 0,386 |
| Ürün train'de görülmüş | 1.184 | %49,7 → %44,4 | %32,7 → %35,2 | 0,442 |
| Zor sorgular (`small_version` = 1) | 2.066 | %49,4 → %45,6 | %34,3 → %34,6 | 0,401 |
| Kolay sorgular (`small_version` = 0) | 1.007 | %59,9 → %54,2 | %27,5 → %28,8 | 0,378 |

İpucu kelimeleri: *for, compatible, fits, replacement, refill, accessory, case, cover, charger, adapter, holder, mount, stand, strap, band, cable, filter, part(s)*.

- **Model C'yi büyük ölçüde başlıktaki kalıplardan tanıyor.** İpucu kelimesi varken C recall %42, yokken %16'dır. Kelime ipucu taşımayan C ürünlerinin %56'sı E olarak tahmin ediliyor.
- **Kısmi sözcük örtüşmesi en zor bölgedir.** Sorgu sözcüklerinin yarıdan fazlası ama tamamı değil başlıkta geçtiğinde C → E %60'ı aşar. Bu ürünler sorgudaki ürünle aynı aileden ama farklı türdendir (ör. aynı markanın başka parçası).
- **Görülmemiş ürünlerde** C → E daha yüksek ve FULL-EXP6'nın C recall kazancı yalnızca görülmüş ürünlerde ortaya çıkıyor; ek alanların bir kısmı ürün kimliğine yakın bilgi taşıyor olabilir.
- E → C yönünde de aynı kalıp görülür: başlıkta ipucu olan E ürünlerinde E → C %5,0, olmayanlarda %1,8'dir.

![C hataları dilimleri](13_errors/c_hatalari_dilimler.png)

[Tüm dilimler](13_errors/slices.csv)

**Sorgu grupları.** 7.489 grubun 1.041'inde en az bir gerçek C var. FULL-EXP6 hatalarının %50'si 1.539 grupta (%20,5), %80'i 3.232 grupta toplanıyor. 1.210 grupta hiç hata yok, 90 grupta tüm tahminler yanlış. [Ayarlar ve özet](13_errors/config.json)

## 4. Örnek düzeyinde nitel inceleme

FULL-EXP6 tahminlerinden seed 42 ile rastgele 40 C → E, 20 E → C ve karşılaştırma için 20 doğru C örneği seçildi. Örnekler tek inceleyici tarafından elle kategorilere ayrıldı; kategoriler yorumdur, etiket değildir. [Örnekler ve kategoriler](13_errors/samples_annotated.csv)

**C → E (40 örnek):**

| Kategori | Sayı | Örnek |
|---|---:|---|
| Uyumluluk ifadeli aksesuar/parça; ifade olmasına rağmen E | 17 | "nuc compute module" → *Timetec 8GB DDR4 SODIMM for Intel NUC* |
| Aynı alan/markadan eşlikçi ürün, ipucu kelimesi yok | 12 | "kastking centron spinning reel fishing rod" → *KastKing Crixus Baitcasting Reels* |
| İlişki dünya bilgisi gerektiriyor, sözcük örtüşmesi zayıf | 7 | "heineken beer" → *Mini Kegerator & Dispenser* |
| Etiket tartışmalı (ürün sorguyu doğrudan karşılıyor gibi) | 4 | "apple watch band 44mm steel" → *Stainless Steel Strap compatible with Apple Watch 44mm* |

**E → C (20 örnek):** 15'inin başlığında ipucu kelimesi var. Bu örneklerin çoğunda sorgu zaten bir aksesuar istiyor ("mounts for outdoor nest camera", "chair cover", "ammo labels"); model "for / cover / holder" kalıbını gördüğünde ürünü tamamlayıcı sayıyor.

**Doğru C (20 örnek):** 17'sinin başlığında ipucu kelimesi var; tipik örnek "airpods" → *AirPods Case Cover*.

## 5. Yorum

1. **Ek alanlar hatayı azaltıyor ama yapısını değiştirmiyor.** C ürünlerinin yarıya yakını hâlâ E olarak sınıflandırılıyor. Torba-sözcük gösterimi "sorgudaki ürünün kendisi" ile "o ürüne yönelik aksesuar" arasındaki ilişkiyi yalnızca yüzeydeki kalıplardan yakalayabiliyor.
2. **Baskın sinyal başlıktaki ipucu kelimeleridir.** Model hem doğru C'leri hem de E → C hatalarını büyük ölçüde aynı kelimelerle üretiyor. Bu, sorgunun bir aksesuar mı yoksa ana ürün mü istediğini ayırt eden bir özelliğin eksik olduğunu gösterir.
3. **Etiket gürültüsü küçük ama vardır.** İncelenen C → E örneklerinin onda biri tartışmalıdır; C sınıfı için ulaşılabilir üst sınırı düşürür.
4. **Önerilen sonraki iyileştirmeler** (bu projenin kapsamı dışında): sorgu niyeti özellikleri (sorguda aksesuar kelimesi olup olmadığı), sorgu–başlık arasında "for X" yapısının X ile sorgu eşleşmesi, ürün türü/kategori bilgisi ve cümle düzeyinde bağlam kuran çapraz kodlayıcı (cross-encoder) modeller.

## 6. Sınırlılıklar

- Analiz doğrulama kümesindedir; dilim sonuçları model seçimiyle aynı veride hesaplandığı için keşifseldir.
- İpucu kelime listesi elle seçildi ve optimize edilmedi.
- Nitel inceleme 80 örnek ve tek inceleyiciyle sınırlıdır.
- Dilim analizinde birden çok karşılaştırma yapıldı; dilim farkları için ayrıca güven aralığı hesaplanmadı. Güven aralıkları yalnızca Bölüm 2'deki etkiler için verilmiştir.
- Bu makinedeki `data/processed/us_products_prepared.parquet` kopyası arşivden farklı bir dosya özetine sahiptir (09 raporu, Bölüm 13). Analiz yalnızca ham sütunları (başlık, marka, doluluk bayrakları) kullandığından bu fark sonuçları etkilemez.
