# Pilot Deney Sonuçları — Kısıtsız ve Kısıtlı FGSM ve PGD Saldırıları (UNSW-NB15)

**Hazırlayan:** Ömer · **Tarih:** 7 Kasım 2026, kontrol deneyi eklendi 13 Kasım 2026 · **Durum:** Keşif amaçlı pilot (3 seed). Tam deneylerde 10 seed, doğrulama kümesi ve önceden kayda alınmış analiz planı kullanılacak.

## 1. Amaç

Önerilen yöntemin uygulanabilir olup olmadığını başvurudan önce görmek. Aynı sinir ağı modeline kısıtsız (K0) ve gerçekçi kısıtlı (K1, K2) FGSM saldırıları uygulandı. Her senaryoda şunlar ölçüldü: saldırı başarısı, değiştirilen özellikler, değişiklik büyüklüğü ve üretilen örneklerin kısıtları sağlayıp sağlamadığı.

## 2. Deney kurulumu

- **Veri:** UNSW-NB15 resmi training ve testing CSV'leri birleştirildi (257.673 satır). 42 özellik + etiket üzerinden **birebir kopya satırlar silindi** (103.575 satır, %40,2), kalan 154.098 satır %70/%30 tabakalı bölündü (seed 42).
  - Train: 107.868 satır, test: 46.230 satır, ikisinde de saldırı oranı %44,37.
  - Kopyalar silinmezse aynı satır hem eğitim hem test kümesine düşüyor ve sonuçlar olduğundan iyi çıkıyor.
- **Ön işleme:** `proto`, `service` ve `state` sütunlarına one-hot kodlama, 39 sayısal sütuna MinMax ölçekleme uygulandı (ikisi de sadece eğitim verisiyle fit edildi). Toplam 195 girdi.
- **Model:** MLP 195→128→64→2, ReLU, Adam (lr = 0,001), 20 epoch, batch 64. Mimari ve hiperparametreler Heydari & Nyarko (2025) ile aynı.
- **Tehdit modeli:** ekteki tehdit modeli belgesi (pilot v1.0 ile çalıştırılmış, v1.1'de K2'ye paket boyutu sınırı eklenmiştir). 42 özelliğin her biri gerekçesiyle sınıflandırıldı:
  - Değiştirilemez: protokol, servis, durum, sunucu tarafı özellikleri, TTL, pencere sayaçları.
  - Sadece artırılabilir: `dur`, `spkts`, `sbytes`, `sjit`, `ackdat`, `tcprtt`.
  - İki yönde değişebilir: `smean`, `sload`, `rate`, `sinpkt`.
- **Kısıt seviyeleri:**
  - **K0 — kısıtsız:** 195 sütunun hepsi ε içinde değişebilir. Literatürdeki ve referanstaki kurgu bu.
  - **K1 — maske + sınırlar:** Sadece izinli 10 sütun değişir, artırılabilirler azalamaz, değerler [0,1] içinde kalır, one-hot sütunlar sabit.
  - **K2 — K1 + tutarlılık:** Sadece 5 temel sütun (`dur`, `spkts`, `sbytes`, `sjit`, `ackdat`) pertürbe edilir. Türetilmiş özellikler veride doğrulanmış ilişkilerle yeniden hesaplanır:
    - `smean = ⌊sbytes/spkts + 0,5⌋` (veride %100 tutuyor)
    - `rate = (spkts+dpkts−1)/dur` (%99,93)
    - `tcprtt = synack + ackdat` (%100)
    - `sload`, `sinpkt`, `dload` ve `dinpkt` her satırın kendi sapması korunarak oranla güncellenir.
    - Paket ve bayt sayıları tam sayıya yuvarlanır.
  - **K2+boyut (tehdit modeli v1.1, kalıcı):** K2'ye ek olarak ortalama paket boyu fiziksel aralıkta (24–1504 bayt) tutulur. Bayt eklenirse paket, paket eklenirse bayt eklenir.
  - **K1+sttl (duyarlılık analizi):** K1'e ek olarak TTL değeri serbest bırakılır (bkz. Bulgu 5).
- **Saldırı:** FGSM (L∞), ε ∈ {0,01; 0,05; 0,10; 0,15; 0,20}. Sadece test kümesindeki **saldırı** örneklerine uygulandı (n = 20.513).
- **Kaçış oranı:** Temizken doğru yakalanan saldırı örneklerinden, saldırı sonrasında "normal" denenlerin oranı.
- **Tekrar:** Model 3 farklı seed ile eğitildi (42, 43, 44). Değerler ortalama ± standart sapma olarak verilmiştir.

## 3. Sonuçlar

### 3.1 Temiz veri performansı (test, 3 seed)

| Accuracy | Precision | Recall | F1 | Yanlış alarm (FPR) |
|---|---|---|---|---|
| %89,83 ± 0,09 | 0,904 ± 0,013 | 0,864 ± 0,017 | 0,883 ± 0,003 | %7,4 ± 1,2 |

Karşılaştırma: Heydari & Nyarko (2025) temel NN için %78,56 accuracy (P 0,85, R 0,81), RF için %95,18 raporluyor (Bölüm 6.2). Bölme, kodlama (onlarda kategorik kodlar, bizde one-hot), ölçekleme (onlarda z-score, bizde MinMax) ve kopya silme farklı olduğu için kıyas büyüklük mertebesi düzeyindedir.

### 3.2 Kaçış oranı (%, ortalama ± ss, 3 seed) — Grafik 1

| Senaryo | ε=0,01 | ε=0,05 | ε=0,10 | ε=0,15 | ε=0,20 |
|---|---|---|---|---|---|
| **K0 kısıtsız** | 27,5 ± 5,4 | 41,6 ± 13,6 | 37,2 ± 18,0 | **39,5 ± 17,3** | 41,3 ± 16,7 |
| **K1** | 3,3 ± 0,6 | 5,7 ± 0,8 | 5,0 ± 1,3 | **4,1 ± 1,7** | 3,8 ± 1,8 |
| K1 + sttl serbest | 3,4 ± 0,5 | 6,0 ± 0,9 | 5,4 ± 1,4 | 4,6 ± 1,8 | 4,4 ± 1,9 |
| K2 | 4,1 ± 2,3 | 6,3 ± 7,2 | 1,1 ± 0,5 | 0,6 ± 0,1 | 0,6 ± 0,1 |
| **K2 + paket boyutu** | 4,0 ± 2,3 | 6,1 ± 7,2 | 1,0 ± 0,5 | **0,6 ± 0,1** | 0,6 ± 0,1 |

### 3.3 Değişiklik büyüklüğü ve geçerlilik (ε = 0,15) — Grafik 2 ve 3

| Senaryo | Değişen sütun (L0) | L2 | L∞ | K1 kurallarını ihlal eden örnek | K2 tutarlılığını ihlal eden örnek |
|---|---|---|---|---|---|
| K0 | 49,5 | 0,94 | 0,15 | %100 | %98,9 |
| K1 | 7,3 | 0,36 | 0,15 | %0 | %100 |
| K2 + paket boyutu | 7,7 | 0,47 | 0,39 | %0 | %0 |

**K0 örneklerinde ihlal edilen kurallar:** değiştirilemez bir sütun değişti (%100), protokol/servis/durum kodlaması bozuldu (%100), saldırının zorunlu bayt/paket/süresi azaldı (%79), paket/bayt tam sayı değil (%91), `sbytes ≠ spkts×smean` (%89), `tcprtt ≠ synack+ackdat` (%80), `rate` tutarsız (%56).

**K1 örneklerinde ihlal edilen kurallar** (sadece izinli sütunlar değişmesine rağmen): `sbytes ≠ spkts×smean` (%99,99), `rate` tutarsız (%99,8), paket/bayt tam sayı değil (%88), `tcprtt` tutarsız (%75).

Karşılaştırma tabanı: temiz (gerçek) trafikte bu tutarlılık kurallarını ihlal eden satır oranı %0,17.

### 3.4 Örnek (seed 42, ε = 0,15, saldırı sonrası "normal" denen örnekler)

| Özellik | K0 öncesi → sonrası | K1 öncesi → sonrası | K2+boyut öncesi → sonrası |
|---|---|---|---|
| sbytes (bayt) | 836 → **24** (azaldı) | 1.170 → 1.170 | 796 → 38.664 |
| spkts (paket) | 10 → 1.607 | 10 → 10 | 14 → 1.611 |
| smean (ort. paket boyu) | 84 → 24 | 117 → **24** (1.170/10 olmalı) | 57 → 24 (= 38.664/1.611) |
| dur (s) | 0,68 → 9,68 | 0,72 → 9,72 | 2,09 → 11,09 |
| sload (bit/s) | 8.858 → ~0 | 11.692 → **898 milyon** (süre arttığı hâlde) | 2.829 → 25.923 |
| sttl | 62 → **23,75** (değiştirilemez, tam sayı değil) | 254 → 254 | 254 → 254 |
| dbytes (sunucu) | 1.166 → **~0** (sunucu cevabı silindi) | 268 → 268 | 764 → 764 |

### 3.5 Kontrol deneyi: çok adımlı PGD ve göreli bütçe — Grafik 4

FGSM'de K2'nin çok düşük çıkmasının (%0,6) kısıtlardan mı yoksa saldırının zayıflığından mı kaynaklandığını ayırmak için aynı üç modelde PGD ile kontrol deneyi yapıldı.

- **PGD ayarları:** 50 adım, adım boyu 2,5ε/50, 5 rastgele başlangıç noktası, ε = 0,15. Onarım her adımdan sonra uygulanıyor. K2'de türetilmiş özelliklerin temel özelliklere bağımlılığı gradyan hesabına dahil ediliyor.
- **Göreli bütçe (tehdit modeli v1.2):** Sadece artırılabilir temel büyüklükler orijinalin en fazla β katına çıkabiliyor. Gerekçe: MinMax'te ε = 0,05 bile toplam kaynak bayt için yaklaşık 718 KB ek veri demek, oysa saldırı akışlarının ortancası 854 bayt.
- **Geçerli kaçış:** Saldırıdan sonra "normal" denen ve ilgili seviyenin bütün kurallarını sağlayan örneklerin, temizken yakalanan saldırı örneklerine (seed'e göre 17.333–18.008) oranı.

**Geçerli kaçış oranı (%, ortalama ± ss, 3 seed, ε = 0,15)**

| Bütçe | K1 (PGD) | K2 (PGD) |
|---|---|---|
| β = 1,1 | 15,9 ± 1,0 | 0,5 ± 0,1 |
| β = 1,5 | 18,7 ± 1,0 | 3,0 ± 0,5 |
| **β = 2 (ana sonuç)** | **21,4 ± 1,0** | **4,6 ± 0,8** |
| β = 5 | 29,6 ± 1,6 | 11,3 ± 3,7 |
| β yok (yalnız ε) | 33,5 ± 2,4 | 27,4 ± 15,0 (seed'e göre 11,3–41,1) |

Kısıtsız (K0) PGD: %96,7 ± 5,5 (β uygulanmaz). Aynı modellerde FGSM-K0: %39,5 ± 17,3.

- **Sonlu bütün β'larda ve 3 seed'in üçünde K2 < K1** (örnek düzeyinde McNemar, p < 10⁻³⁰⁰). β olmadan K2 sonucu seed'e çok bağlı ve sıralama korunmuyor; bu yüzden karşılaştırmalar sonlu bütçeyle yapılacak.
- **Değişiklik büyüklüğü (β = 2, kaçan örnekler):** ortalama L0 K1'de 7,1, K2'de 7,2. Kısıtsız PGD'de ortalama 40,6 sütun değişiyor. (L0 sütun düzeyinde sayılır: one-hot sütunlar dahil toplam 195 sütun; bu yüzden 42 özellik sayısını aşabilir.)
- **Geçerlilik (β = 2):** K1 örneklerinin %100'ü K1-geçerli, %99,9'undan fazlası K2-geçersiz. K2 örneklerinin %99,6–99,8'i K2-geçerli, %33–39'u katı K1 tanımını da sağlıyor (yan etki sütunları `dload`, `dinpkt` süreyle birlikte değiştiği için). Kısıtsız PGD örneklerinin %0,02'si K1-geçerli (seed 42).
- **Saldırı türüne göre (β = 2):** K2 kaçışlarının %57'si Fuzzers, %25'i Exploits. Keşif (Reconnaissance) saldırılarında kaçış K1'de %33,9, K2'de %2,1; tutarlılık kısa akışlarda daha bağlayıcı. Generic saldırılarda kaçış her iki seviyede de çok düşük (K1 %1,6, K2 %0,3).
- **Süre:** Bir PGD senaryosu (20.513 örnek) CPU'da 30–285 saniye sürüyor.

### 3.5b K1 kaçışları onarımdan sonra (H2 keşif ölçümü)

K1-PGD (ε = 0,15, β = 2) ile geçerli kaçan örneklere sonradan K2 onarımı uygulandı (türetilmiş özellikler yeniden hesaplanır, tamsayı ve paket boyutu kuralı, bütçe içi). Aynı model örnekleri yeniden sınıflandırdı.

| Tekrar | K1 ile kaçan | Onarımdan sonra kaçmaya devam eden (K2-geçerli) | Oran |
|---|---|---|---|
| 1 | 3.907 | 243 | %6,2 |
| 2 | 3.952 | 186 | %4,7 |
| 3 | 3.520 | 237 | %6,7 |
| **Ortalama** | | | **%5,9 ± 1,1** |

Onarılan örneklerin %99,3–99,5'i K2-geçerli. Kaçmaya devam etme oranı keşif saldırılarında %0,6–1,5, Fuzzers'ta %3,1–7,7, Exploits'te %8,4–11,6. Yani K1 kaçışlarının büyük çoğunluğu K2 kurallarını (tutarlılık, tamsayı, paket boyutu) sağlamayan özellik değerlerine dayanıyor (H2 yönünde). Bu fark tutarlılığın tek başına değil, K2'nin ek kısıtlarının birlikte etkisidir. Bu ölçüm keşif amaçlıdır; analiz planı dondurulmadan önce yapılmıştır.

### 3.6 Resmi eğitim/test bölmesiyle ek kontrol (1 seed)

Model resmi eğitim dosyasında eğitildi, eğitimde görülen kayıtlar çıkarılmış resmi test dosyasında değerlendirildi (kopyalar silindikten sonra resmi test kayıtlarının %2,4'ü eğitim dosyasında da bulunuyordu). Temiz başarı düştü: accuracy %81,8, yanlış alarm oranı %25,5. PGD kaçış oranları (β olmadan, ε = 0,15) K0 %99,7, K1 %11,1, K2 %6,2. Kısıtsız saldırının çok daha başarılı olduğu sıralama korunuyor. Temiz başarıdaki düşüşün iki resmi dosya arasındaki dağılım farkından kaynaklanıp kaynaklanmadığı tam deneylerde incelenecek.

## 4. Bulgular (ilk izlenimler; pilot)

1. **AS1 — kısıtsız saldırı gerçekçi tehdidi abartıyor.** ε = 0,15'te K0 kaçış oranı ortalama %39,5, K1 %4,1, K2 %0,6. Kısıtsız değerlendirme kaçış oranını K1'e göre yaklaşık 10 kat abartıyor (seed'e göre 5–18 kat). Fark ε = 0,01'den itibaren her bütçede görülüyor.
2. **Aynı ε eşit saldırı demek değil.** K0 ortalama 49,5 sütunu değiştirirken K1 7,3 sütunu değiştiriyor. K2'de ise ε sadece temel sütunları sınırlıyor. Türetilmiş özellikler tutarlılık gereği ε'un ötesinde değişiyor (L∞ = 0,39). Bu nedenle sonuçlar sadece ε ile değil, L0, L2 ve L∞ ile birlikte raporlanmalı.
3. **AS2 — geçerlilik.** Kısıtsız örneklerin %100'ü gerçek trafikte üretilemez (hepsi değiştirilemez bir özelliği değiştiriyor, %98,9'u tutarlılığı da bozuyor). **Sadece izinli özellikleri değiştirmek (K1) de yetmiyor:** K1 örneklerinin %99,99'u özellikler arası tutarlılığı bozuyor (ör. toplam bayt ≠ paket sayısı × ortalama paket boyu). Tutarlılık kontrollerinin yönteme eklenmesi gerekiyor.
4. **Fiziksel paket boyutu sınırı gerekli.** K2'de FGSM bazen bayt eklemeden paket ekliyor ya da paket eklemeden bayt ekliyor. Örneklerin %26,4'ünde ortalama paket boyu fiziksel aralığın dışına çıktı. Paket boyutu kuralı eklenince bu oran %0'a indi, kaçış oranı değişmedi.
5. **TTL (sttl) artefaktı.** Eğitim verisinde normal trafiğin %65'inde sttl = 31, saldırıların hiçbirinde 31 yok. Bu muhtemelen test ortamının topolojisinden kalan bir iz. sttl serbest bırakıldığında kaçış oranı sadece biraz arttı (%4,1 → %4,6), çünkü ε bütçesi 254'ten 31'e inmeye yetmiyor. Daha güçlü saldırılarda (PGD) yeniden incelenecek.
6. **Tek adımlı FGSM kısıtlı veride gerçekçi tehdidi olduğundan düşük gösteriyor.** Bu, literatürdeki tablo verisi bulgularıyla uyumlu (Simonetto ve ark., 2024). Onarımı her adımda uygulayan PGD, daha sıkı β = 2 bütçesinde bile K2'de FGSM'in yedi katından fazla kaçış buldu (%4,6 ve %0,6). Ana saldırı PGD olacak.
7. **Tutarlılık koşulunun kendi etkisi var (AS2).** Aynı modelde ve aynı bütçede K2'nin geçerli kaçışı K1'in yaklaşık beşte biri (β = 2'de %4,6 ve %21,4). Bu fark, yalnızca değiştirilebilirlik maskesi uygulayan değerlendirmelerin gerçekçi tehdidi hâlâ abarttığını gösteriyor.

## 5. Sınırlılıklar

- Bu bir **keşif amaçlı pilot**: 3 seed kullanıldı ve ayarlar sonuçlara bakılarak geliştirildi. Hipotezlerin asıl sınaması, doğrulama kümesi ve önceden kayda alınmış analiz planıyla tam deneylerde yapılacak. FGSM-K0 kaçış oranının seed'e göre değişkenliği yüksek (ss ≈ 17 puan).
- FGSM ve PGD **beyaz kutu** saldırılardır (saldırgan modelin içini bilir). Gerçek saldırganın başarısı için üst sınır verirler.
- Çalışma **özellik uzayında** yapıldı, gerçek paket üretilmedi. Kısıtlar gerçekçiliğe yaklaştırır ama üretilebilirliği garanti etmez.
- K2'de FGSM onarım adımını hesaba katmıyor. Bu durum K2'yi olduğundan zayıf gösteriyordu; kontrol deneyi (Bölüm 3.5) bunu doğruladı.
- β olmadan K2'nin seed'e bu kadar bağlı olmasının nedeni (aday: büyük bütçede değerlerin aralık sınırında kırpılması) henüz doğrulanmadı.
- Resmi bölme kontrolü tek seed'le yapıldı.
- ε değerleri referansla birebir eşleşmiyor (onlarda z-score, bizde MinMax ölçekleme). Referansın FGSM sonuçları sayısal tablo yerine grafiklerle verildiği için kıyas büyüklük mertebesi düzeyinde yapılmıştır.
- "K2+boyut" (paket boyutu sınırı) tehdit modeli v1.1 ile kalıcı hâle getirildi. Bundan sonra K2 bu kuralla birlikte kullanılacak.

## 6. Sonraki adımlar

Doğrulama kümesinin ayrılması ve analiz planının kayda alınması; 10 seed ile PGD deneyleri (5 ε, 3 β); dört ana karşılaştırmanın (H1, H2, H3a, H3b) tekrar düzeyinde eşleştirilmiş testler ve Holm düzeltmesiyle sınanması; K0 ve K2 örnekleriyle adversarial training (AS3); TTL ve bağlantı sayaçları için duyarlılık analizi; zaman kalırsa Random Forest'a aktarılabilirlik (ek deney).

