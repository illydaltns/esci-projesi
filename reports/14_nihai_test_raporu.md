# Aşama 14 · Nihai test değerlendirmesi

12. aşamada seçilen **FULL-EXP6** (sorgu + başlık + marka + bullet, TF-IDF + dengeli SGD) ve referans **FULL-EXP1** (sorgu + başlık), resmî ESCI test bölümünde **bir kez** değerlendirildi. Test bölümü 425.762 eşleşme ve 22.458 sorgudan oluşur. Hiçbir model veya dönüşüm yeniden eğitilmedi: TF-IDF sözlükleri ve IDF değerleri 10. aşamanın train'den öğrenilmiş kayıtlarından, model katsayıları 09 ve 10. aşama arşivlerinden yüklendi.

Komutlar ve çıktılar: `scripts/stage14_test_evaluation.py` · [14_test/](14_test/)

## 1. Test öncesi doğrulama

Test çalıştırılmadan önce, aynı akışın doğrulama bölümünde arşivi birebir ürettiği kontrol edildi. Betik bu kontrol geçmeden testi çalıştırmaz ve test tahminleri bir kez yazıldıktan sonra yeniden çalışmayı reddeder. [Doğrulama kaydı](14_test/verify.json)

| Kontrol | Sonuç |
|---|---|
| Sözlük ve IDF özetleri (başlık, marka, bullet) 10. aşama kayıtlarıyla aynı | Geçti |
| Doğrulama başlık, marka ve bullet blokları SHA-256 olarak 10. aşama kayıtlarıyla aynı | Geçti (3/3) |
| FULL-EXP1 doğrulama tahminleri arşivle aynı | Geçti, 0 fark |
| FULL-EXP6 doğrulama tahminleri arşivle aynı | Geçti, 0 fark |
| Doğrulama etiketleri ve satır sırası arşivle aynı | Geçti |

**Veri kopyası.** Bu makinede Python 3.12.1 yorumlayıcısı Windows uygulama denetimi tarafından engellendi. 3.12.1 ile 3.12.16 arasında `prepare_data.py`'nin kullandığı standart kütüphane modüllerinden yalnızca `html/parser.py` farklıdır (sonraki yamalarda eklenen HTML ayrıştırma değişiklikleri). Veri, Python 3.12.16 ile ve 3.12.1'in `html` paketi önceliklendirilerek depo dışındaki ayrı bir klasörde yeniden hazırlandı. Bu kopyada `us_matches_split.parquet` arşivle aynıdır (`3cd36d2c…`). `us_products_prepared.parquet` dosyasının özeti ise (`0e5993df…`) arşivden (`024b9c89…`) farklıdır; farkın hangi sütunlarda olduğu arşiv dosyası bu makinede bulunmadığı için belirlenemedi. Python 3.13 kopyasına göre yalnızca temiz açıklama (387 ürün) ve temiz bullet (13 ürün) değerleri değişti. FULL-EXP6 açıklama kullanmaz. Bullet farkı olan 13 ürünün 3'ü doğrulama bölümündedir ve doğrulama bullet bloğu arşivle bayt düzeyinde aynı çıkmıştır (Python 3.13 kopyasıyla bu blok farklıydı). 4 ürün yalnızca testte yer alır; bunlar aynı ayrıştırıcı koduyla temizlenmiştir.

## 2. Test sonuçları

| Model | Bölüm | Accuracy | Macro-F1 | Weighted-F1 | C precision | C recall | C F1 | C → E | E → C |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FULL-EXP1 | Test | 0,6246 | 0,3922 | 0,6003 | 0,1729 | 0,2832 | 0,2147 | %56,04 | %3,36 |
| **FULL-EXP6** | **Test** | 0,6176 | **0,4044** | **0,6048** | **0,1817** | **0,2858** | **0,2221** | **%52,56** | **%3,22** |
| FULL-EXP1 | Doğrulama | 0,6552 | 0,3978 | 0,6375 | 0,1678 | 0,3209 | 0,2204 | %52,81 | %3,35 |
| FULL-EXP6 | Doğrulama | 0,6456 | 0,4099 | 0,6387 | 0,1802 | 0,3267 | 0,2323 | %48,45 | %3,09 |

Test sınıf dağılımı: E 277.348 (%65,1), S 95.054 (%22,3), C 10.922 (%2,57), I 42.438 (%10,0). Test bölümü doğrulamaya göre daha az E ve daha fazla S, C ve I içerir. [Tüm metrikler](14_test/metrics.csv)

**Sınıf bazlı F1 (test):**

| Sınıf | FULL-EXP1 | FULL-EXP6 |
|---|---:|---:|
| E | 0,7714 | 0,7635 |
| S | 0,2771 | 0,3135 |
| C | 0,2147 | 0,2221 |
| I | 0,3056 | 0,3185 |

**FULL-EXP6 test karışıklık matrisi (gerçek sınıfa göre):**

| Gerçek \ Tahmin | E | S | C | I |
|---|---:|---:|---:|---:|
| E | **%79,8** | %10,3 | %3,2 | %6,6 |
| S | %59,4 | **%25,8** | %3,1 | %11,6 |
| C | %52,6 | %9,2 | **%28,6** | %9,6 |
| I | %44,9 | %17,5 | %5,1 | **%32,5** |

Gerçek 10.922 C'nin 3.121'i doğru, 5.741'i E olarak tahmin edildi. [Karışıklık matrisleri](14_test/confusion.csv)

## 3. Referansa göre farklar ve güven aralıkları

22.458 test sorgu grubu üzerinden 2.000 eşleştirilmiş bootstrap tekrarı (seed 42). Değerler yüzde puandır.

| Metrik | FULL-EXP6 − FULL-EXP1 | %95 GA |
|---|---:|---:|
| Macro-F1 | **+1,22** | [+1,02; +1,42] |
| C F1 | **+0,74** | [+0,24; +1,26] |
| C → E | **−3,48** | [−4,31; −2,70] |
| E → C | **−0,14** | [−0,21; −0,07] |
| Accuracy | **−0,71** | [−0,85; −0,56] |

Beş aralığın hiçbiri sıfırı içermez. [Bootstrap sonuçları](14_test/bootstrap_ci.csv)

## 4. Değerlendirme

- **Doğrulama bulguları testte tekrarlandı.** Marka ve bullet eklemek Macro-F1'i doğrulamada +1,21, testte +1,22 puan artırdı. C → E azalması (−4,36 → −3,48) ve accuracy düşüşü (−0,95 → −0,71) aynı yönde ve benzer büyüklüktedir.
- **Mutlak değerler testte biraz daha düşüktür.** FULL-EXP6'nın Macro-F1 değeri 0,4099'dan 0,4044'e, C recall %32,7'den %28,6'ya geriledi; C → E %48,5'ten %52,6'ya çıktı. Referans model de benzer biçimde geriledi (0,3978 → 0,3922). Düşüşün bir kısmı model seçiminin doğrulama üzerinde yapılmasından, bir kısmı test bölümünün farklı sınıf dağılımından ve sorgu kümesinden kaynaklanabilir; bu çalışma ikisini ayırmaz.
- **Ana sonuç değişmedi.** Ek ürün alanları ilgililik sınıflandırmasını küçük ama istatistiksel olarak güvenilir biçimde iyileştiriyor; tamamlayıcı ürünlerin yarısından fazlası testte de Exact olarak sınıflandırılıyor.

## 5. Yeniden üretim

```powershell
python -B scripts/stage14_test_evaluation.py verify --data-dir <hazırlanmış-veri-klasörü>
python -B scripts/stage14_test_evaluation.py evaluate --data-dir <hazırlanmış-veri-klasörü>
```

`--data-dir` varsayılan olarak `data/processed` klasörünü kullanır. `evaluate`, `verify` aynı veri klasörüyle başarılı olmadan çalışmaz ve `reports/14_test/test_predictions.csv` varsa yeniden çalışmayı reddeder. Toplam süre bu makinede yaklaşık 4,5 dakikadır (doğrulama 1,2 dk, test 3,1 dk).

## 6. Sınırlılıklar

- Test bir kez değerlendirildi; bu sonuçlara göre hiçbir model veya ayar değiştirilmedi ve değiştirilmemelidir.
- Kullanılan ürün dosyasının özeti arşivden farklıdır. Seçilen modelin kullandığı üç alanın doğrulama blokları arşivle aynıdır; yalnızca testte yer alan 4 ürünün bullet metni doğrudan arşivle karşılaştırılamadı.
- Tek eğitim tohumu (42) kullanıldı; güven aralıkları yalnızca test örneklem belirsizliğini yansıtır.
