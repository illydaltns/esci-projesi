# Aşama 11 deney planı

Protokolde RQ4/H4 için sabit model adı, aday sayısı veya Transformer zorunluluğu bulunmuyor. Ana referans 10. aşamanın FULL-EXP6 koşulu. Sorgu, başlık, marka ve bullet alanları ile 1.253.047 eğitim ve 140.016 doğrulama eşleşmesi sabit tutulacak. FULL-EXP7 C F1 yalnız tarihsel bağlamdır.

- **Complement Naive Bayes** aynı 320.002 sütunlu, negatif olmayan aşama 10 TF-IDF bloklarını kullanır. Seyrek parçalarla partial_fit, alpha=1, norm=False, force_alpha=True. Tam eğitim sınıf sıklıklarından Balanced ağırlıklar. Eğitim deterministiktir. Farklı bir sınıflandırıcıyı aynı gösterimle karşılaştırır.
- **Histogram Gradient Boosting** aynı bloklardaki sorgu, ürün, kesişim ve mutlak fark parçalarının satır başına terim sayısını, ağırlık toplamını ve kareler toplamını, ayrıca marka ve bullet doluluk işaretini kullanır. 32 sayısal özellik üzerinde eğitilir. Sığ ağaç topluluğu alanlar arası doğrusal olmayan ilişkileri sınar. Sonuç model ile sıkıştırılmış gösterimin birleşik etkisidir. max_iter=60, max_leaf_nodes=31, max_bins=63, learning_rate=0.1, l2_regularization=1, min_samples_leaf=20, class_weight=balanced, early_stopping=False, random_state=42.

İki aday için 4.096 eğitim ve 1.024 doğrulama kaydıyla teknik ön kontrol yapılacak. Bu adım model seçimi için puan üretmeyecek. Ardından iki aday da tam veride eğitilecek. Eksik alanlar mevcut sıfır blokları ve doluluk işaretleriyle korunacak. Her iki aday aynı train-only TF-IDF/IDF kayıtlarına dayanacak. Ağaç kutuları yalnız eğitimde öğrenilecek. Resmî test kullanılmayacak.

12 mantıksal işlemci, 7,73 GiB RAM, başlangıçta yaklaşık 1,62 GiB kullanılabilir RAM ve 91 GiB boş disk görüldü. GTX 1650 4 GiB VRAM ve sürücü 461.88 ile görüldü. İki CPU adayı mevcut scikit-learn ortamıyla çalışır. Dört sayısal iş parçacığı kullanılacak. Büyük seyrek matris yoğunlaştırılmayacak. Ağaç girdisi yaklaşık 153 MiB float32 özetlerden oluşacak. Transformer bu aşamanın aday listesine alınmadı.

Ana ölçüt Macro-F1. Accuracy, C precision/recall/F1, C → E, E recall, eğitim ve tahmin süreleri ile örneklenmiş tepe RSS de raporlanacak. 09'daki eşleştirilmiş sorgu grubu bootstrap yöntemi, seed 42 ve 2.000 tekrar kullanılacak. Ayarlar doğrulama sonuçlarını görmeden sabitlendi.
