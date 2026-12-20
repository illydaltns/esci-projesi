# Sunum konuşma taslağı: üç konuşmacı, eşit dağılım

Toplam süre yaklaşık 15 dakika. 21 sahne var; her konuşmacıya 7 sahne ve yaklaşık 5 dakika düşüyor. Sahne numaraları ekranın sol üstündeki sayaçla (01/21 …) aynı.

| Konuşmacı | Sahneler | Konu | Süre |
|---|---|---|---|
| 1. Ilayda | 1–7 | Problem, hedefler, veri ve temsil (aşama 01–02) | ~5 dk |
| 2. Tuğçe | 8–14 | Pilotlardan model seçimine (aşama 03–12) | ~5 dk |
| 3. Zeynep | 15–21 | Seçilen model, hata analizi, test, sonuç (aşama 13–15) | ~5 dk |

> Not: Eşit süre için bloklar sahne sayısına göre bölündü. 2. blokta Ilayda'nın aşamaları (03–08) ve Zeynep'in 09. aşaması da var. İsterseniz konuşmacı sırasını değiştirebilirsiniz; metin buna göre yazıldığı için devir cümleleri dışında bir şey değişmez.

---

## 1. Konuşmacı: Ilayda (sahne 1–7)

**1 · Açılış**
"Tek bir soruyla başlıyoruz: Bir arama motoru, aradığınız şey ile onun yanında satılan şeyi ayırt edebilir mi? Sağdaki her nokta yaklaşık bin gerçek arama–ürün eşleşmesi; toplam 1,8 milyon. Turuncu kısım tamamlayıcı ürünler: yalnızca %2,2. Bu dengesizlik projedeki neredeyse her kararı etkiledi."

**2 · Problem**
"'iphone 13 kılıf' yazdığınızda gelen her ürün için bir sistemin şu soruyu cevaplaması gerekiyor: Bu ürün aramaya uyuyor mu? Dört cevap var: tam eşleşme, benzeri, tamamlayıcı ve alakasız. En zoru tamamlayıcı: ekran koruyucu kılıf değil ama telefonla birlikte alınıyor."

**3 · Dört soru**
"Projeye dört soruyla başladık. Marka, açıklama ve özellik maddeleri modele yardım eder mi? Hangisi daha çok yardım eder? Tamamlayıcıların 'tam eşleşme' sanılması azalır mı? Daha güçlü bir algoritma fark yaratır mı? Hipotezleri deneylerden önce yazdık; sonuçlara bakıp sorularımızı değiştirmedik."

**4 · Yol haritası**
"Projeyi beş döneme ayrılan 15 aşamada ilerlettik. Her aşamanın sonunda bir karar çıktı ve bir sonraki aşama o karara göre kuruldu. Soldaki şerit hangi aşamada olduğumuzu gösteriyor."

**5 · Aşama 01, veri inceleme**
"Önce veriyi tanıdık. Ham dosyadaki 2,6 milyon eşleşmeden ABD pazarını aldık: 1,8 milyon eşleşme, 97 bin sorgu. İki bulgu öne çıktı. Birincisi, sınıflar çok dengesiz; bu yüzden ana ölçütümüz doğruluk değil, her sınıfı eşit sayan Macro-F1 oldu. İkincisi, açıklamaların yarısı boş; bu yüzden modele her alan için 'dolu mu?' bilgisini de verdik."

**6 · Aşama 02, sızıntısız bölme**
"Aynı sorgu farklı yazımlarla tekrar ediyor. Bu sorgular hem eğitimde hem sınavda olsaydı model ezberleyerek puan alırdı. Bu yüzden aynı metne sahip sorguları tek grupta topladık ve her grubu tek bir bölüme koyduk. Resmî test setini en sona kadar hiç açmadık."

**7 · Temsil (TF-IDF)**
"Model kelimeleri ağırlıklara çevirerek çalışıyor. 'for' gibi her yerde geçen kelimeler az, 'tempered' gibi nadir kelimeler çok ağırlık alıyor. Turuncu çizgiler arama ile ürün adının ortak kelimelerini gösteriyor; modelin ilk ipucu bunlar."

**Devir:** "Veriyi hazırladık, temsilimizi kurduk. İlk denemelerde neler öğrendiğimizi Tuğçe anlatacak."

---

## 2. Konuşmacı: Tuğçe (sahne 8–14)

**8 · Aşama 03, ilk model**
"İlk denemeyi 5.000 sorgu grubundan oluşan küçük bir pilotta yaptık. Her şeye 'E' diyen, hiçbir şey öğrenmeyen bir sistem %69 doğruluk aldı. Bizim modelimiz ise tamamlayıcıların yalnızca %0,55'ini bulabiliyordu. Karar: Modeli doğruluğa göre değil, Macro-F1'e göre seçeceğiz."

**9 · Aşama 04–05, iki ayar**
"Nadir sınıfın hatasını daha pahalı yaptık; C için yaklaşık 12 kat. Macro-F1 0,280'den 0,327'ye çıktı, C'yi bulma oranı %0,55'ten %7,35'e yükseldi. Kelime bölme kuralında fark çok küçük çıktı, sade olan kuralda kaldık."

**10 · Aşama 06, tam veri**
"Eğitim verisini 13,5 kat büyüttük. Eğitimdeki C örneği 2 binden 26 bine çıktı ve model C'leri %7 yerine %32 oranında bulmaya başladı. Bundan sonraki bütün deneyleri tam veride yaptık."

**11 · Aşama 07–08, protokol**
"Ana deneylerden önce kuralları yazdık: marka, açıklama ve özellikler ayrı ayrı açılıp kapanıyor, toplam sekiz koşul. Altyapıyı pilotta test ettik; eski 140 bin tahmin birebir aynı çıktı. Pilottaki farklar kararsızdı, bu yüzden sekiz koşulun hepsini tam veride çalıştırdık."

**12 · Aşama 09, bellek duvarı**
"Tam veride özellik maddelerinin sözlüğünü öğrenmek 9 GiB bellek isteyecekti; bilgisayarda 6 GiB boş yer vardı. Sayımları parça parça diske yazan bir yöntemle tepe belleği 4,8 GiB'ye indirdik. Sonuç scikit-learn ile birebir aynı kaldı."

**13 · Aşama 09–10, sekiz deney** *(1, 2, 3 tuşlarıyla alanları açıp kapatın)*
"Sekiz kombinasyonun hepsini tam veride eğittik. Farklar küçük; eksenin 0,395'ten başladığına dikkat edin. Özellik maddeleri her ölçütü iyileştiren tek alan oldu. Açıklama ise tamamlayıcı hatasını artırdı. En iyi sonuç ürün adı + marka + özellikler kombinasyonundan geldi."

**14 · Aşama 11–12, model ve ayar**
"Daha güçlü algoritmaları da denedik. LinearSVC 2,8 saat eğitim sürdü ama Macro-F1'i 0,376'da kaldı; Naive Bayes ve boosting daha da düşük çıktı. SGD için altı farklı ayar denedik; başlangıç ayarı yine en iyisiydi. Bir ayar doğruluğu yükseltti ama C hatalarını %58'e çıkardı. Macro-F1 bizi bu tuzaktan korudu."

**Devir:** "Modelimizi seçtik. Bu modelin nasıl çalıştığını, nerede yanıldığını ve testte ne aldığını Zeynep anlatacak."

---

## 3. Konuşmacı: Zeynep (sahne 15–21)

**15 · Seçilen model**
"Seçtiğimiz model doğrusal bir model. Metin temizleniyor, TF-IDF'e çevriliyor, ortak ve farklı kelimeler ayrı bloklar olarak ekleniyor. Her eşleşme 320.002 boyutlu bir vektöre dönüşüyor; dört sınıfta toplam 1,28 milyon ağırlık var. Basit bir model olduğu için her kararın hangi kelimeden geldiğini görebiliyoruz."

**16 · Aşama 13, hata analizi**
"Model tamamlayıcıların %52,6'sını aranan ürünün kendisi sanıyor. Ürün adında 'for' ya da 'compatible' gibi bir kelime varsa C'yi bulma oranı %42, yoksa %16. Yani model anlamdan değil, kelime kalıplarından öğreniyor. Elle incelediğimiz 40 hatanın bazıları dünya bilgisi gerektiriyor, bazılarında ise etiketin kendisi tartışmalı."

**17 · Aşama 14, resmî test**
"Test setini tek bir kez açtık. Açmadan önce modelin doğrulama tahminlerini arşivle sıfır farkla yeniden ürettiğini kontrol ettik. 425 bin eşleşmede Macro-F1 0,404 çıktı. Bu, yalnız ürün adına bakan modelden 1,22 puan yüksek ve güven aralığı sıfırı içermiyor. Her şeye E diyen bir sistem daha yüksek doğruluk alırdı ama Macro-F1'i 0,197 olurdu."

**18 · Aşama 15, makale ve demo**
"Sonuçları bir akademik makaleye ve canlı bir demoya dönüştürdük. Demoda bir arama ve ürün yazıp modelin cevabını görebiliyorsunuz. Demonun tahminleri arşivle birebir aynı. Bütün aşamalar repoda tekrar üretilebilir durumda."

**19 · Bilimsel uyarı**
"Sınırlarımızı da açıkça söylemek istiyoruz. Model kelime sayıyor, anlamı görmüyor. Yalnızca ABD ve İngilizce verisiyle çalıştık. Etiketlerin bir kısmı tartışmalı, olasılıklar da kalibre değil. Gerçek bir sistemde sürekli ölçüm ve insan denetimi gerekir."

**20 · Sonraki adımlar**
"Aynı soru arama sıralamasında, 'birlikte alınanlar' önerilerinde ve reklam eşleştirmede de karşımıza çıkıyor. Sonraki adımlar: aramanın aksesuar mı yoksa ana ürün mü istediğini modele vermek, kategori bilgisi eklemek ve cümleyi bütün olarak okuyan modellere geçmek."

**21 · Kapanış**
"Dört sorumuzun cevabı şöyle: Ek bilgiler küçük ama anlamlı bir iyileşme sağladı; en tutarlı katkı özellik maddelerinden geldi; tamamlayıcı hatası azaldı ama hâlâ yüksek; daha güçlü algoritmalar fark yaratmadı. Ana sorumuzun cevabı: Çoğu zaman evet, ama model kelimelere bakıyor, anlamı bilmiyor. Teşekkürler, sorularınızı alabiliriz."

---

## Prova notları

- Her konuşmacı kendi bloğunun son sahnesinde devir cümlesini söyler; bir sonraki konuşmacı ↓ tuşuna basarak başlar.
- Sorular geldiğinde ilgili aşamayı yapan kişi cevaplar: 01–08 Ilayda, 09 ve 13–15 Zeynep, 10–12 Tuğçe.
- Her blok yaklaşık 5 dakika. Bir sahnede 40–45 saniyeden fazla kalmamaya çalışın.
