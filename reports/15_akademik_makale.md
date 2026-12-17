# E-Ticaret Aramalarında Ürün Bilgilerinin İlgililik Sınıflandırmasına ve Exact–Complement Ayrımına Etkisi

**Yazarlar:** _[ekip üyelerinin adları]_ · **Ders:** Veri Madenciliği · **Tarih:** Aralık 2026

## Özet

Amazon Shopping Queries (ESCI) veri setinin ABD pazarındaki büyük sürümünde, sorgu–ürün eşleşmelerini Exact (E), Substitute (S), Complement (C) ve Irrelevant (I) olarak sınıflandıran bir TF-IDF + dengeli SGD modeli kurduk. Sorgu ve başlığa ek olarak marka, açıklama ve madde madde ürün özelliklerinin (bullet) katkısını 1.253.047 eğitim ve 140.016 doğrulama eşleşmesinde tam faktöriyel bir 2³ tasarımla ölçtük. Sorgu + başlık referansının Macro-F1 değeri 0,3978 iken en iyi koşul olan sorgu + başlık + marka + bullet 0,4099'a ulaştı (+1,21 puan, %95 GA [0,83; 1,57]). Bu koşul, gerçek tamamlayıcı ürünlerin E olarak sınıflandırılma oranını %52,8'den %48,5'e indirdi (−4,36 puan, [−5,83; −2,93]). Ana etki analizinde bullet, Macro-F1, Complement F1 ve iki yönlü Exact–Complement hatasının dördünü birden anlamlı biçimde iyileştiren tek alan oldu. Açıklama alanı ise Complement → Exact hatasını artırdı. Complement Naive Bayes, Histogram Gradient Boosting ve LinearSVC aynı alanlarla SGD'nin altında kaldı; SGD için yapılan sınırlı `alpha`/`loss` araması da referans ayarı değiştirmedi. Hata analizi, modelin tamamlayıcı ürünleri büyük ölçüde başlıktaki "for / compatible / case" gibi kalıplardan tanıdığını, bu kalıbı taşımayan C ürünlerinin %56'sının E olarak tahmin edildiğini gösterdi. Resmî test bölümünde (425.762 eşleşme) seçilen model referansı Macro-F1'de +1,22 puan [1,02; 1,42] geçti (0,3922 → 0,4044) ve C → E oranını %56,0'dan %52,6'ya indirdi; doğrulama bulguları testte tekrarlandı.

**Anahtar kelimeler:** ürün arama, ilgililik sınıflandırması, ESCI, TF-IDF, sınıf dengesizliği, hata analizi

## 1. Giriş

E-ticaret aramasında bir ürünün sorguyla "ilgili" olması tek boyutlu değildir. Bir telefon kılıfı "iPhone 11" sorgusu için alakasız değildir ama kullanıcının aradığı ürün de değildir. ESCI veri seti [1] bu ayrımı dört sınıfla etiketler: sorguyu tam karşılayan (Exact), yerine kullanılabilecek (Substitute), sorgudaki ürünle birlikte kullanılan (Complement) ve ilgisiz (Irrelevant). Complement sınıfı verinin yalnızca %2'sini oluşturur ve sözcük düzeyinde Exact ürünlere çok benzer; bu nedenle iki sınıfın karıştırılması hem sıralama kalitesi hem de çapraz satış önerileri açısından maliyetlidir.

Bu çalışmada, ürün kataloğundaki ek metin alanlarının bu ayrıma katkısını, açıklanabilir ve büyük veride eğitilebilir bir doğrusal modelle sistematik olarak inceledik. Araştırma sorularımız:

- **RQ1.** Ek ürün bilgileri genel sınıflandırma performansını artırıyor mu?
- **RQ2.** Marka, açıklama ve bullet alanlarından hangisi daha fazla katkı sağlıyor?
- **RQ3.** Ek alanlar Exact–Complement karışıklıklarını azaltıyor mu?
- **RQ4.** Farklı model algoritmaları sınıflandırma performansını nasıl değiştiriyor?

Katkılarımız: (i) 1,25 milyon eğitim örneğinde sekiz alan koşulunun tamamının sorgu grubu düzeyinde eşleştirilmiş bootstrap ile karşılaştırılması ve alan ana etkileri ile etkileşimlerinin raporlanması; (ii) bellek sınırlı bir dizüstü bilgisayarda, scikit-learn ile sözlük ve IDF bakımından birebir aynı sonucu veren disk tabanlı bir TF-IDF uygulaması; (iii) Exact–Complement hatalarının dilim ve örnek düzeyinde incelenmesi; (iv) tüm deneylerin kayıtlı tahminler, dosya özetleri ve çalıştırma günlükleriyle yeniden üretilebilir biçimde arşivlenmesi.

## 2. İlgili çalışmalar

ESCI veri seti, KDD Cup 2022 kapsamında sorgu–ürün sıralaması, dört sınıflı ESCI sınıflandırması ve ikame tespiti görevleriyle yayımlandı [1]. Yarışmanın üst sıralarındaki çözümler büyük önceden eğitilmiş dil modellerine dayalı çapraz kodlayıcılar kullandı; bu yaklaşım sorgu ve ürün metnini birlikte işleyerek bağlamsal ilişkiyi modelleyebilir [2]. Bizim çalışmamız bu modellerle rekabet etmek yerine, ürün alanlarının katkısını sade ve denetlenebilir bir temsil üzerinde ayrıştırmayı amaçlar.

Metin sınıflandırmada TF-IDF ağırlıklandırması [3] ile doğrusal modeller güçlü ve ölçeklenebilir referanslardır. Stokastik gradyan inişi büyük seyrek veride lojistik regresyon ve doğrusal SVM eğitimini mümkün kılar [4]. Dengesiz sınıflarda ters frekansla sınıf ağırlıklandırma yaygın bir yaklaşımdır [5, 6]. Karşılaştırmada kullandığımız Complement Naive Bayes dengesiz metin sınıflarına yönelik geliştirilmiştir [7]; LinearSVC LIBLINEAR'a [8], Histogram Gradient Boosting ise LightGBM'deki histogram tabanlı ağaç yaklaşımına [9] dayanır. Sorgu kümelerinin bağımlılığını korumak için güven aralıklarını grup düzeyinde yeniden örnekleyen bootstrap [10] ile hesapladık.

## 3. Veri

ESCI'nin büyük sürümünden ABD pazarı eşleşmeleri kullanıldı. Resmî train bölümü, aynı normalize sorguyu veya bağlantılı sorguları paylaşan eşleşmeler aynı grupta kalacak şekilde sorgu gruplarına ayrıldı; grupların %10'u doğrulama için ayrıldı (seed 42). Resmî test bölümü korunarak model seçimi tamamlanana kadar değerlendirmeye kapatıldı.

| Bölüm | Eşleşme | Sorgu grubu | Ürün | E | S | C | I |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 1.253.047 | 67.399 | 901.890 | %69,69 | %19,66 | %2,08 | %8,57 |
| Doğrulama | 140.016 | 7.489 | 130.305 | %69,28 | %19,90 | %2,19 | %8,63 |
| Resmî test | 425.762 | — | — | — | — | — | — |

Train ile doğrulama arasında sorgu kimliği, normalize sorgu ve sorgu grubu kesişimi sıfırdır; iki bölümün 49.554 ürünü ortaktır. Train'de marka %95,4, bullet %88,2, açıklama %49,7 oranında doludur. Metinler HTML çözümlemesi, etiket temizliği ve boşluk sadeleştirmesiyle temizlendi; boş alanlar silinmedi, sıfır vektör ve ayrı bir doluluk göstergesiyle temsil edildi.

## 4. Yöntem

### 4.1 Temsil

Her alan için sözcük uni+bigramlarıyla TF-IDF öğrenildi (`min_df=2`, `sublinear_tf`, L2 normu, float32, token kalıbı `(?u)\b\w\w+\b`). Sözlük tavanları başlık için 50.000, marka için 10.000, açıklama için 50.000 ve bullet için 30.000'dir. Sorgu ve başlık ortak bir sözlükle temsil edildi ve dört blok oluşturuldu: `[Q, T, Q⊙T, |Q−T|]` (200.000 sütun). Ek her alan F için `[F, Q_F⊙F, |m_F·Q_F − F|, m_F]` blokları eklendi; burada Q_F sorgunun o alanın sözlüğündeki temsili, m_F alanın doluluk göstergesidir. Tüm dönüşümler yalnızca train verisinde öğrenildi.

### 4.2 Sınıflandırıcı

Ana model `SGDClassifier(loss="log_loss", penalty="l2", alpha=1e-5, max_iter=30, tol=1e-3, class_weight="balanced", random_state=42)` olarak sabitlendi. Sınıf ağırlıkları train sınıf frekanslarından hesaplandı (E 0,359; S 1,271; C 12,024; I 2,917).

### 4.3 Ön deneyler

92.928 örneklik sabit bir pilot örneklemde: ağırlıksız SGD Macro-F1 0,2797 ve C recall %0,55 verirken dengeli ağırlık bunları 0,3270 ve %7,35'e çıkardı. Tek karakterli parçaları tutan alternatif token kalıbı (0,3298) anlamlı bir fark yaratmadığından A kalıbı korundu. Aynı ayarlarla tam train'e geçmek Macro-F1'i 0,3270'ten 0,3978'e, C recall'ı %7,35'ten %32,09'a yükseltti.

### 4.4 Deney tasarımı ve değerlendirme

Sorgu ve başlık tüm koşullarda sabit tutularak üç ek alanın var/yok düzeyleri sekiz koşul (EXP1–EXP8) oluşturdu. Birincil ölçüt Macro-F1'dir. İkincil ölçütler Complement F1, C → E oranı (paydası gerçek C) ve E → C oranı (paydası gerçek E) ile accuracy'dir. Farklar için %95 güven aralıkları, 7.489 doğrulama sorgu grubundan 2.000 kez yerine koyarak yeniden örnekleyen eşleştirilmiş bootstrap ile hesaplandı. Alan ana etkileri, ilgili alanın açık olduğu dört koşulun ortalamasından kapalı olduğu dört koşulun ortalamasının çıkarılmasıyla elde edildi.

### 4.5 Uygulama

Bullet ve açıklama alanlarında scikit-learn'ün TF-IDF fit'i yaklaşık 9 GiB bellek gerektirdiğinden, terim sayımlarını diske bölen ve kesimdeki eşitlikleri scikit-learn ile aynı biçimde çözen bir uygulama geliştirildi. Bu uygulama pilotta, train'in %20'sinde ve tam başlık alanında scikit-learn ile bayt düzeyinde aynı sözlük ve IDF'yi üretti. Seyrek matrisler diske yazılıp eğitimde belleğe eşlendi. EXP1, EXP2 ve EXP5 Python 3.13.7, diğer koşullar Python 3.12.1 ile (scikit-learn 1.9.1) çalıştırıldı. Başlık ve marka temsilleri iki ortamda bayt düzeyinde aynıdır. Bullet sözlüğünde 7 terimlik bir fark oluştu; EXP5 yeni ortamda yeniden eğitildiğinde 140.016 tahminin 37'si değişti ve Macro-F1 farkı 0,0001'in altında kaldı.

## 5. Sonuçlar

### 5.1 Alan koşulları (RQ1–RQ3)

| Koşul | Alanlar | Accuracy | Macro-F1 | C F1 | C → E | E → C |
|---|---|---:|---:|---:|---:|---:|
| EXP1 | sorgu + başlık | 0,6552 | 0,3978 | 0,2204 | %52,81 | %3,35 |
| EXP2 | + marka | 0,6498 | 0,4062 | 0,2256 | %52,07 | %2,89 |
| EXP3 | + açıklama | 0,6557 | 0,4028 | 0,2293 | %52,78 | %3,02 |
| EXP4 | + marka + açıklama | 0,6506 | 0,4091 | 0,2305 | %52,52 | %2,67 |
| EXP5 | + bullet | 0,6529 | 0,4090 | 0,2385 | %51,29 | %2,79 |
| **EXP6** | **+ marka + bullet** | 0,6456 | **0,4099** | 0,2323 | **%48,45** | %3,09 |
| EXP7 | + açıklama + bullet | **0,6573** | 0,4086 | **0,2421** | %52,36 | **%2,62** |
| EXP8 | + üç alan | 0,6547 | 0,4097 | 0,2326 | %51,03 | %2,92 |

**RQ1.** Ek alan içeren yedi koşulun tamamı referansın Macro-F1 değerini anlamlı biçimde aştı (en küçük fark EXP3: +0,50 puan [0,26; 0,73]). Ancak kazanç sınırlıdır: en iyi koşul referansı 1,21 puan geçti ve ek alanlar accuracy'yi çoğu koşulda biraz düşürdü. Accuracy'deki düşüş, modelin baskın E sınıfından S ve I sınıflarına tahmin kaydırmasından kaynaklanır.

**RQ2.** Ana etkiler (yüzde puan, %95 GA):

| Alan | Macro-F1 | C F1 | C → E | E → C |
|---|---:|---:|---:|---:|
| Marka | +0,42 [0,19; 0,63] | −0,23 [−0,73; 0,27] | −1,29 [−2,24; −0,39] | −0,05 [−0,13; 0,03] |
| Açıklama | +0,18 [0,03; 0,33] | +0,45 [−0,01; 0,91] | +1,02 [0,25; 1,76] | −0,22 [−0,28; −0,17] |
| Bullet | +0,53 [0,31; 0,76] | +0,99 [0,29; 1,67] | −1,77 [−2,75; −0,77] | −0,13 [−0,21; −0,05] |

En fazla katkıyı bullet sağladı; marka ikinci, açıklama üçüncü sırada yer aldı. Alanlar arasındaki ikili etkileşimler Macro-F1 için negatiftir (marka × bullet −0,32, açıklama × bullet −0,21): alanlar kısmen aynı bilgiyi taşıdığından birlikte kullanıldığında katkılar toplanmaz. Pilot ölçekte (92.928 örnek) bullet Macro-F1'i hafifçe düşürüyordu; tam veride en güçlü alan olması, alan katkılarının küçük örneklemden güvenilir tahmin edilemediğini gösterir.

**RQ3.** Ek alanlar Exact–Complement karışıklığını azalttı ama ortadan kaldırmadı. En düşük C → E oranı EXP6'da %48,45'tir (referansa göre −4,36 puan); bu koşulda E → C de 0,25 puan azaldı. Marka ve bullet C → E'yi düşürürken açıklama bu oranı artırdı. En yüksek C F1 açıklama + bullet koşulunda (0,2421) elde edildi.

### 5.2 Model karşılaştırması (RQ4)

EXP6'nın alanlarıyla (sorgu, başlık, marka, bullet) üç alternatif model denendi:

| Model | Accuracy | Macro-F1 | C F1 | C → E | Eğitim süresi |
|---|---:|---:|---:|---:|---:|
| TF-IDF + SGD (EXP6) | 0,6456 | **0,4099** | **0,2323** | %48,45 | 130 sn |
| TF-IDF + LinearSVC | 0,6030 | 0,3763 | 0,1683 | %49,72 | 10.250 sn |
| Özet özellikler + Histogram Gradient Boosting | 0,4238 | 0,3129 | 0,0735 | %24,93 | 27 sn |
| TF-IDF + Complement Naive Bayes | 0,3579 | 0,2796 | 0,1067 | %11,45 | 15 sn |

Üç alternatifin Macro-F1 farkı da sıfırı içermeyen güven aralıklarıyla SGD'nin altındadır (LinearSVC −3,36 [−3,95; −2,75]). Complement NB ve HGB'nin düşük C → E değerleri, C sınıfını aşırı tahmin etmelerinin (C recall %70 ve %38) sonucudur ve düşük C precision ile birlikte gelir. SGD için `loss ∈ {log_loss, hinge}` ve `alpha ∈ {1e-6, 1e-5, 1e-4}` üzerinde yapılan arama referans ayarı değiştirmedi; beş alternatifin hepsi daha düşük Macro-F1 verdi (0,3627–0,3921). Bu nedenle EXP6 ve referans ayarları nihai model olarak seçildi.

### 5.3 Hata analizi

Seçilen modelde hataların baskın yönü azınlık sınıflarından E'ye doğrudur: S'nin %58'i, C'nin %48'i ve I'nın %45'i E olarak tahmin edildi. Başlıkta aksesuar veya uyumluluk ifadesi (*for, compatible, case, cover, replacement…*) bulunan C ürünlerinde C recall %41,8 iken bu ifadeler bulunmayanlarda %16,0'dır. Sorgu sözcüklerinin yarıdan fazlasının ama tamamının değil başlıkta geçtiği ürünlerde C → E %60,5'e çıkar; bunlar genellikle sorgudaki ürünle aynı aileden farklı ürünlerdir. 40 rastgele C → E örneğinin elle incelenmesinde 17'si uyumluluk ifadeli aksesuar, 12'si aynı alandan ipucu kelimesi taşımayan eşlikçi ürün, 7'si dünya bilgisi gerektiren ilişki (ör. "heineken beer" → bira fıçısı soğutucusu) ve 4'ü tartışmalı etiket olarak sınıflandırıldı. E → C hatalarının çoğu, sorgunun kendisi bir aksesuar istediğinde (ör. "mounts for outdoor nest camera") ortaya çıktı. Model "aksesuar kalıbı"nı öğrenmiş, ancak sorgunun aksesuar mı ana ürün mü istediğini ayırt edememektedir.

## 6. Resmî test sonuçları

Seçilen model (EXP6) ve referans (EXP1), train üzerinde öğrenilmiş vektörleştiriciler ve kayıtlı model katsayılarıyla resmî test bölümünde (425.762 eşleşme, 22.458 sorgu) tek bir kez değerlendirildi. Değerlendirmeden önce aynı akışın doğrulama tahminlerini arşivle 0 farkla ürettiği doğrulandı.

| Model | Accuracy | Macro-F1 | Weighted-F1 | C F1 | C → E | E → C |
|---|---:|---:|---:|---:|---:|---:|
| EXP1 | 0,6246 | 0,3922 | 0,6003 | 0,2147 | %56,04 | %3,36 |
| **EXP6** | 0,6176 | **0,4044** | **0,6048** | **0,2221** | **%52,56** | **%3,22** |
| Fark (%95 GA) | −0,71 [−0,85; −0,56] | +1,22 [1,02; 1,42] | | +0,74 [0,24; 1,26] | −3,48 [−4,31; −2,70] | −0,14 [−0,21; −0,07] |

Farklar yüzde puandır ve test sorgu grupları üzerinden 2.000 eşleştirilmiş bootstrap tekrarıyla hesaplanmıştır. Tüm farkların güven aralığı sıfırı dışlar ve yönleri doğrulamadakiyle aynıdır. Mutlak değerler doğrulamaya göre biraz daha düşüktür (EXP6 Macro-F1 0,4099 → 0,4044); test bölümünde E sınıfının payı daha düşük (%65,1), S, C ve I sınıflarının payı daha yüksektir. Gerçek 10.922 tamamlayıcı ürünün 3.121'i doğru, 5.741'i Exact olarak sınıflandırıldı.

## 7. Tartışma

Sonuçlar üç noktada özetlenebilir. Birincisi, yapılandırılmış ürün alanlarının etkisi gerçek ama küçüktür; ilgililik sinyalinin büyük kısmı zaten başlıkta bulunmaktadır. İkincisi, alanlar aynı yönde çalışmaz: kısa ve yoğun bullet metni Complement ayrımına yardım ederken uzun ve serbest açıklama metni C ürünlerini sorguyla daha benzer gösterip C → E hatasını artırır. Bu, "daha fazla metin her zaman daha iyidir" varsayımının ilgililik sınıflandırmasında geçerli olmadığını gösterir. Üçüncüsü, torba-sözcük temsiliyle çalışan doğrusal model, tamamlayıcılık ilişkisini yüzeysel kalıplardan öğrenir. Hata analizinin işaret ettiği iki eksik bilgi, sorgunun niyetine (aksesuar mı ana ürün mü) ve "X için Y" yapısındaki X'in sorguyla eşleşmesine dair özelliklerdir. Bağlamı birlikte modelleyen çapraz kodlayıcılar [2] bu iki bilgiyi örtük olarak yakalayabilir.

## 8. Sınırlılıklar

- Tüm modeller tek bir eğitim tohumuyla (42) eğitildi; güven aralıkları yalnızca doğrulama örneklem belirsizliğini yansıtır.
- Alan blokları metin, sorgu–alan örtüşmesi, fark ve doluluk sinyalini birlikte ekler; bu bileşenlerin ayrı katkısı ölçülmedi.
- Hiperparametre araması yalnızca SGD'nin `alpha` ve `loss` parametreleriyle sınırlıydı; sözlük tavanları optimize edilmedi.
- HGB, seyrek TF-IDF yerine 32 özet özellik kullandığından model ve temsil farkı birlikte ölçüldü.
- Model seçimi ve hata analizi aynı doğrulama bölümünde yapıldı; tarafsız performans tahmini Bölüm 6'daki tek seferlik test değerlendirmesidir.
- Test değerlendirmesinde kullanılan ürün dosyası arşivle aynı özete sahip değildir; seçilen modelin kullandığı alanların doğrulama blokları arşivle bayt düzeyinde aynıdır.
- Nitel inceleme 80 örnek ve tek inceleyiciyle sınırlıdır.

## 9. Sonuç

ESCI veri setinde ürün alanlarının ilgililik sınıflandırmasına etkisini 1,25 milyon eğitim örneğiyle tam faktöriyel bir tasarımda ölçtük. Bullet alanı en tutarlı katkıyı sağladı; marka ve bullet birlikte en yüksek Macro-F1'i (doğrulamada 0,4099, resmî testte 0,4044) ve en düşük Complement → Exact hatasını verdi; referansa göre kazanç resmî testte de anlamlı kaldı. Açıklama alanı ise bu hatayı artırdı. TF-IDF + dengeli SGD, denenen alternatif modellerden daha iyi performans gösterdi. Tamamlayıcı ürünlerin yaklaşık yarısının hâlâ tam eşleşme olarak sınıflandırılması, sorgu niyetini ve ürünler arası kullanım ilişkisini modelleyen özelliklere ihtiyaç olduğunu göstermektedir.

## Yeniden üretilebilirlik

Kod, ayarlar, kayıtlı tahminler, modeller, dosya özetleri ve çalıştırma günlükleri proje deposundadır. Aşama raporları: [08](08_ozellik_muhendisligi_pilot_raporu.md), [09](09_tam_veri_alan_deneyleri_raporu.md), [10](10_tam_veri_alan_deneyleri_raporu.md), [11](11_daha_guclu_modeller_raporu.md), [12](12_sgd/rapor.md), [13](13_ayrintili_hata_analizi_raporu.md), [14](14_nihai_test_raporu.md). Deney protokolü: [docs/deney_protokolu.md](../docs/deney_protokolu.md).

## Kaynaklar

1. C. K. Reddy, L. Màrquez, F. Valero, N. Rao, H. Zaragoza, S. Bandyopadhyay, A. Biswas, A. Xing, K. Subbian. *Shopping Queries Dataset: A Large-Scale ESCI Benchmark for Improving Product Search.* arXiv:2206.06588, 2022.
2. R. Nogueira, K. Cho. *Passage Re-ranking with BERT.* arXiv:1901.04085, 2019.
3. G. Salton, C. Buckley. *Term-weighting approaches in automatic text retrieval.* Information Processing & Management, 24(5), 513–523, 1988.
4. L. Bottou. *Large-scale machine learning with stochastic gradient descent.* Proceedings of COMPSTAT 2010, 177–186.
5. G. King, L. Zeng. *Logistic regression in rare events data.* Political Analysis, 9(2), 137–163, 2001.
6. F. Pedregosa ve ark. *Scikit-learn: Machine learning in Python.* Journal of Machine Learning Research, 12, 2825–2830, 2011.
7. J. D. M. Rennie, L. Shih, J. Teevan, D. R. Karger. *Tackling the poor assumptions of naive Bayes text classifiers.* ICML 2003, 616–623.
8. R.-E. Fan, K.-W. Chang, C.-J. Hsieh, X.-R. Wang, C.-J. Lin. *LIBLINEAR: A library for large linear classification.* Journal of Machine Learning Research, 9, 1871–1874, 2008.
9. G. Ke ve ark. *LightGBM: A highly efficient gradient boosting decision tree.* NeurIPS 2017.
10. B. Efron, R. J. Tibshirani. *An Introduction to the Bootstrap.* Chapman & Hall, 1993.
