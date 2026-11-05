# Amazon ESCI Veri Madenciliği Projesi

Bu proje, e-ticaret arama motorlarında kullanıcı sorguları ile ürünler arasındaki anlamsal ilgililik ilişkisini dört sınıflı (**Exact, Substitute, Complement, Irrelevant**) bir yapıda modellemeyi amaçlayan veri madenciliği araştırmasıdır.

Mevcut aşama **veri keşfi ve hazırlama sonrasında sorgu + başlık kullanan ilk CPU temel model pilotudur**. Pilot yalnızca mevcut train içinden seçilmiş sorgu gruplarıyla eğitilir ve mevcut validation üzerinde değerlendirilir; test değerlendirmesi ve hiperparametre araması yapılmaz.

---

## 1. Projenin Amacı ve Araştırma Tasarımı

Amazon ESCI (Shopping Queries Dataset) veri kümesi üzerinde sorgu–ürün eşleşmelerinin sınıflandırılması hedeflenmektedir:
- **E / Exact (Doğrudan Karşılık):** Kullanıcının arama niyetini tam olarak karşılayan ürün.
- **S / Substitute (Alternatif / İkame):** Aranan ürünün yerine geçebilecek işlevsel alternatif ürün.
- **C / Complement (Tamamlayıcı):** Aranan ürünle birlikte kullanılan aksesuar veya ek ürün.
- **I / Irrelevant (İlgisiz):** Arama amacıyla anlamsal olarak örtüşmeyen ürün.

İleride aynı model omurgası ve sabit veri bölünmeleri üzerinde şu **dört kademeli girdi deneyi** karşılaştırılacaktır:
1. `Sorgu + Başlık`
2. `Sorgu + Başlık + Marka`
3. `Sorgu + Başlık + Marka + Açıklama`
4. `Sorgu + Başlık + Marka + Açıklama + Madde Madde Özellikler`

> **Metodolojik Not:** Bu kademeli tasarım, eklenen her alanın önceki alanlar mevcutken sağladığı kümülatif katkıyı ölçer; alanların bağımsız tekil katkısını kanıtlamaz. Genel dört sınıflı başarının (Macro-F1) yanı sıra, özellikle e-ticaret arama deneyiminde kritik olan **Complement $\rightarrow$ Exact** hatasına odaklanılacaktır.

---

## 2. Proje Dosya Yapısı

Proje, gereksiz betik ve yedeklerden arındırılmış sade bir mimariye sahiptir:

```text
esci-projesi/
├── data/                                             # Ham Parquet veri dosyaları (Git dışında)
│   ├── shopping_queries_dataset_examples.parquet     # Eşleşme tablosu (2,62M satır)
│   └── shopping_queries_dataset_products.parquet     # Ürün katalog tablosu (1,81M satır)
├── notebooks/
│   └── 01_veri_inceleme.ipynb                        # Açıklamalı veri keşfi notebook’u
├── reports/
│   ├── veri_inceleme_raporu.md                       # Notebook tarafından otomatik üretilen rapor
│   ├── tables/                                       # 25 adet sayısal analiz tablosu (CSV)
│   └── figures/                                      # Sınıf ve eksiklik grafikleri (PNG)
├── .gitignore                                        # Veri, ortam ve geçici dosya kuralları
├── README.md                                         # Proje kılavuzu ve dokümantasyon
└── requirements.txt                                  # Doğrudan proje bağımlılıkları
```

> ⚠️ **Önemli Kural:** `reports/veri_inceleme_raporu.md` raporu ve `reports/tables/*.csv` dosyaları doğrudan `01_veri_inceleme.ipynb` notebook'u tarafından otomatik olarak üretilmektedir. Notebook baştan sona çalıştırıldığında bu çıktılar yenilenir. **Rapor dosyasını elle düzenlemeyiniz.**

---

## 3. Ortam Kurulumu ve Çalıştırma (PowerShell)

Proje klasöründe Python 3.12 ile:

```powershell
# 1. Sanal ortamı etkinleştirin (mevcut .venv varsa yeniden oluşturmayın)
.\.venv\Scripts\Activate.ps1

# 2. Gerekli doğrudan paketleri kurun
python -m pip install -r requirements.txt

# 3. İsteğe bağlı: Jupyter kernelspec'i kaydedin
python -m ipykernel install --user --name esci_venv --display-name "Python (ESCI .venv)"
```

### Notebook'u Çalıştırma:
- **VS Code Arayüzünde:** `notebooks/01_veri_inceleme.ipynb` dosyasını açıp sağ üst köşeden `Python (ESCI .venv)` veya `.venv/Scripts/python.exe` çekirdeğini seçerek **Run All** (Tümünü Çalıştır) butonuna basabilirsiniz.
- **Komut Satırından:**
  ```powershell
  .\.venv\Scripts\python.exe -m nbclient notebooks/01_veri_inceleme.ipynb
  ```

Çalıştırma sırasında ham Parquet dosyaları yalnızca salt-okunur (read-only) açılır; hiçbir ham kayıt silinmez veya değiştirilmez. Hesaplamalar birkaç dakika sürer ve tamamlandığında `reports/` altındaki rapor, tablolar ve grafikler otomatik olarak güncellenir.

---

## 4. Kaynaklar ve Veri Lisansı

- Veri Seti: [Amazon Science ESCI Dataset](https://github.com/amazon-science/esci-data) (Apache 2.0 Lisansı).


## Veri hazırlama aşaması

`notebooks/02_veri_hazirlama.ipynb` ABD büyük sürümünü hazırlar. Yalnızca resmî train içinden sorgu kimliği ve normalize metnin ortak bağlı bileşenleriyle yaklaşık %10 validation ayrılır (random_state=42). Resmî test korunur. Eksik ürün alanları kayıt eleme sebebi değildir.

Notebook’u `.venv/Scripts/python.exe` çekirdeğiyle temiz kernelde **Run All** ile çalıştırın. Mevcut EDA notebook’u ve çıktıları değiştirilmez. Yeni rapor `reports/veri_hazirlama_raporu.md`, kontrol tabloları `reports/tables/prep_*.csv` yollarına yazılır.

Hazırlanan veri `data/processed/` altındadır:
- `us_products_prepared.parquet`: ürün/pazar anahtarı, ham/temiz metinler ve başlangıç bulunabilirlik işaretleri.
- `us_matches_split.parquet`: sorgu, kimlik, etiket, sürüm, original_split, analysis_split ve query_group.
- `preparation_config.json`: deney alanları, hazırlama politikası, ortam sürümleri ve veri SHA-256 özetleri. Config dosyasının özeti `prep_sha256.csv` içindedir.

Tablolar `product_id + product_locale` ile many-to-one birleştirilir. Dört ayrı birleşik uzun metin üretilmez. Bu aşamada eğitim, TF-IDF öğrenimi, tokenizer indirme veya tokenizasyon yapılmaz. HTML için standart Python `html.parser.HTMLParser` kullanıldığından ek bağımlılık gerekmez. Model, alan sırası/ayırıcı ve token bütçesi pilot aşamada kararlaştırılacaktır.


## Sorgu + başlık temel model pilotu

`notebooks/03_baseline_pilot.ipynb` dosyasını proje `.venv/Scripts/python.exe` çekirdeğiyle temiz kernelde **Run All** ile çalıştırın. Paketler `requirements.txt` içinde sabit sürümlerle kayıtlıdır.

Pilot, sıralanmış mevcut train gruplarından random_state=42 ile 5.000 grup seçer; grupların tüm eşleşmelerini ve validation'ın tamamını kullanır. Yalnızca `query` ve `product_title_clean` metinleri modele girer. Pilot train üzerinde öğrenilen ortak TF-IDF sözlüğüyle seyrek `[Q, T, Q*T, |Q-T|]` blokları kurulur. Dummy ve tek başlangıç ayarlı SGD karşılaştırılır; test örnekleri modelleme için okunmaz, test tahmini/metriği hesaplanmaz.

Çıktılar:
- `reports/baseline_pilot_raporu.md`: gerçek validation sonuçları, hata örnekleri ve süre/bellek yorumu.
- `reports/pilot_config.json`: örneklem, veri hashleri, temsil/model ayarları ve paket sürümleri.
- `reports/tables/pilot_*.csv`: seçilen kimlikler/gruplar, sınıf dağılımları, metrikler, tahminler, matris/süre/bellek ve bütünlük kontrolleri.
- `reports/figures/pilot_*.png`: ham ve satır normalize validation karışıklık matrisleri.

Pilot kendi çıktılarını yeniler; mevcut EDA, hazırlama çıktıları ve veri dosyaları değiştirilmez. Bu çalışma tam train eğitimi veya dört alan karşılaştırması değildir. RSS ölçümleri aşama sınırlarında anlıktır; gerçek tepe RAM diye yorumlanmamalıdır.


## Sınıf ağırlığı kontrollü karşılaştırması

`notebooks/04_sinif_agirligi_karsilastirma.ipynb` önceki pilotun kaydedilmiş example_id/query_group listelerini kullanır; yeniden örnekleme yapmaz. Aynı sorgu + başlık metinleriyle önceki config'ten alınan TF-IDF bir kez fit edilir ve sözlük/IDF özetleri karşılaştırılır. Aynı seyrek özellikler ve satır sırası üzerinde yalnızca SGD `class_weight=None` / `class_weight="balanced"` farkı incelenir.

Proje `.venv/Scripts/python.exe` çekirdeğiyle temiz kernelde **Run All** kullanın. Önceki pilot tahminleri example_id üzerinden yeniden üretim kontrolüne alınır. Çıktılar `reports/sinif_agirligi_raporu.md`, `reports/weight_config.json`, `reports/tables/weight_*.csv` ve `reports/figures/weight_*.png` yollarına yazılır. Önceki dosyalar ve split atamaları korunur; test değerlendirilmez. Complement kazanımları precision, Exact Recall ve diğer sınıfların değişimleriyle birlikte yorumlanır; nihai sınıf ağırlığı politikası otomatik seçilmez.
