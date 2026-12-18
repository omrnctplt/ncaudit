# M3 raporu: YAML kısıt motoru prototipi (2026-11-28 gecesi, dal `gece/m3-motor`)

## 1. Ne var?

| Modül | Görev |
|---|---|
| `src/ncaudit/constraints/expr.py` | Güvenli ifade dili (AST beyaz listesi; eval yok). NumPy ve PyTorch arka uçları; `sagla` (bool), `ihlal` (ceza miktarı), `deger` (atama). Fonksiyonlar: floor, ceil, abs, log, round_half_up, min, max, safe_div, where, sum('desen*'), orig(sütun); kategorik `ad == 'metin'`. Torch'ta düz geçiş (yuvarlama gradyanı kesmez). |
| `src/ncaudit/constraints/schema.py` | YAML şeması: `dataset`, `params`, `fit`, `features` (defaults, özellik tablosu CSV, glob kuralları), `levels` (mutable, perturb, increase_only, bounds data/table/none, enforce_types, relations, derived; `extends` + `add_*`; `foreach` şablonu). Hatalar dosyadaki yeriyle. |
| `src/ncaudit/constraints/engine.py` | Seviyeyi gerçek sütunlara bağlar (tip çözümü, maskeler, sınırlar, `fit` sabitleri yalnız train'den) ve denetler (izinsiz değişim, azalma, sınır, tip, her ilişki ayrı). |
| `src/ncaudit/constraints/repair.py` | Sabit sıralı izdüşüm + YAML `derived` adımları + son kırpma; NumPy/torch aynı kod. |
| `src/ncaudit/data.py` | Veri yükleme, kopya silme, tabakalı ya da indekse göre bölme; model girdisi olmayan sütunlar (`exclude`). |
| `configs/datasets/unsw_nb15.yaml` | K0, K1, K1_butce, K_generic, K2 (17 ilişki, 18 onarım adımı, 4 fit sabiti). |
| `configs/datasets/ctu13_neris.yaml` | K0, K1, K_generic (360 ilişki, 5 `foreach` şablonundan), K_generic_kod. |

Testler: 112 (ifade dili, şema, motor, onarım, "yalnızca YAML" güvencesi, bağımsızlık, ortam).

## 2. Doğrulamalar

| Doğrulama | Sonuç | Dosya |
|---|---|---|
| UNSW veri hazırlığı ↔ [pilot çalışma](pilot_sonuclari.md) | 6/6 sayı birebir (257.673 / 103.575 / 154.098 / 107.868 / 46.230 / %44,37) | `results/m3/m3_unsw_dogrulama.json` |
| UNSW paket boyu sınırları | train min/max 24 / 1504 (tehdit modeli v1.1 doğrulandı) | aynı |
| UNSW temiz veri | K0/K1 %0 ihlal; K_generic/K2 %0,072 (yalnız `rate`; pilot çalışmadaki %99,93 ile tutarlı) | aynı |
| CTU ↔ TabularBench ConstraintChecker (denetim sonrası genişletilmiş küme) | 12 bozulma türü × 200 + temizken ihlalli 5 satır = 2.405 örnek; **bileşen bazında** ilişki, sınır, tip, değiştirilemezlik ve toplam geçerlilikte 2.405/2.405 aynı. TabularBench tarafında dağılım (True/False): ilişki 592/1.813, sınır 1.400/1.005, tip 2.005/400, değiştirilemezlik 2.205/200, toplam 287/2.118. 360 ilişkinin 355'i en az bir kez ihlal edildi. | `results/m3/m3_ctu_capraz.json` |
| — kapsam notu | Toplam geçerlilik birçok türde tasarım gereği 0 olduğundan asıl kanıt bileşen bazındaki uyumdur. TabularBench ilişkileri tek bir toplu sonuç verdiği için paket boyu sınırı (1500/1501) ilişki bazında yalnız ncaudit'te sınandı: 1500 → 0/200 ihlal, 1501 → 200/200 ihlal; pkts=0 & bayt>0 → ihlal yok (SafeDivision varsayılanı 0, TabularBench ile aynı tanım). | (betik çıktısı) |
| CTU K_generic (belge) ↔ kod biçimi | fark yalnız azaltma türündeki satırlarda (beklenen) | aynı |
| fit ölçekleri ↔ eski çalışma | 4/4 birebir | `results/m3/m3_onarim_dogrulama.json` |
| K2 onarımı sonrası geçerlilik (β=2, rastgele bozulma) | %99,16; 172 geçersiz satırın 169'u son kırpmada `rate`'in train maksimumuna inmesinden, 3'ü temiz hâlde zaten sınır dışı. Eski çalışmanın %99,3–99,5'i gerçek PGD kaçışlarında ölçüldü — doğrudan kıyaslanamaz. Eski deney kodu kırpılan satırları K2-geçersiz sayıyordu (`k2_bad |= k2_clipped`); yeni saldırı modülü de aynısını yapar (geçerli = denetleyici ∧ kırpılmadı). | aynı |
| NumPy ↔ torch onarım | fark 0; gradyan akıyor (düz geçiş) | aynı |

## 3. "Yalnızca YAML" iddiası — dürüst durum

**Bugünkü durum:** Motor dondurulduğu commit'te (`14872f7`) iki veri seti de **yalnız YAML ile** çalışıyor; motor kodunda veri setine
özgü hiçbir ad yok (`tests/test_yalniz_yaml.py` bunu her test koşusunda denetliyor).

**Ama** motor, iki veri seti birlikte düşünülerek geliştirildi; şu genel özellikler geliştirme sırasında, belirli bir veri setinin
ihtiyacı görülünce eklendi. Bu, proje planındaki M3'ün "kod değişikliği gerekirse açıkça raporlanır" kuralı gereği burada yazılıdır:

| Özellik (genel) | Hangi ihtiyaçtan doğdu | Ne zaman |
|---|---|---|
| `sum('desen*')`, `foreach` (çok değişkenli), `safe_div` | CTU-13'ün 360 ilişkisi (port × yön aileleri) | M3.1–M3.2 (alan incelemesi raporuna göre önceden tasarlandı) |
| `features.table` + `@table` belirteci | CTU-13'ün yayımlanmış özellik tablosu (tip/maske/sınır/dyn_min) | M3.2–M3.3 |
| `split: by_index` | TabularBench'in CTU bölmesi | M3.4 |
| `orig()`, `round_half_up`, `params` | UNSW K2: göreli bütçe, sıfır kuralı, smean tanımı | M3.1–M3.2 (pilot çalışmadan önceden biliniyordu) |
| Kategorik eşitlik (`proto == 'tcp'`) | UNSW K2 TCP kuralı | M3.3 |
| `perturb` / `mutable` ayrımı | UNSW K2 (türetilmişler yalnız onarımla değişir) | M3.3 |
| `type: auto` | UNSW K_generic (onaylı karar: tamsayı tipi veriden) | M3.3 |
| `fit` bölümü | UNSW zayıf kuralların ölçekleri (yalnız train) | M3.5 |

**Sonuç (iç denetimle daraltıldı):** İddia "**bu iki veri seti için, M3'teki DSL genişletmelerinden sonra**, motor yalnız YAML ile çalışıyor" biçiminde doğru. `tests/test_yalniz_yaml.py` bir yasak ad/sayı listesiyle çalışır (sınırlı güvence); "üçüncü bir veri seti hiç kod yazmadan
eklenebilir" iddiası ise **henüz sınanmadı**. Güçlü sınama için önerim: motoru dondurup B planı veri seti (NF-UNSW-NB15-v2) ya da
küçük bir üçüncü set için yalnız YAML yazmak; kod değişikliği gerekirse kaydetmek (yaklaşık yarım gün; kapsam kararı Ömer'in).

## 4. Açık kalanlar

- **CTU-13 K2 tanımlanmadı** (alan kararı: alt paket boyu tabanı, sıfır bağlaşımı, β, tamsayı onarımı; alan incelemesi adayları listeledi).
- **CTU K1 sınırları** (geçici karar G1).
- **K_generic saldırısı** ihlal cezası (TabularBench CAPGD gibi) gerektiriyor; onarım yalnız eşitlikleri düzeltiyor. Ceza terimsiz rastgele
  bozulmada geçerlilik %36: bu, β'sız ε·aralık büyüklüğündeki bozulmanın (ortalama +715 KB; saldırı akışı medyanı ~850 bayt) paket boyu
  sınırlarını aşmasından ve son kırpmanın smean eşitliğini bozmasından kaynaklanır (en büyük kalem smean_tanimi 12.749, paket_ust 8.519);
  ε'a çok duyarlı (ε=0,01'de %48, ε=0,001'de %88). **Saldırının kendi geçerlilik oranı değildir**; ceza terimli saldırıda yeniden ölçülecek.
- **Çerçeve notu (iç denetim):** smean'in train sınırları [24, 1504] ile `smean_tanimi` eşitliği birlikte K_generic'e paket boyu
  ALT sınırını (≈24) örtük olarak sokuyor. K2'ye özgü sayılan `paket_alt` kuralının etkisi bu yüzden K_generic'te büyük ölçüde zaten var;
  K_generic→K2 farkı yorumlanırken yazılmalı.
- Son kırpma, onarımdan sonra `rate`'i train maksimumuna indirip `rate` eşitliğini bozabiliyor (K2 β=2'de %0,84; eski kodda da aynı ve
  "kırpıldı" olarak işaretli). Kabul testinde eski kodla aynı davranış gerektiği için değiştirilmedi.

- **Denetim sonrası düzeltmeler:** K1_butce bütçe ilişkisi artık eski `budget_ok` gibi orig = 0 muafiyeti içermiyor (sıfır kuralı denetimde
  de); K1_butce'ye TCP kuralı eklendi (eski PGD K1'de de uyguluyordu). β = ∞ sayı olarak verilemez (açık hata); bütçesiz seviye gerekir.
  Pratikte: onarım/denetim float64 ve orijinal ham değerler üzerinden (float32'de kırıntılar geçerliliği %37'ye düşürüyor — denetçi ölçümü).

## 5. 4. gün kontrol noktası (M2–M3)

| Soru | Yanıt |
|---|---|
| TabularBench kuruldu mu? | Evet, ayrı ortamda (Python 3.8.20); CTU-13 yükleniyor, denetleyici çalışıyor (M2). |
| YAML prototipi iki veri setinde çalışıyor mu? | Evet: UNSW (5 seviye, onarım dahil) ve CTU (4 seviye, TabularBench ile birebir). CTU K2 alan kararı bekliyor. |
| Kod değişikliği gerekti mi? | Geliştirme sırasında genel özellikler eklendi (tablo yukarıda); dondurulmuş motorda iki set yalnız YAML. |

## 6. Öneri metnine girecek cümleler (taslak)
- "Kısıtlar, güvenli bir ifade dili kullanan YAML dosyalarıyla tanımlanmaktadır. Aynı tanım hem geçerlilik denetiminde hem de saldırının her adımındaki türevlenebilir onarımda kullanılmaktadır."
- "Araç, UNSW-NB15 ve CTU-13 veri setlerinde, motor kodunda veri setine özgü hiçbir tanım bulunmadan, yalnızca veri setine ait yapılandırma dosyalarıyla çalıştırılmıştır. CTU-13'te genel kısıt seviyesinin çevirisi, benchmark'ın kendi denetleyicisiyle, sınır durumlarını da içeren 2.405 bilinçli bozulmuş örnek üzerinde ilişki, sınır, tip ve değiştirilemezlik bileşenleri ayrı ayrı karşılaştırılmış ve tüm örneklerde aynı sonuç elde edilmiştir."

## 7. Taşınabilirlik sınaması: NF-UNSW-NB15-v2 (2026-11-29; karar)

- **Yöntem:** Motor M3 kapanışında (`94844b6`) donduruldu. NF-UNSW-NB15-v2 (nProbe NetFlow v2 şeması, 43 özellik; motorla birlikte
  geliştirilmemiş) için yalnız `configs/datasets/nf_unsw_nb15_v2.yaml` yazıldı: dataset bölümü, K0, K1 (IN_BYTES, IN_PKTS, süre;
  yalnızca artırılabilir; train sınırları), K1_iliskili (tip + temiz train'de %100 sağlanan 7 ilişki + 1 onarım adımı).
  Betik: `scripts/tasinabilirlik_nf.py`; sonuç: `results/tasinabilirlik/nf_unsw_nb15_v2.json`.
- **Gereken kod değişikliği: YOK.** `git diff 94844b6 -- src/ncaudit/constraints/` yalnız 5 satır gösteriyor: "sayısal tipte tanımlı
  ama metin değerli sütun" için açık hata mesajı. Bu değişiklik NF'den ÖNCE, 1D-CNN testinde, kullanıcı hatasını daha anlaşılır
  raporlamak için eklendi; NF'nin çalışması için gerekmedi (NF YAML'ı `type: auto` kullanıyor).
- **Sonuçlar:** 2.390.275 akış (train 1.673.192 / test 717.083; saldırı %3,98), 39 girdi özelliği; temiz geçerlilik tüm seviyelerde
  train %100, test %99,998. MLP (tek tohum, pilot ayarları; 27 dk) test F1 0,955, FPR %0,32. PGD (ε=0,15; 5.000 saldırı örneği,
  4.927 yakalanan): K0 kaçış %76,2; K1 %5,30 (geçerli %5,30); K1_iliskili kaçış %5,28, geçerli kaçış %5,05.
- **Not:** K1_iliskili'de saldırı sonrası örneklerin %22'si `paket_boyu_ust` (IN_BYTES ≤ 1508·IN_PKTS) kuralını ihlal ediyor: saldırı
  baytı artırıp paket sayısını artırmıyor ve bu eşitsizlik için onarım adımı yazılmadı (K_generic tasarımıyla aynı: eşitsizlik ceza
  terimine bırakılır). Geçerli kaçış oranı bu ihlali zaten dışarıda bırakır. Hata değil, tasarımın beklenen sonucu.
- **Sonuç:** "Yeni veri seti = yalnızca yeni YAML" iddiası, motorla birlikte geliştirilmemiş üçüncü bir şemada (bu kapsamda: veri
  hazırlığı, maske/yön/sınır, tip, ilişki denetimi, onarım, PGD) **kod değişikliği olmadan** sağlandı. Kapsam sınırlıdır (K2 yazılmadı).
