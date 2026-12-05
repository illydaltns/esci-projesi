# Aşama 07 — Deney altyapısı hazırlık raporu

## 1. Gerçekleştirilen işlemler

Ana araştırma protokolü ve sekiz koşullu özellik matrisi belgelendi. Ham Parquet dosyalarından veri hazırlayan bir script eklendi ve kabul edilmiş dosyalarla ayrı bir geçici dizinde karşılaştırıldı. Tam veri raporundaki E→C geçişleri ile eğitim ölçeği ve veri örtüşmesi yorumları düzeltildi. README güncel çalışma sırasına uyarlandı.

## 2. Oluşturulan dosyalar

- [docs/deney_protokolu.md](../docs/deney_protokolu.md)
- [scripts/prepare_data.py](../scripts/prepare_data.py)
- [reports/07_deney_altyapisi_hazirlik_raporu.md](07_deney_altyapisi_hazirlik_raporu.md)

## 3. Değiştirilen dosyalar

- [README.md](../README.md) araştırma kapsamı, notebook 01–06, kurulum, hazırlama komutu, baseline ve sekiz planlanan koşulu kapsıyor.
- [Tam veri baseline raporu](tam_veri_baseline_raporu.md) kayıtlı sayıları koruyarak hata geçişlerini ve çıkarımların kapsamını açıklıyor.

## 4. Değişikliklerin gerekçeleri

Notebook 02, ilk girdiler olarak işlenmiş Parquet'ler ve mevcut hazırlama config'i bekliyor. Ayrı script, bu girdilerin ham kaynaklardan üretilmesini sağlıyor. Notebook 06'daki eğitim ölçeği ön deneyi ile ana ürün alanı hipotezleri farklı soruları yanıtlıyor. Protokol bu iki kapsamı ve birincil karar ölçütlerini tanımlıyor.

## 5. Veri hazırlama algoritması

1. Ham eşleşmelerde ABD ve `large_version=1` filtresi uygulanır. Ham sorgu ve etiketler korunur. Sorgular Unicode NFKC, casefold ve boşluk birleştirmeyle normalize edilir.
2. Sorgu kimliği ve normalize sorgu metniyle bağlı bileşenler oluşturulur. Bileşenin en küçük sorgu kimliği `qg_<id>` etiketini belirler. Resmî train'deki grup etiketleri metin olarak sıralanır. `RandomState(42).permutation` ile ilk `ceil(grup_sayısı × 0,1)` grup validation'a seçilir. Resmî test ataması korunur.
3. ABD kataloğunun dört ham metin alanı küçük Parquet grupları halinde işlenir. Notebook 02'deki iki entity çözümü, boşluk birleştirme, seçilmiş HTML etiketleri ve script/style içerik kuralları uygulanır. Ham ve temiz alanlar ile iki tür doluluk göstergesi yazılır.
4. Ürün ve pazar anahtarları üzerinden many-to-one kapsama doğrulanır. Aday Parquet'ler ayrı bir dizine yazılır. Referans karşılaştırması hata verirse aday sonuç kabul edilmiş dizine taşınmaz. Config kaynak ve çıktı SHA-256 değerlerini, ortamı ve uygulanan politikayı kaydeder.

İlk hazırlamanın kaynak kodu incelenen Git geçmişinde bulunamadı. Sıralama ve grup etiketi ayrıntıları, önceki config ve rapor ile kayıtlı kimlik ve bölümlerin karşılaştırılmasından çıkarıldı. Metinsel sıralama 7.489 validation grubunu birebir üretti.

## 6. Yeniden üretilebilirlik kontrol sonuçları

| Çıktı | Karşılaştırma | Sonuç |
|---|---|---|
| `us_matches_split.parquet` | 1.818.825 satır ve 12 sütun | Tüm sıralı değerler, sütunlar ve Arrow veri tipleri birebir eşit. Kimlikler, bölümler, normalize sorgular, grup etiketleri ve sınıflar kapsama dahil. |
| `us_products_prepared.parquet` | 1.215.854 satır ve 18 sütun | Ham ve temiz metinler, anahtarlar, doluluk işaretleri, sıralama ve Arrow veri tipleri birebir eşit. |
| Birleşim | 1.818.825 eşleşme, 1.215.851 kullanılan benzersiz ürün/pazar anahtarı | Bütün anahtarlar katalogda tekil bir satıra eşleşti. |
| Temizlik senaryoları | Notebook 02'de elle yazılmış 21 beklenen çıktı | 21/21 geçti. |
| `preparation_config.json` | Yeni aday için politika ve kaynak/çıktı hash'leri | JSON geri okundu. İki ham ve iki aday Parquet'in SHA-256 özetleri config ile eşleşti. |

| Bölüm | Satır | E | S | C | I |
|---|---:|---:|---:|---:|---:|
| Train | 1.253.047 | 873.213 | 246.400 | 26.054 | 107.380 |
| Validation | 140.016 | 96.997 | 27.859 | 3.073 | 12.087 |
| Resmî test | 425.762 | 277.348 | 95.054 | 10.922 | 42.438 |

Eşitlik ölçütü her sütunun türü, sırası ve tüm değerleridir. Parquet serileştirme ayarları ve grup sınırları aday dosyanın fiziksel baytlarını değiştirebilir. Kabul edilen veri seti Git dışında mevcut yolunda duruyor.

## 7. Veri sızıntısı değerlendirmesi

Train ve validation sorgu kimliği, normalize sorgu ve sorgu grubu kesişimleri sıfır. Aynı bölümlerde 49.554 ürün ortak. Mevcut katalogda yeni sorguları sınıflandırma senaryosunda ortak ürünler kendi başına sızıntı kanıtı oluşturmaz. Yeni ürünlere genelleme, train'de görülmemiş ürünlerde ayrıca ölçülmelidir. Resmî train ve test, `piano` sorgusunu paylaşıyor. Sorgu resmî train'de 3, resmî testte 31 satırda yer alıyor. Resmî test ataması korundu.

## 8. Düzeltilen raporlama hataları

| Gerçek E örneklerinde pilot → tam veri | Sayı |
|---|---:|
| Pilot E→C toplamı | 1.016 |
| Tam veri E→C toplamı | 3.248 |
| Yeni E→C | 2.822 |
| Devam eden E→C | 426 |
| Pilot E→C iken doğru E'ye dönen | 499 |
| Pilot E→C iken S veya I hatasına geçen | 91 |

Pilotun 590 E→C hatası tam veri koşulunda C tahmini almıyor. Bu örneklerin 499'unda sınıflandırma doğru. Sayımlar [kayıtlı validation tahminlerinden](tables/full_validation_tahminleri.csv) yeniden hesaplandı. Referans metrikleri aynı tahminlerle doğrulandı. Tam train Macro-F1 farkı, tek pilot örneklemine karşı bu validation koşulunda eğitim ölçeği hipotezini destekliyor.

## 9. Korunan mevcut çalışmalar

Çalışma öncesi ve sonrası 155 dosyanın SHA-256 özetleri eşleşti. Karşılaştırma altı notebook'u, iki ham ve iki işlenmiş Parquet'i, kabul edilen hazırlama config'ini, rapor tablolarını, grafikleri ve deney config'lerini kapsadı. Önceki tahminler ve veri bölümleri korundu. Bu aşamada model eğitimi, resmî test model değerlendirmesi, commit veya push yapılmadı. Tam veri raporunun metinsel düzeltmeleri kayıtlı deney çıktılarını değiştirmedi.

## 10. Başarılı ve başarısız doğrulama kontrolleri

- Python sözdizimi, Parquet alan/değer eşitliği, many-to-one birleşim, 21 temizlik vakası, E→C yeniden sayımı, kayıtlı metrikler, korunan dosya hash'leri ve Git kapsam kontrolü başarılı.
- İlk aday dizini, ayrı doğrulama komutunun sandbox geçici dizininde görünmüyordu. Parquet eşitliği ilk çalıştırmada tamamlandı. İkinci çalıştırmada Parquet eşitliği tekrar geçti, config aynı süreçte geri okundu ve geçici çıktılar temizlendi. Temizlik ve doğrulama dahil ikinci çalıştırma 172,5 saniye sürdü.

## 11. Çözülemeyen problemler

Bu veri sürümünde split veya temizlik değerlerinde uyumsuzluk bulunmadı. Tarihsel ilk hazırlama kodu depoda bulunmadığından, gözlemlenmemiş birden çok kimlik içeren sorgu bileşenleri için tarihsel etiketleme kuralı bağımsız doğrulanamadı. Notebook 06 yeniden çalıştırılırsa kendi ürettiği Markdown raporunu yenileyebilir. Aşama raporu ve protokol, düzeltilmiş yorumun kalıcı dokümantasyonudur.

## 12. Güncel klasör yapısı

```text
data/           Ham Parquet'ler ve processed/ altındaki kabul edilen üç çıktı
docs/           Deney protokolü
notebooks/      01–06 ve kayıtlı hücre çıktıları
scripts/        Hamdan hazırlama script'i
reports/        Aşama raporları, deney config'leri, tables/ ve figures/
README.md       Kurulum, çalışma sırası ve proje özeti
requirements.txt
```

## 13. Özellik mühendisliği aşamasına geçmeye hazır olup olmadığımız

Altyapı bir sonraki aşamaya hazır. Ana protokol kayıtlı ve mevcut veri bölümleriyle hazırlanmış ürün metinleri hamdan üretilebiliyor. Ek alanların sözlük boyutları, sorguyla ilişki blokları ve bellek bütçesi sonraki aşamanın kararları. EXP 1–8 çalıştırılmadı.
