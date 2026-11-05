# Amazon ESCI Veri Hazırlama Raporu
Bu rapor 02_veri_hazirlama.ipynb tarafından hesaplanan sonuçlardan üretilmiştir.

## Amaç ve kapsam
ABD büyük sürümü: 1,818,825 eşleşme, 1,215,854 katalog ürünü. E/S/C/I sınıfları korunmuştur. EDA sayımları doğrulandı. Eksik alan nedeniyle kayıt silinmedi; dengeleme yapılmadı. Bu kapsam tam veriyle eğitim taahhüdü değildir.

## Kesinleşen kurallar
Sorgu gruplama: Unicode NFKC + casefold + boşluk birleştirme + strip; noktalama korunur. query_id ile normalize metin ortak bağlı bileşenlerde tutulur. İlk hazırlamada sıralanmış grupların RandomState(42) permütasyonundan ceil(%10) grup seçilmişti. Bu çalıştırmada mevcut atamalar okunarak birebir korundu; yeniden grup seçilmedi.
Validation resmî train gruplarının %10.0003, satırlarının %10.0509 bölümüdür. Grup büyüklükleri farklı olduğu için satır oranı tam %10 değildir.

## Bölümler ve sınıflar
- test: 425,762 eşleşme; 22,458 grup; 22,458 query_id; 360,873 benzersiz ürün.
  - E: 277,348 (%65.14).
  - S: 95,054 (%22.33).
  - C: 10,922 (%2.57).
  - I: 42,438 (%9.97).
- train: 1,253,047 eşleşme; 67,399 grup; 67,399 query_id; 901,890 benzersiz ürün.
  - E: 873,213 (%69.69).
  - S: 246,400 (%19.66).
  - C: 26,054 (%2.08).
  - I: 107,380 (%8.57).
- validation: 140,016 eşleşme; 7,489 grup; 7,489 query_id; 130,305 benzersiz ürün.
  - E: 96,997 (%69.28).
  - S: 27,859 (%19.90).
  - C: 3,073 (%2.19).
  - I: 12,087 (%8.63).

## Gruplama ve örtüşmeler
Train-validation query_id, normalize sorgu ve query_group kesişimleri sıfırdır. Tüm bölümlerde dört sınıf vardır. Toplam 52 kontrol geçti. Test kimlikleri ve etiketleri, tüm ham eşleşme sütunları ve önceki EDA dosyaları doğrulandı.
- train / validation, query_id: 0 ortak değer.
- train / test, query_id: 1 ortak değer.
- validation / test, query_id: 0 ortak değer.
- train / validation, query_normalized: 0 ortak değer.
- train / test, query_normalized: 1 ortak değer.
- validation / test, query_normalized: 0 ortak değer.
- train / validation, query_group: 0 ortak değer.
- train / test, query_group: 1 ortak değer.
- validation / test, query_group: 0 ortak değer.
- piano: resmî test → test, 31 eşleşme; query_id=[79706].
- piano: resmî train → train, 3 eşleşme; query_id=[79706].
piano resmî train/test örtüşmesi korunur; yeni train-validation ayrıklığıyla karıştırılmamalıdır. Testteki sorgular grupları bağlamak için kullanılır, validation seçimi yalnızca resmî train gruplarında yapılır. Ürün ayrıklığı zorlanmaz.

## Temizlik gözlemleri
Ham alanlar ve başlangıç bulunabilirlik işaretleri ayrı saklanır. Başlık/markada entity ve boşluk düzenlemesi; açıklama/özellikte ayrıca HTMLParser ve bilinen etiket listesi kullanılır. Etiketler boşlukla ayrılır. Önce entity çözümü kaçışlanmış HTML’yi açar, parser sonrasındaki çözüm metin düğümlerini düzeltir. Son aşama boşluk birleştirmedir. HTML olmayan karşılaştırmalar korunur. Küçük harfe dönüştürme, sayı/noktalama/stopword silme, kökleme, kırpma ve tokenizasyon yoktur.
Aşağıdaki istatistiklerin paydası yeni train ile ilişkili benzersiz ürünlerdir; aynı ürün başka bölümde de bulunabilir. Katalog toplamları CSV’de ayrıca verilmiştir.
- product_title: 901,890 üründe başlangıçta 901,890 dolu; sonra 901,890 dolu; 3,702 değişmiş; doluyken boşalan 0. Toplam karakter 95,977,420 → 95,975,410.
- product_brand: 901,890 üründe başlangıçta 850,807 dolu; sonra 850,807 dolu; 137 değişmiş; doluyken boşalan 0. Toplam karakter 8,295,260 → 8,294,937.
- product_description: 901,890 üründe başlangıçta 474,907 dolu; sonra 474,825 dolu; 271,012 değişmiş; doluyken boşalan 82. Toplam karakter 401,937,430 → 373,411,154.
- product_bullet_point: 901,890 üründe başlangıçta 774,103 dolu; sonra 774,103 dolu; 745,983 değişmiş; doluyken boşalan 0. Toplam karakter 528,214,984 → 527,979,342.

### Eğitim ürünlerinden örnekler
Tam metinler prep_temizlik_ornekleri.csv içindedir; burada okunabilirlik için alıntılar kısaltılmıştır (Parquet metinleri kırpılmadı).
- product_title, B07RP5K14J: ham 'Aintier Alternators ABO0229 IA1163 400-24039 13853 Compatible with TT 2000-2006 1.8L/2004-2006 3.2L For Beetle 1999-2001/2005 1.8L 1999-2006 1.9L\xa0(Diesel) 1999-2005 2.0L' → temiz 'Aintier Alternators ABO0229 IA1163 400-24039 13853 Compatible with TT 2000-2006 1.8L/2004-2006 3.2L For Beetle 1999-2001/2005 1.8L 1999-2006 1.9L (Diesel) 1999-2005 2.0L'; elle tanımlanmış ürün ifadeleri korundu: True.
- product_description, B07G7F6JZ6: ham '<p><b>Emraw Pre-Sharpened #2 HB Wood Pencils - Pack of 8 Pre-Schoolers Pencils</b></p><p>Looking for pencils for kid, office or every day general purpose repetitive use? Tired of pencils that do not sharpen well? Disappo' → temiz 'Emraw Pre-Sharpened #2 HB Wood Pencils - Pack of 8 Pre-Schoolers Pencils Looking for pencils for kid, office or every day general purpose repetitive use? Tired of pencils that do not sharpen well? Disappointed having bro'; elle tanımlanmış ürün ifadeleri korundu: True.
- product_description, B00JGFOVPA: ham '<style type="text/css">td{text-align:left}</style> Features:<br><br>Elite storage for a hitter\'s best friend.<br>Dual-zippered main compartment for easy storage.<br> Easy-access zip pocket for quick, convenient storage.<' → temiz "Features: Elite storage for a hitter's best friend. Dual-zippered main compartment for easy storage. Easy-access zip pocket for quick, convenient storage. Water-resistant coated bottom. Screen Swoosh design trademark. Di"; elle tanımlanmış ürün ifadeleri korundu: True.
- product_bullet_point, B003O0MNGC: ham 'Virtually silent at less than 0.3 sones\nPrecision engineered with DC brushless motor for extended reliability\nEasily switch in and out of humidity sensing mode by toggling wall switch\nENERGY STAR qualified for efficient ' → temiz 'Virtually silent at less than 0.3 sones Precision engineered with DC brushless motor for extended reliability Easily switch in and out of humidity sensing mode by toggling wall switch ENERGY STAR qualified for efficient '; elle tanımlanmış ürün ifadeleri korundu: True.
- product_bullet_point, B00MARNO5Y: ham 'Super quiet 80CFM energy efficient fan virtually disappears into the ceiling leaving only a recessed light in view\nMay be installed over shower when wired to a GFCI breaker and used with a PAR30L 75W (max) CFL\nBulb not i' → temiz 'Super quiet 80CFM energy efficient fan virtually disappears into the ceiling leaving only a recessed light in view May be installed over shower when wired to a GFCI breaker and used with a PAR30L 75W (max) CFL Bulb not i'; elle tanımlanmış ürün ifadeleri korundu: True.

### Sınırlı temizlik kontrolü ve düzeltme
İşlem öncesi hazırlanmış veriden yeniden hesaplanan, train ile ilişkili boşalmış açıklama: 82. Güncel boşalmış açıklama: 82. Tüm ham ve temiz metinler prep_bosalan_aciklamalar.csv içinde tam saklanır.
Değerlendirme dağılımı: {'yalniz_bicimlendirme': 82}. Belirsiz kayıt: 0. Kesin biçimlendirme sınıfı yalnızca tam metni boşluk/NBSP ve attributesiz p/br/b/li etiketlerinden oluşan kayıtlara verilir; başka her içerik belirsizdir. İncelenen biçimlendirme kayıtlarında anlamlı ürün metni görülmedi. Boş metin için içerik uydurulmadı, eşleşme silinmedi.
Script/style içeriklerini bırakan eski kural düzeltildi: etiketin içindeki kod da dışarıda tutulur. Politika yalnızca eğitim ürünlerindeki incelemeyle kesinleştirildi ve tüm ürünlere aynı şekilde uygulandı.
- product_description: gerçek script bloklu ürün 0; train ürün paydası 901890.
- product_description: gerçek style bloklu ürün 1; train ürün paydası 901890.
- product_bullet_point: gerçek script bloklu ürün 0; train ürün paydası 901890.
- product_bullet_point: gerçek style bloklu ürün 0; train ürün paydası 901890.
- B00JGFOVPA (product_description, style): önceki kod kalıntısı True; güncel kod kalıntısı False. Gerçek HTMLParser açılış olayı; blok içi metin ürün açıklaması olarak değerlendirilmez.
- B07MNTHW6J (product_bullet_point, gercek_etiket_yok): önceki kod kalıntısı False; güncel kod kalıntısı False. Regex adayı; parser gerçek script/style açılışı görmedi. Bozuk < + satırsonu + Style: ürün ifadesidir.
Gerçek CSS örneği B00JGFOVPA: td{text-align:left} kaldırıldı; ürünün 36"L x 9"W x 10"H ölçüleri, 600D polyester malzemesi ve blok dışındaki tüm açıklaması elle yazılmış tam beklenen çıktı ile doğrulandı. Gerçek script bulunmadıysa sentetik script testinin geçmesi gerçek veri bulgusu olarak yorumlanmaz.
Beklenen çıktıları elle yazılmış 21 sentetik test ve 6 gerçek eğitim ürünü kontrol edildi. Referans artık aynı parser ile üretilmiyor. Attribute ve script/style içindeki sayılar ürün bilgisi olarak sayılmıyor. Seçilmiş testler bütün veride kusursuz koruma garantisi değildir.
HTMLParser script/style içini ham metin olarak işler; iç içe açılış benzeri metinler yeni düğüm sayılmaz. Eşleşen kapanıştan sonrası korunur. Kapanmayan blokta kalan metin dışarıda tutulduğundan bozuk HTML gerçek metni de gizleyebilir; tarayıcı düzeyinde DOM onarımı ve çok katmanlı kaçışlarda kusursuz çıkarım garanti edilmez.
Başlangıç *_available ham doluluğu göstermeye devam eder; *_clean_available temiz metnin boş olmadığını ayrıca gösterir. Ham ürün metinleri kaynakla, başlangıç göstergeleri önceki hazırlanmış tabloyla eşit doğrulandı. Mevcut example_id → analysis_split eşlemesi işlem öncesi/sonrası ve geri okuma ile birebir aynı; eşleşme Parquet SHA-256 özeti değişmedi.
Sentetik kontrollerde USB 3.0, RTX 3060 / 12 GB, X-123, karşılaştırma işaretleri ve kaçışlanmış HTML doğrulandı. Bu örnekler bütün ürün bilgisinin kusursuz korunduğuna dair garanti değildir; seçilmiş gerçek örneklerin tam metinleri incelemeye açıktır.

## Kaydedilen dosyalar ve kullanım
- notebooks/02_veri_hazirlama.ipynb: çalıştırılmış hazırlama ve denetimler.
- data/processed/us_products_prepared.parquet: ürün/pazar anahtarı, dört ham alan, *_clean, başlangıç *_available ve güncel *_clean_available.
- data/processed/us_matches_split.parquet: ham sorgu ve kimlikler, etiket ve sürümler, query_normalized, query_group, original_split, analysis_split.
- data/processed/preparation_config.json: deney alanları, politika, sürümler, ham/çıktı SHA-256.
Birleştirme: matches.merge(products, on=["product_id", "product_locale"], how="left", validate="many_to_one"). Model sorgusu query alanıdır; query_normalized yalnızca gruplama içindir. Ürün metinleri eşleşmelere çoğaltılarak diske yazılmadı. Kimlik, etiket ve split model metnine eklenmez.

## Sınırlılıklar ve açık kararlar
HTML temizliği bilinen etiketleri işler; bilinmeyen etiketler literal tutulur. Bozuk HTML ve çok katmanlı kaçışlarda kusursuz içerik çıkarımı iddiası yoktur. Politika split sonuçlarına göre değiştirilmedi. Temizliğin model başarısını artırdığı henüz ölçülmedi. Yalnızca ABD pazarı incelendi.
Model/tokenizer, alan sırası ve ayırıcı, temsil biçimi, token bütçesi/kırpma, pilot eğitim büyüklüğü ve donanım maliyeti sonraki aşamada kararlaştırılmalıdır. Aynı örnekler ve aynı modelle dört kümülatif alan deneyi yürütülecektir. Macro-F1, sınıf bazlı P/R/F1, karışıklık matrisi ve C→E hatası izlenmelidir. Model eğitimi başlatılmadı.

## Ayrıntılı kontrol tabloları
- [prep_kapsam.csv](tables/prep_kapsam.csv)
- [prep_bolumler.csv](tables/prep_bolumler.csv)
- [prep_siniflar.csv](tables/prep_siniflar.csv)
- [prep_ortusmeler.csv](tables/prep_ortusmeler.csv)
- [prep_piano.csv](tables/prep_piano.csv)
- [prep_script_style_sayim.csv](tables/prep_script_style_sayim.csv)
- [prep_temizlik_senaryolari.csv](tables/prep_temizlik_senaryolari.csv)
- [prep_temizlik_ozeti.csv](tables/prep_temizlik_ozeti.csv)
- [prep_bosalan_aciklamalar.csv](tables/prep_bosalan_aciklamalar.csv)
- [prep_script_style_ornekleri.csv](tables/prep_script_style_ornekleri.csv)
- [prep_temizlik_ornekleri.csv](tables/prep_temizlik_ornekleri.csv)
- [prep_eslesmeyen_urunler.csv](tables/prep_eslesmeyen_urunler.csv)
- [prep_kontroller.csv](tables/prep_kontroller.csv)
- [prep_sha256.csv](tables/prep_sha256.csv)