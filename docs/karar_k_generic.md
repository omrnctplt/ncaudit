# Karar kaydı: K_generic seviyesinin içeriği ve `window_timestamp` (2026-11-28)

> Karar kaydı. Kaynak: alan incelemesi (2026-11-28) → **Ömer onayladı (2026-11-28): "1-4 onaylı".**
> Kod satırı alıntıları TabularBench `main` @ `bfb75415a6a31a41ddfeef34478eea1da227d19c` (yerel: `.venv-tabularbench/src/tabularbench`).
> arXiv alıntıları özetleyici üzerinden alındı → **DOĞRULANACAK (birebir)**; yerel `docs/source/datasets.md:63-64` dosyadan birebir okundu.

## Karar 1 — CTU-13: K_generic TabularBench'in belgesine göre
- Ana K_generic = metadata'daki `type`, `mutable`, `min`/`max` + 360 ilişki kısıtı + 432 sütunda `dyn_min` (yalnızca artırılabilir).
- Dayanak: `datasets.md:63-64` "The first type pertains to the number of connections and ensures that an attacker cannot reduce it."
  Aynı ifade TabularBench makalesi Ek A.1 ve CAA Ek A.3'te; asıl kaynak FENCE §4.1 ("the attacker can only add traffic") — DOĞRULANACAK (Chrome).
- Kod bunu uygulamıyor: `constraints.py:97-109` yalnız `min == "dynamic"` metnini arıyor; metadata `dyn_min` sütununu kullanıyor ve hiçbir kod okumuyor
  (M2: azaltılmış örneklerin %100'ü denetimden geçti).
- **Ek satır:** "K_generic (uygulanan kod)" = `dyn_min`'siz varyant, yalnız CTU'da, tek satır referans; hipotez testlerine/Holm ailesine girmez.
- Sınırlılık: metadata `dyn_min`'i `*_min_*` sütunlarına da koymuş; FENCE Algoritma 6'ya göre minimum düşebilir. Bayrak değiştirilmez (benchmark kısıtları aynen), fark raporda yazılır.

## Karar 2 — UNSW-NB15: köken ilkesi
İlke: Kural yalnızca veri şemasından ve temiz train verisinde (istisnasız ya da ~%99,9) sağlanan değişmezlerden türüyorsa ve TabularBench'in
CTU-13 kısıtlarında aynı türden karşılığı varsa → K_generic. Saldırgan yeteneği ya da protokol bilgisi gerektiriyorsa → K2.

| K_generic (UNSW) | CTU-13'teki karşılığı |
|---|---|
| Değiştirilebilirlik maskesi = K1'in 10 sütunu | metadata `mutable` |
| A sütunları (dur, spkts, sbytes, sjit, ackdat, tcprtt) azaltılamaz | `dyn_min` |
| Sınırlar: train min/max (orijinal birim; train'e fit edilen MinMax'ta [0,1]) | metadata `min`/`max`; LCLD: "extreme values observed in the training set" (`datasets.md:38-39`) |
| Tamsayı tipi (train'de tüm değerleri tamsayı olan sütun) | metadata `type` + `_check_type_constraints` |
| tcprtt = synack + ackdat; smean = ⌊sbytes/spkts + 0,5⌋; rate = (spkts+dpkts−1)/dur; (dbytes ≈ dpkts×dmean, etkisiz) | g1/g2 toplam eşitlikleri |
| sbytes/spkts ≤ 1504 (veri maksimumu; DOĞRULANACAK: M3.4'te yeniden ölçülecek) | `SafeDivision(bytes, pkts, 0) <= 1500` |

K2'ye kalanlar: göreli bütçe β, sıfır kuralı, TCP dışı ackdat/tcprtt sabit, alt paket boyu 24, yaklaşık ilişkiler (sinpkt, sload) ve yan etki
sütunları (dload, dinpkt) oranla onarım, türetilmiş sütunların doğrudan pertürbe edilmemesi.
Yaklaşık ilişkiler K_generic'e girmez: TabularBench "In the provided datasets, all constraints are satisfied" varsayıyor (`constraints.md:74`).

## Karar 3 — Sıralama
**K0 ≥ K1 ≥ K_generic ≥ K2** (K2, Y sütunları nedeniyle K_generic'in tam alt kümesi değil). K1→K_generic = genel kısıtların katkısı;
K_generic→K2 = NIDS'e özgü kısıtların birlikte katkısı. Önceki "K0 > K_generic ≥ K1 > K2" ifadesi geçersiz.
Risk (tahmin, ölçülmedi): K_generic, K2'nin β=∞ değerine yakın çıkabilir; farkın çoğunu β açıklayabilir — dürüst bulgu olarak raporlanır.

## Karar 4 — `window_timestamp`
- Bizim üç modelimizin girdisinden çıkarılır (757 → 756); veride kalır, TabularBench denetleyicisiyle çapraz doğrulamada değiştirilemez sütun olarak taşınır.
- Gerekçe (alan incelemesinin ölçümü): train 10.08 ve 17.08.2011, test 11.08.2011 (iki train gününün arasında); yalnız bu sütunla AUC train 0,80 / test 0,57;
  K0'da kısayolu sömürüp kaçışı şişirme riski; belge 756 özellik diyor.
- "Zamana göre bölme" → "yakalama gününe göre bölme" diye düzeltildi.

## Yan bulgular (raporda bir cümle)
- TabularBench akışında ölçekleyici train+test birlikte fit ediliyor (`tasks/train_model.py:115-118`, `benchmark/benchmark.py:50-51`); test `model.fit`'e
  doğrulama verisi olarak veriliyor (`train_model.py:163-169`; erken durdurmada kullanımı DOĞRULANACAK). Metadata üst sınırları tüm verinin uç değerlerine
  eşit/büyük. Bizim hattımızda her şey yalnız train'e fit edilir.

## DOĞRULANACAK
- ~~arXiv alıntıları~~ → DOĞRULANDI (aşağıdaki tablo); yalnız ek bölüm numaraları (A.1, A.3) doğrulanmadı.
- HF'deki TabularBench ağırlıklarının 757 girdiyle eğitildiği; `x_test`'in erken durdurmada kullanımı.
- Üç yakalama gününün CTU-13 Neris sahneleriyle eşleşmesi (tahmin: 1, 2, 9).
- UNSW'de sbytes/spkts maksimumunun 1504 olduğu (yeniden ölçülecek, M3.4).

## Savunmak için bilinmesi gerekenler
- UNSW'de K_generic'i uydurmadınız mı? → Kural türleri ve seçim ölçütü TabularBench'ten; her kuralın CTU karşılığı tabloda.
- K_generic neden K1'den sıkı? → TabularBench tehdit modeli "azaltılamaz"ı zaten içeriyor; üstüne tip ve ilişki kısıtları.
- Neden iki K_generic? → Biri tanımlanan tehdit modeli (ana), diğeri yayımlanan kodun uyguladığı (referans).
- window_timestamp neden çıkarıldı? → Trafiğin değil kaydın zamanının özelliği; train/test farklı günler; tek başına AUC 0,80.

## Kaynak doğrulaması (Chrome, 2026-11-28 gecesi) — birebir alıntılar

| Kaynak (arXiv HTML) | Birebir metin (sayfadan) | Durum |
|---|---|---|
| TabularBench, 2408.07579 | "The first type pertains to the number of connections and ensures that an attacker cannot reduce it." | ✅ Metinde var. Bölüm numarası (Ek A.1) sayfa yapısından güvenilir okunamadı. |
| TabularBench, 2408.07579 | "In the provided datasets, all constraints are satisfied." | ✅ |
| TabularBench, 2408.07579 (LCLD) | "we define boundary constraints based on the extreme values observed in the training set" | ✅ |
| CAA, 2406.00775 | "The first type concerns the number of connections and requires that an attacker cannot decrease it." | ✅ Bölüm numarası (Ek A.3) doğrulanmadı. |
| FENCE, 1909.10480v4 | "We assume that the attacker can only add traffic to network connections, by increasing the number of bytes, packets, and connection duration, to preserve the malicious functionality." | ✅ Sayfa sırasına göre §4.1 (Malicious Network Traffic Classification). |
| FENCE, 1909.10480v4 | "the attacker has the ability to insert network connections during the targeted time window" | ✅ **Bağlam notu:** FENCE'in amacı tahmini Benign'den Malicious'a çevirmek olan AYRI bir senaryosuna ait; tehdit modelimiz için dayanak yukarıdaki cümle. |
| FENCE, 1909.10480v4, Algoritma 6 (Update_Stat) | 3. satır: x′_min ← Min(x_min, v); 4. satır: x′_max ← Max(x_max, v) | ✅ Eklenen değer minimumu düşürebilir → metadata'daki dyn_min `*_min_*` sütunlarında asıl modelden sıkı (sınırlılık notu doğru). |
