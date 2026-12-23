# Amazon ESCI Veri Madenciliği Projesi

**E-Ticaret Aramalarında Ürün Bilgilerinin İlgililik Sınıflandırmasına ve Exact–Complement Ayrımına Etkisi**

Amazon Shopping Queries Dataset (ESCI) ile sorgu–ürün eşleşmelerini Exact (E), Substitute (S), Complement (C) ve Irrelevant (I) olarak sınıflandırıyoruz. Modeller ve ana deneyler ABD pazarındaki büyük sürümü kullanıyor. Veri kaynağı [Amazon Science ESCI veri deposu](https://github.com/amazon-science/esci-data).

## Güncel durum

Veri keşfi, veri hazırlama, Dummy/SGD pilotu, sınıf ağırlığı ve tokenizasyon kontrolleri ile tam train sorgu+başlık baseline'ı tamamlandı. Aşama 07'de [deney protokolü](docs/deney_protokolu.md) ve hamdan veri hazırlama script'i eklendi. Aşama 09–10'da sekiz alan koşulu tam veride tamamlandı, Aşama 11'de alternatif modeller, Aşama 12'de SGD ayar araması yapıldı ve FULL-EXP6 (sorgu + başlık + marka + bullet, doğrulama Macro-F1 0,4099) seçildi. Aşama 13'te ayrıntılı hata analizi yapıldı. Aşama 14'te seçilen model resmî testte bir kez değerlendirildi: Macro-F1 0,4044 (referans 0,3922; fark +1,22 puan, %95 GA [1,02; 1,42]). Aşama 15'te akademik makale yazıldı.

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
├── app/                          # Canlı tahmin demosu (server.py, index.html, verify_demo.py)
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
- Varsayılan aşama 09 komutları FULL-EXP1, FULL-EXP2 ve FULL-EXP5 ile `title`, `brand` ve `bullet` bloklarını kullanır. Ek koşullar ve açıklama blokları için aşağıdaki `--stage 10` komutlarını kullanın.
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

### Aşama 10: tam veri deneylerinin tamamlanması

Aşama 10, açıklama içeren koşulları ve marka + bullet koşulunu tamamlar. Girdi, proje kökündeki `data/processed/us_matches_split.parquet` ve `data/processed/us_products_prepared.parquet` dosyalarıdır. Girdi denetimi kabul edilmiş dosyaların SHA-256 özetlerini ve `pilot_validation_3121/` altındaki mevcut doğrulama kayıtlarını kontrol eder.

Bu bilgisayarda Python 3.12.1 ortamı `data/.venv-3121/` altındadır. Komutları proje kökünden PowerShell ile sırayla çalıştırın. Her komutun başarıyla bitmesini bekleyin.

```powershell
$py = './data/.venv-3121/Scripts/python.exe'
& $py -B scripts/stage10_results.py inputs
if ($LASTEXITCODE -ne 0) { throw 'Girdi doğrulaması başarısız' }
& $py -B scripts/run_full_experiments.py --stage 10 init
if ($LASTEXITCODE -ne 0) { throw 'Başlangıç kaydı oluşturulamadı' }
& $py -B scripts/run_full_experiments.py --stage 10 subset-check --field description --frac 0.005
if ($LASTEXITCODE -ne 0) { throw 'Küçük matris kontrolü başarısız' }
foreach ($field in @('title', 'brand', 'description', 'bullet')) {
    & $py -B scripts/run_full_experiments.py --stage 10 blocks --field $field
    if ($LASTEXITCODE -ne 0) { throw "Blok üretilemedi $field" }
}
& $py -B scripts/stage10_results.py blocks
if ($LASTEXITCODE -ne 0) { throw 'Blok doğrulaması başarısız' }
foreach ($name in @('FULL-EXP3', 'FULL-EXP4', 'FULL-EXP6', 'FULL-EXP7', 'FULL-EXP8')) {
    & $py -B scripts/run_full_experiments.py --stage 10 condition --name $name
    if ($LASTEXITCODE -ne 0) { throw "Deney tamamlanamadı $name" }
}
& $py -B scripts/run_full_experiments.py --stage 10 condition --name FULL-EXP5
if ($LASTEXITCODE -ne 0) { throw 'Bullet referans kontrolü tamamlanamadı' }
& $py -B scripts/stage10_results.py summarize
```

Ara dosyalar `data/cache_10/`, modeller, tahminler ve çalışma kayıtları `reports/10_full/` altına yazılır. Kesintiden sonra önce `blocks` ile önceden üretilen blokları doğrulayın. `& $py -B scripts/stage10_results.py pending` komutu blok kaydını, sonuç ve model dosyalarının özetlerini, doğrulama kimliklerini, etiketleri ve metrikleri kontrol eder. Yalnızca eksik veya doğrulanamayan deney adlarını listeler. Bu deneyleri yukarıdaki `condition` komutuyla çalıştırın ve `summarize` komutunu tekrar çağırın.

[Aşama 10 sonuç raporu](reports/10_tam_veri_alan_deneyleri_raporu.md) ve [sekiz koşulun metrikleri](reports/10_full/metrics.csv) ortak doğrulama kümesini kullanır. FULL-EXP1, FULL-EXP2 ve FULL-EXP5 için kaynak Aşama 09 arşividir.

Ek FULL-EXP5 çalıştırması, 09 ve 10 arasında farklı çıkan bullet bloğunun etkisini ölçer. Bu kontrolün metrikleri `reports/10_full/bullet_reference.json` dosyasındadır.

### Aşama 11: model karşılaştırması

FULL-EXP6 ile aynı sorgu, başlık, marka ve bullet alanları kullanılır. Complement Naive Bayes ve LinearSVC aynı seyrek TF-IDF bloklarını, Histogram Gradient Boosting bu blokların 32 sayısal özetini kullanır. Adaylar CPU’da çalışır. Betikler kabul edilmiş `data/processed/` girdilerini, `data/cache_10/full/` altındaki aşama 10 bloklarını ve `reports/10_full/` referansını doğrular.

11. aşama dört modeli karşılaştırır. LinearSVC’nin tam eğitimi ve süre ölçümü Google Colab CPU ortamında tamamlandı. Kaydedilmiş model, tahminler ve günlükler `linearsvc_cpu_01/` klasöründedir. LinearSVC, 140.016 doğrulama kaydında %37,6299 Macro-F1 ve %16,8291 C F1 elde etti. Gerçek 3.073 tamamlayıcının 613’ünü doğru buldu ve 1.528’ini tam eşleşme olarak sınıflandırdı. [Colab tamamlanma kaydı](linearsvc_cpu_01/completed.json)

Dört modelin tablolarını ve Türkçe raporu temiz klonda kayıtlı tahminlerden yenilemek için PowerShell’de şu komutları kullanın. Python 3.13 ve `requirements.txt` içindeki paketler gerekir. İnceleme için Markdown ve notebook dosyalarını doğrudan GitHub’da da açabilirsiniz.

```powershell
git clone --branch teslim/asama-10-11 https://github.com/illydaltns/esci-projesi.git
Set-Location esci-projesi
python -m venv .venv
$py = './.venv/Scripts/python.exe'
& $py -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Bağımlılıklar kurulamadı' }
& $py -B scripts/run_stage11_models.py summarize
if ($LASTEXITCODE -ne 0) { throw 'Sonuç doğrulaması başarısız' }
```

Bu komut LinearSVC dosyalarının SHA-256 değerlerini Colab kayıtlarıyla karşılaştırır, doğrulama tahminlerini `example_id` üzerinden FULL-EXP6’ya bağlar ve sorgu grubu bazlı güven aralıklarını yeniden hesaplar. [Güven aralıkları](reports/11_models/bootstrap_ci.csv) · [Tamamlayıcı ürün sayıları](reports/11_models/complement_counts.csv) · [Eğitim öncesi plan](reports/11_models/linearsvc_plan.md)

#### Sonuç arşivi

`summarize`, aşağıdaki tamamlanma kaydı varsa Colab çıktısını kullanır. Sekiz dosya da teslimat dalına dahildir.

- `linearsvc_cpu_01/completed.json`
- `linearsvc_cpu_01/LinearSVC.joblib` (SHA-256 denetimi için)
- `linearsvc_cpu_01/validation_predictions_LinearSVC.csv`
- `linearsvc_cpu_01/logs/LinearSVC.json`
- `linearsvc_cpu_01/logs/LinearSVC_fit.json`
- `linearsvc_cpu_01/logs/smoke_LinearSVC.json`
- `linearsvc_cpu_01/bootstrap_ci.csv`
- `linearsvc_cpu_01/complement_counts.csv`

Yerel özetleme `reports/10_full/` altındaki FULL-EXP6 referansını, `reports/11_models/` altındaki önceki sonuçları ve `pilot_validation_3121/` içindeki korunan çıktıları kullanır. Bunların tamamı klonla gelir. Bu işlem için Drive, ham veri, CSR önbelleği, model eğitimi ve Git LFS gerekmez.

#### Sunum ve kayıtlı sonuçları inceleme

Sunumda Türkçe raporla başlayın. Dört modelin skorlarını `metrics.csv`, sorgu grubu bazlı güven aralıklarını `bootstrap_ci.csv`, tamamlayıcı ürün sayılarını `complement_counts.csv` üzerinden gösterin. CSV dosyaları yerelde bir tablo görüntüleyicide açılabilir. [Türkçe rapor](reports/11_daha_guclu_modeller_raporu.md) · [Metrikler](reports/11_models/metrics.csv) · [Güven aralıkları](reports/11_models/bootstrap_ci.csv) · [Tamamlayıcı ürün sayıları](reports/11_models/complement_counts.csv)

Colab hücrelerinin kayıtlı çıktılarını göstermek için çalıştırılmış notebook’u GitHub’da veya yerelde VS Code ya da JupyterLab’de açın. Canlı deney için kaynak notebook’u Google Colab’de **Dosya → Not defteri yükle** ile açıp barındırılan CPU çalışma zamanını seçin. Kaynak notebook varsayılan olarak Google Drive’da `ESCI_stage11_input/` klasöründen okur ve `ESCI_stage11_results/linearsvc_cpu_01/` klasörüne yazar. Canlı koşunun girdi listesi notebook’un ilk hücresindedir. [Çalıştırılmış notebook](notebooks/stage11_linearsvc_colab_calistirilmis.ipynb) · [Kaynak notebook](notebooks/stage11_linearsvc_colab.ipynb)

#### İsteğe bağlı ham veri ve önbellek üretimi

Amazon Shopping Queries Dataset, Amazon Science tarafından Apache-2.0 kapsamında yayımlanır. Bu projedeki ABD alt kümesi, bölme, temizlik, özellik ve tahmin dosyaları proje kapsamında türetildi. Aşağıdaki hazırlık komutlarını ayrı bir klonda çalıştırın. Blok üretimi o klondaki 10. aşama günlüklerini ve sözlüklerini yeniler. [Resmi veri deposu](https://github.com/amazon-science/esci-data) · [Amazon ESCI lisansı](docs/amazon-esci-LICENSE.txt)

```powershell
# Yukarıdaki Python ortamı kurulmuş ayrı bir klonun kökünde
$py = './.venv/Scripts/python.exe'
New-Item -ItemType Directory -Force data | Out-Null
$base = 'https://media.githubusercontent.com/media/amazon-science/esci-data/main/shopping_queries_dataset'
$downloads = @{
    'shopping_queries_dataset_examples.parquet' = '4a735b693b4a424a6fc67f5be6e4c811495c488bbf66d02a602d308b2744263a'
    'shopping_queries_dataset_products.parquet' = '25124442d064d64b26f74082d6fa09438d679efc0c183cf28d19064a2b65a265'
}
foreach ($name in $downloads.Keys) {
    curl.exe --fail --location --output "data/$name" "$base/$name"
    if ($LASTEXITCODE -ne 0 -or (Get-FileHash "data/$name").Hash -ne $downloads[$name]) {
        throw "İndirme veya SHA-256 kontrolü başarısız $name"
    }
}
& $py -B scripts/prepare_data.py --raw-dir data --output-dir data/prepared-from-source
if ($LASTEXITCODE -ne 0) { throw 'Veri hazırlığı başarısız' }
Move-Item -LiteralPath data/prepared-from-source -Destination data/processed
& $py -B -c "import pyarrow.parquet as pq; from pathlib import Path; p=Path('data/processed/us_products_prepared.parquet'); q=p.with_suffix('.repacked.parquet'); pq.write_table(pq.read_table(p).combine_chunks(), q); q.replace(p)"
if ($LASTEXITCODE -ne 0) { throw 'Ürün Parquet düzeni üretilemedi' }
$prepared = @{
    'us_matches_split.parquet' = '3cd36d2c0fa5fb8eb7ffde22160763c423c77de25e428cf07ab0b9b9d537959b'
    'us_products_prepared.parquet' = '024b9c8938317156cdd385c369f5f573c3713bf8b4d49a246e25da26f5a2c1cb'
}
foreach ($name in $prepared.Keys) {
    if ((Get-FileHash "data/processed/$name").Hash -ne $prepared[$name]) {
        throw "Hazırlanmış dosya arşivle eşleşmedi $name"
    }
}
foreach ($field in @('title', 'brand', 'description', 'bullet')) {
    & $py -B scripts/run_full_experiments.py --stage 10 blocks --field $field
    if ($LASTEXITCODE -ne 0) { throw "Blok üretimi başarısız $field" }
}
```

PyArrow adımı, ürün tablosunu arşivdeki Parquet düzeninde yazar. Hazırlanmış iki Parquet ve `data/cache_10/` arşiv dosyaları korunmuş bir teslimat klonunda aynı yollara konduğunda, arşivdeki Python 3.12.1 ortamıyla `summarize --verify-inputs` Parquet ve CSR dosyalarının SHA-256 değerlerini de denetler.

#### Yerel adayların eğitimini yeniden üretme

Complement Naive Bayes ve Histogram Gradient Boosting eğitimlerini yeniden üretmek için:

```powershell
$py = './data/.venv-3121/Scripts/python.exe'
& $py -B scripts/run_stage11_models.py init
if ($LASTEXITCODE -ne 0) { throw 'Arşiv denetimi başarısız' }
foreach ($phase in @('smoke', 'train')) {
    foreach ($model in @('ComplementNB', 'HistGradientBoosting')) {
        & $py -B scripts/run_stage11_models.py $phase --model $model
        if ($LASTEXITCODE -ne 0) { throw "Çalıştırma kesildi $phase $model" }
    }
}
& $py -B scripts/run_stage11_models.py summarize
if ($LASTEXITCODE -ne 0) { throw 'Sonuç doğrulaması başarısız' }
```

Bir kesintiden sonra eksik modeli aynı `train --model` komutuyla çalıştırın. Karşılaştırma tabloları ve yerel adayların çalışma çıktıları `reports/11_models/` altındadır. [Aşama 11 raporu](reports/11_daha_guclu_modeller_raporu.md) · [Sonuç tablosu](reports/11_models/metrics.csv)


### Aşama 12 — SGD hiperparametre optimizasyonu

Sorgu, başlık, marka ve ürün özellikleri (bullet) için Aşama 10’da doğrulanmış FULL-EXP6 blokları kullanılır. Beş yeni ayar eğitim kümesinin tamamında denenir. Altıncı ayar olan FULL-EXP6’nın arşiv tahminleri doğrulanarak kullanılır. [Deney planı](reports/12_sgd/plan.json) · [Sonuç raporu](reports/12_sgd/rapor.md)

Proje kökünden, Aşama 10’daki Python 3.12.1 ortamı, hazırlanmış Parquet girdileri ve doğrulanmış `data/cache_10/full/` bloklarıyla çalıştırın.

```powershell
$py = './data/.venv-3121/Scripts/python.exe'
& $py -B scripts/run_stage12_sgd.py plan
if ($LASTEXITCODE -ne 0) { throw 'Deney planı doğrulanamadı' }
& $py -B scripts/run_stage12_sgd.py run
if ($LASTEXITCODE -ne 0) { throw 'Deney veya sonuç doğrulaması kesildi' }
```

Kesinti sonrası aynı `run` komutu tamamlanmış adayların model ve tahmin dosyalarını denetler, eksik adaydan devam eder. Eğitim yapmadan kontrolleri, metrikleri ve seçimi yeniden üretmek için `& $py -B scripts/run_stage12_sgd.py summarize` komutunu kullanın. 13. aşama için model ve tahmin dosyasının yolu, tahmin sütunu ve dosya özetleri [seçim kaydında](reports/12_sgd/selected.json) yer alır. Resmî test 14. aşamada değerlendirilir.

### Aşama 13 — Ayrıntılı hata analizi

Seçilen FULL-EXP6 modelinin doğrulama hataları FULL-EXP1 ile karşılaştırılır: sınıf ve karışıklık tabloları, FULL-EXP1 → FULL-EXP6 geçişleri, 2³ tasarımında alan ana etkileri ve etkileşimleri (sorgu grubu bootstrap'i, 2.000 tekrar), hata dilimleri ve 80 örneğin elle incelenmesi. Model eğitilmez, resmî test okunmaz. [Aşama 13 raporu](reports/13_ayrintili_hata_analizi_raporu.md)

Betik `reports/10_full/validation_predictions.csv` tahminlerini ve `data/processed/` altındaki ham ürün sütunlarını (başlık, marka, doluluk bayrakları) okur; çıktıları `reports/13_errors/` altına yazar. Temizlenmiş metin sütunlarını kullanmadığı için Python 3.12 ve 3.13 ile aynı sonucu verir. Süre yaklaşık 1 dakikadır.

```powershell
./.venv/Scripts/python.exe -B scripts/stage13_error_analysis.py
```

`samples_annotated.csv` dosyasındaki kategoriler elle atanmıştır; betik bu dosyayı yeniden üretmez.

### Aşama 14 — Nihai test

Seçilen FULL-EXP6 ve referans FULL-EXP1, kayıtlı sözlükler, IDF değerleri ve model katsayılarıyla resmî test bölümünde (425.762 eşleşme) bir kez değerlendirilir. Hiçbir şey yeniden eğitilmez. [Aşama 14 raporu](reports/14_nihai_test_raporu.md) · [Sonuçlar](reports/14_test/)

```powershell
./.venv/Scripts/python.exe -B scripts/stage14_test_evaluation.py verify --data-dir data/processed
./.venv/Scripts/python.exe -B scripts/stage14_test_evaluation.py evaluate --data-dir data/processed
```

- `verify`, doğrulama bloklarının SHA-256 özetlerini 10. aşama kayıtlarıyla karşılaştırır ve iki modelin doğrulama tahminlerini arşivle 0 farkla yeniden üretmesini bekler. Python 3.13 ile hazırlanmış veri kopyasının bullet bloğu 10. aşamada farklı bulunduğundan bu kopyayla kontrolün başarısız olması beklenir; Python 3.12.1 ile hazırlanmış veri kullanın.
- `evaluate`, yalnızca `verify` aynı veri klasörüyle geçtiyse çalışır ve `reports/14_test/test_predictions.csv` varsa yeniden çalışmayı reddeder. Test sonuçları kayıtlıdır; yeniden çalıştırmak gerekmez.
- Süre bu makinede yaklaşık 4,5 dakikadır.

### Aşama 15 — Akademik makale

Makale [reports/15_akademik_makale.md](reports/15_akademik_makale.md) dosyasındadır. Yazar adları eklenmelidir.

### Canlı tahmin demosu

[app/](app/) klasöründe, yerel tarayıcıda çalışan bir tahmin arayüzü var. Kullanıcı bir sorgu, ürün başlığı, marka ve bullet metni girer; arayüz FULL-EXP6 ile FULL-EXP1'in E/S/C/I tahminlerini, sınıf olasılıklarını ve kararı en çok etkileyen özellikleri gösterir. Hiçbir şey eğitilmez: vektörleştiriciler ve modeller 14. aşamanın kullandığı fonksiyonlarla kayıtlı sözlük, IDF ve katsayılardan kurulur. Girdi, `prepare_data.clean_text` ile veri hazırlamadaki gibi temizlenir. Ek paket gerekmez, sunucu Python standart kütüphanesiyle yazılmıştır.

```powershell
./.venv/Scripts/python.exe -B app/server.py
```

Ardından `http://127.0.0.1:8501` adresini açın. Model yaklaşık 10 saniyede yüklenir; tek tahmin milisaniyeler sürer.

- **Tutarlılık kontrolü:** `app/verify_demo.py`, ham Amazon dosyalarından başlayıp arayüzün işlem hattıyla 140.016 doğrulama örneğini yeniden tahmin eder ve `reports/10_full/validation_predictions.csv` ile karşılaştırır. Python 3.12.16 ile iki modelde de 0 fark bulundu. Betik ayrıca arayüzdeki tek tıklık örnekleri (`app/examples.json`) üretir. Süre yaklaşık 1 dakikadır.
- **Olasılıklar:** One-vs-rest skorlarına sigmoid uygulanıp toplamı 1'e normalize edilir. Bu, sklearn `predict_proba` ile aynıdır. Dengeli sınıf ağırlıkları nedeniyle olasılıklar kalibre değildir.
- **Katkı tablosu:** Doğrusal modelin tahmin edilen sınıf skoru terimlere ayrılır (özellik değeri × katsayı, sabit terim hariç). Doğrusal modelde bu ayrıştırma tamdır; her özellik için alan (başlık/marka/bullet), blok (sorgu, ürün, kesişim, fark, alan dolu) ve terim gösterilir.

### Sunum

[sunum/](sunum/) klasöründe 22 sahnelik, kaydırmalı bir web sunumu var. `sunum/dist/index.html` dosyasına çift tıklamak yeterli; internet gerekmez. TF-IDF 7, deneyler 13, gelişim 14 ve demo 19. sahnededir. Tuşlar ve geliştirme adımları [sunum/README.md](sunum/README.md) dosyasında.
