# Amazon ESCI Veri Madenciliği Projesi

**E-Ticaret Aramalarında Ürün Bilgilerinin İlgililik Sınıflandırmasına ve Exact–Complement Ayrımına Etkisi**

Amazon Shopping Queries Dataset (ESCI) ile sorgu–ürün eşleşmelerini Exact (E), Substitute (S), Complement (C) ve Irrelevant (I) olarak sınıflandırıyoruz. Modeller ve ana deneyler ABD pazarındaki büyük sürümü kullanıyor. Veri kaynağı [Amazon Science ESCI veri deposu](https://github.com/amazon-science/esci-data).

## Güncel durum

Veri keşfi, veri hazırlama, Dummy/SGD pilotu, sınıf ağırlığı ve tokenizasyon kontrolleri ile tam train sorgu+başlık baseline'ı tamamlandı. Aşama 07'de [deney protokolü](docs/deney_protokolu.md) ve hamdan veri hazırlama script'i eklendi. Ana özellik deneyleri, alternatif modeller ve nihai test değerlendirmesi ileriki aşamalarda yapılacak.

### Araştırma soruları

1. Ek ürün bilgileri genel sınıflandırma performansını artırıyor mu?
2. Marka, açıklama ve madde madde özelliklerden hangisi daha fazla katkı sağlıyor?
3. Ek alanlar Exact–Complement karışıklıklarını azaltıyor mu?
4. Farklı model algoritmaları sınıflandırma performansını nasıl değiştiriyor?

Notebook 06'daki eğitim kapsamı karşılaştırması ayrı bir ön deneydir. Hipotezler, deney ayarları ve değerlendirme kuralları [deney protokolünde](docs/deney_protokolu.md) yer alır.

### Tam train referansı

Sorgu+başlık, TF-IDF A ve sınıf ağırlıklı SGD. Train 1.253.047 satır, validation 140.016 satır. Kayıtlı validation sonuçları Accuracy **0,6552**, Macro-F1 **0,3978**, E/S/C/I F1 sırasıyla **0,7970 / 0,2750 / 0,2204 / 0,2990**, C Recall **0,3209**, C→E **0,5281** ve E→C **0,0335**. [Tam veri raporu](reports/tam_veri_baseline_raporu.md)

### Planlanan ana deneyler

Sorgu ve başlık tüm koşullarda kullanılır. Üç ek alan, sekiz koşullu tam faktöriyel tasarımı oluşturur.

| Koşul | Marka | Açıklama | Özellikler |
|---|---|---|---|
| EXP 1 | Yok | Yok | Yok |
| EXP 2 | Var | Yok | Yok |
| EXP 3 | Yok | Var | Yok |
| EXP 4 | Var | Var | Yok |
| EXP 5 | Yok | Yok | Var |
| EXP 6 | Var | Yok | Var |
| EXP 7 | Yok | Var | Var |
| EXP 8 | Var | Var | Var |

## Klasör yapısı

```text
esci-projesi/
├── data/                         # Ham Parquet dosyaları, Git dışında
│   └── processed/                # Kabul edilen iki Parquet ve hazırlama config'i
├── docs/deney_protokolu.md
├── notebooks/                    # 01–06, kayıtlı hücre çıktılarıyla
├── scripts/prepare_data.py
├── reports/
│   ├── 07_deney_altyapisi_hazirlik_raporu.md
│   ├── 01–06 aşama raporları ve deney config'leri
│   ├── tables/                   # Kontroller, metrikler ve tahminler
│   └── figures/                  # EDA ve karışıklık matrisleri
├── requirements.txt
└── README.md
```

| Notebook | Görev |
|---|---|
| [01 — Veri inceleme](notebooks/01_veri_inceleme.ipynb) | Pazar, sınıf, eksiklik, birleşim ve resmî split incelemesi |
| [02 — Veri hazırlama](notebooks/02_veri_hazirlama.ipynb) | Hazır dosyalarla temizlik güncellemesi ve hazırlama kontrolleri |
| [03 — Baseline pilot](notebooks/03_baseline_pilot.ipynb) | Sabit sorgu grubu örneklemiyle Dummy ve ağırlıksız SGD |
| [04 — Sınıf ağırlığı](notebooks/04_sinif_agirligi_karsilastirma.ipynb) | Aynı pilot ve özellik matrisiyle None/Balanced |
| [05 — Tokenizasyon](notebooks/05_tokenizasyon_kontrolu.ipynb) | Aynı ağırlıklı pilotta iki token kalıbının karşılaştırılması |
| [06 — Tam veri](notebooks/06_tam_veri_baseline.ipynb) | Tam train sorgu+başlık referansı ve kayıtlı pilotla karşılaştırma |

## Kurulum ve çalışma sırası

Proje kökünde Python 3.12 ile PowerShell:

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Mevcut sanal ortam kullanılabiliyorsa yeniden oluşturmak gerekmez. İki ham Parquet dosyasını, kaynak dosya adlarıyla `data/` altına yerleştirin. Hamdan hazırlama için yeni bir çıktı dizini kullanın. Kabul edilmiş dosyalar mevcutsa `--reference-dir` ile tüm Parquet değerlerini ayrıca karşılaştırın:

```powershell
$esciOutput = Join-Path ([System.IO.Path]::GetTempPath()) ("esci-rebuild-" + [guid]::NewGuid().ToString("N"))
./.venv/Scripts/python.exe -B scripts/prepare_data.py --output-dir $esciOutput --reference-dir data/processed
```

Temiz klonda kabul edilmiş dosyalar bulunmuyorsa `--reference-dir data/processed` bölümünü çıkarın. Script aday olarak `us_matches_split.parquet`, `us_products_prepared.parquet` ve `preparation_config.json` üretir. Referanslı çalıştırmada uyuşmazlıklar hata olarak raporlanır. Script kabul edilmiş dosyaları otomatik değiştirmez.

Tarihsel notebook akışını yeniden çalıştırmak gerektiğinde, proje `.venv` çekirdeğini seçin ve önce 01'i kullanın. 02'nin çalışması için kabul edilmiş hazır Parquet'ler ve hazırlama config'i gerekir. Ardından 03 ve 04 pilot çıktılarını üretir, 05 tokenizasyonu karşılaştırır, 06 tam veri modelini eğitir. Bu notebook'lar kayıtlı raporları yenileyebildiğinden yeniden üretim için ayrı çalışma kopyası kullanın. Mevcut sonuçları incelemek için notebook'ları yeniden çalıştırmanız gerekmez.

### Aşama 09: tam veri alan deneyleri

Sonuçlar [Aşama 09 raporunda](reports/09_tam_veri_alan_deneyleri_raporu.md) ve `reports/09_full/` altında kayıtlıdır: metrikler, tahminler, bootstrap aralıkları, sözlükler ve modeller. Sonuçları incelemek için hiçbir şey çalıştırmanız gerekmez.

Yeniden üretmek için `data/processed/` hazır olmalı ve sistemde en az ~6 GB boş RAM bulunmalıdır. Komutları proje kökünden şu sırayla çalıştırın:

```powershell
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py init
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py blocks --field title
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py condition --name FULL-EXP1
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py reference
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py blocks --field brand
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py condition --name FULL-EXP2
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py blocks --field bullet
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py condition --name FULL-EXP5
./.venv/Scripts/python.exe -B scripts/run_full_experiments.py evaluate
```

- `blocks` komutları TF-IDF matrislerini `data/cache_09/` altına yazar (~2,9 GB). Bu klasör Git dışındadır; silinirse aynı komutlarla yeniden oluşur.
- `condition`, diskteki blokları kullanarak modeli eğitir. `evaluate` ise sonuçları `reports/09_full/` altına yazar ve mevcut dosyaların üzerine yazabilir. Yeniden üretimi ayrı bir çalışma kopyasında yapın.
- Bu bilgisayarda toplam süre yaklaşık 25 dakikadır. En uzun adımlar bullet blokları (~13 dk) ve FULL-EXP5 eğitimidir (~4 dk). Adım süreleri `reports/09_full/timings.csv` dosyasındadır.
- Betik süreç belleğini izler. Kullanılabilir RAM 1,5 GB'ın altına düşerse kendini durdurur.
- `regress` ve `subset-check` komutları, kendi TF-IDF fit uygulamasının sklearn ile aynı sözlüğü ve IDF'yi ürettiğini doğrulayan isteğe bağlı kontrollerdir.
- Betik yalnızca FULL-EXP1, FULL-EXP2 ve FULL-EXP5'i destekler. `blocks --field` yalnızca `title`, `brand` ve `bullet` alır. FULL-EXP6 için `CONDITIONS` sözlüğüne koşul eklenmelidir. Açıklama alanı içeren koşullar için ayrıca açıklama bloklarının desteklenmesi gerekir.
- `init`, `data/processed/` dahil korunan dosyaların SHA-256 özetlerini kaydeder. `evaluate` bu özetlerin değişmediğini kontrol eder. Veri kopyası değiştirildiyse akışı `init` ile baştan başlatın.

#### Girdi ve çıktı klasörleri

- `scripts/run_feature_pilot.py` (Aşama 08) ve `scripts/run_full_experiments.py` (Aşama 09) girdiyi her zaman `data/processed/us_matches_split.parquet` ve `data/processed/us_products_prepared.parquet` dosyalarından okur. İki betikte de girdi klasörünü değiştiren bir seçenek yoktur.
- Pilot betiğindeki `--output-dir` yalnızca sonuçların yazılacağı klasörü belirler. Varsayılanı `reports/08_pilot`'tur. Klasör henüz var olmamalıdır, betik var olan bir klasöre yazmaz. Arşivi korumak için yeni bir klasör verin:

  ```powershell
  ./.venv/Scripts/python.exe -B scripts/run_feature_pilot.py --output-dir <yeni-klasor>
  ```

- `prepare_data.py --output-dir` ile ayrı bir klasörde hazırlanan veri, iki betik tarafından da kendiliğinden okunmaz. Bu verinin kullanılması için iki Parquet dosyası ve `preparation_config.json` `data/processed/` altına konmalıdır. Mevcut kopyayı önce başka bir klasöre yedekleyin.
- `data/` Git dışındadır. Her bilgisayardaki `data/processed/` kopyası yerelde hazırlanır. Kopyanın kaynağını `data/processed/preparation_config.json` içindeki `versions.python` ve `output_sha256` alanlarından kontrol edin. Arşiv ortamındaki ürün dosyasının özeti `reports/08_pilot/protected_sha256.csv` dosyasında kayıtlıdır.

## Metodolojik sınırlar

- Train ve validation sorgu kimliği, normalize sorgu ve sorgu grubu bakımından ayrık. Ortak 49.554 ürün var. Katalog içindeki yeni sorgular ile yeni ürünlere genelleme ayrı değerlendirilir.
- Resmî train ve testte ortak `piano` sorgusu var. Resmî bölünme korunuyor. Test etiketleri EDA ve hazırlama kontrollerinde incelendi. Model değerlendirmesi model seçimi sonrasına ayrıldı.
- Eğitim ölçeği sonucu tek bir pilot örneklemine dayanıyor. Tam veri koşulunda sözlük, IDF ve sınıf ağırlıkları yeniden öğrenildi.
- Açıklama ve diğer alanların doluluğu değişiyor. Ana koşullarda aynı örnek kimlikleri tutulacak. Doluluk ve görülmemiş ürün sonuçları ayrıca raporlanacak.

[Aşama 07 hazırlık raporu](reports/07_deney_altyapisi_hazirlik_raporu.md)
