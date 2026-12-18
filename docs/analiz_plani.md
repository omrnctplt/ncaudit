# Analiz planı (İP5) — deneylerden ÖNCE donduruldu

> Karar (2026-11-29). Bu dosya, tam deneylerin sonuçları görülmeden projenin özel geliştirme deposuna commit edilmiştir (açık deponun tek commit'lik geçmişi bu kaydı içermez); sonradan
> değiştirilirse değişiklik ve gerekçesi ayrıca yazılır. Uygulama: `src/ncaudit/stats/`, deney YAML'ları `configs/experiments/ip5_*.yaml`.

## Birincil ölçü
Geçerli kaçış oranı (%): payda, modelin temizken yakaladığı test saldırı örnekleri; pay, en az bir saldırı yapılandırmasının
çıktısının hem modelce "normal" sınıflandırıldığı hem de seviyenin geçerlilik denetiminden (kırpılmadan) geçtiği örnekler
("birleşik" skor). Seviye skoru = aynı modele karşı üretilmiş tüm saldırı çıktılarının o seviyenin denetimine göre örnek bazında
birleşimi. Tek saldırı satırları ikincil (betimsel) olarak raporlanır. ε yalnız doğrudan pertürbe edilen sütunları sınırlar;
onarımla hesaplanan sütunlar formülü izler (tüm seviyelerde aynı kural).

## Hipotezler (tek yönlü), Holm ailesi (8 test, aile düzeyi α = 0,05)
Her veri seti d ∈ {UNSW-NB15, CTU-13} ve beyaz kutu model m ∈ {MLP, 1D-CNN} için:
- **T1(d,m):** geçerli kaçış(K_generic) < geçerli kaçış(K1) — genel kısıtların katkısı
- **T2(d,m):** geçerli kaçış(K2) < geçerli kaçış(K_generic) — NIDS'e özgü kısıtların (birlikte) katkısı

Test: eşleştirilmiş (aynı tohum) tek yönlü Wilcoxon işaretli sıra testi, n = 10; `scipy.stats.wilcoxon(alternative="greater",
zero_method="wilcox", method="auto")`. Holm düzeltmesi 8 p değerine birlikte uygulanır.
CTU-13'te K2 ⊆ K_generic olduğundan fark tanım gereği ≥ 0'dır; T2 farkın kesin pozitif olup olmadığını sınar.

## Modeller arası tutarlılık (hocanın 3. maddesi)
Önceden tanımlı ölçüt: bir veri setinde "sıralama K1 > K_generic > K2 modeller arasında tutarlıdır" ⇔ o veri setindeki dört testin
(T1, T2 × MLP, CNN) dördü de Holm sonrası anlamlı. Aktarım hedefleri (MLP→XGBoost, MLP→CNN) teste girmez: sıralamanın sağlandığı
tohum sayısı (10 üzerinden) ve medyan farklar betimsel olarak verilir; aktarım oranları alt sınırdır.

## Etki büyüklüğü ve güven aralıkları
- Fark: Hodges–Lehmann kestirimi (Walsh ortalamalarının medyanı, yüzde puan) ve Wilcoxon'a dayalı kesin %95 güven aralığı.
- Eşleştirilmiş rank-biserial korelasyon r = (T⁺ − T⁻) / (n(n+1)/2).
- Her hücre için ortalama ± standart sapma (10 tohum).

## Betimsel (teste girmez)
K0; CTU'da K_generic_kod (TabularBench kodunun uyguladığı biçim); tek saldırı satırları; kaçış (ham), geçerlilik, kırpma oranı;
L0/L2/L∞ (ölçekli uzay, kaçanlarda); orijinal birimde medyan değişim oranı; temiz metrikler (P, R, F1, FPR, karışıklık matrisi);
β duyarlılığı (K2, MLP, β ∈ {1,5; 2; 5; 10⁶}).

## Doyum kontrolü
Tohum 1, MLP: 200 adım × 10 başlangıç ile 50 × 5 aynı örneklerde karşılaştırılır. Her seviyede artış < 1 puan ise ana ayar doymuş
sayılır; değilse ilgili seviyenin sonuçları "alt sınır" olarak işaretlenir ve sınırlılıkta yazılır.

## Sınırlılıklar (önceden yazılı)
- Farklı bölme tohumları bağımsızlık garantisi vermez.
- CTU-13'te test kümesi sabittir: tekrarlar eğitim verisi (train/val ayrımı) ve saldırı rastlantısallığı kaynaklı değişkenliği ölçer,
  test örnekleme belirsizliğini ölçmez (407 botnet).
- Model başlatma tohumu sabittir (42); XGBoost'ta model tohumu zaten etkisizdir.
- UNSW-NB15'te tohum başına 5.000 test saldırı örneği (sabit tohumla örneklem) kullanılır.
- Kaçış oranları beyaz kutu saldırı altında üst, aktarımda alt sınırdır.
- Mod ve λ seçimi yalnız train saldırı örnekleriyle yapılmıştır.
- CTU-13'te K_generic→K2 farkının büyük kısmı göreli bütçeden (β) gelebilir (ön ölçüm: β = 10⁶'da K2 ≈ K_generic onarımlı);
  bu durumda fark "β'nın etkisi" olarak çerçevelenir.

## Değişiklik kaydı
- **2026-11-29 (deneyler başlamadan önce; iç denetim bulgusu):** UNSW-NB15'te mod/λ seçimi tohum 42'nin train kümesinden
  yapılmıştı; bu örneklerin %29'u deneyin 1. tohumunun TEST kümesine düşüyordu ("yalnız train" ifadesi UNSW için doğru değildi).
  Seçim, deneyin 10 bölme tohumunun hepsinde ve modelin kendi eğitim kümesinde train'de kalan 308 saldırı örneğiyle yinelendi
  (`results/ip3/guvenli_*`). Mod değişmedi (düz); K_generic λ'sı 1 → 0 (λ ∈ {0; 0,1; 1} geçerli kaçışta eşit, eşitlikte en küçük λ),
  K_generic_onarimli λ = 0,1 değişmedi. CTU-13'te test sabit olduğundan sorun yoktu. Analiz (testler, aile, ölçüler) değişmedi.
- **2026-11-29 (iç denetim):** Birleşik skorda bir çıktı, seviye L'de ancak L'nin değiştirilebilir saymadığı MODEL GİRDİLERİ
  değişmemişse geçerli sayılır (K0 çıktısının one-hot değişikliklerinin ham-değer denetiminde görünmemesi açığı kapatıldı).
- **2026-11-28 (tam deneyler bittikten sonra; ön kayıtlı birincil analiz DEĞİŞMEDİ, yalnız ek analizler):**
  (i) CTU-13'te 1D-CNN'in iki bölme tohumunda (3 ve 10) test F1'i diğer tohumların çok altında kaldı (0,68 ve 0,11). Ön kayıtlı
  birincil analiz (n = 10, 8 test, Holm) değiştirilmeden raporlanır. Ek olarak, VAL METRİKLERİ HESAPLANMADAN ÖNCE şu kural
  tanımlanmıştır: bir (veri seti, model, tohum) eğitimi, val F1'i aynı veri seti ve modelin 10 tohumluk val F1 medyanından 0,10'dan
  fazla düşükse ya da val FPR > 0,01 ise "eğitim başarısız" sayılır. Kural altı hücrenin tümüne (UNSW, CTU × MLP, CNN, XGBoost)
  uygulanır; işaretli tohumlar çıkarılarak 8 test duyarlılık analizi olarak yinelenir. Test metriğine dayalı dışlama (tohum 3 ve 10)
  ayrıca, yalnız KEŞİFSEL olarak verilir. Yeniden eğitim yapılmaz.
  (ii) İki modlu dağılım gösteren hücrelerde ortalama ± ss ve HL'ye ek olarak tohum başına değerler, medyan, en küçük–en büyük ve
  işaret sayıları (ör. "10/10 tohumda K2 < K_generic", "kaç tohumda kaçış > %50") raporlanır.
  (iii) Planın CTU-13 için öngördüğü "K_generic → K2 farkı β'nın etkisi" çerçevesi, β taraması aynı örüntüyü gösterdiği için
  UNSW-NB15'e de uygulanır: K_generic → K2(β = 10⁶) ("kural kısmı") ve K2(β = 10⁶) → K2(β = 2) ("bütçe kısmı") farkları betimsel
  verilir, teste girmez. β taraması yalnız MLP'de yapıldı (sınırlılık).
- **2026-11-29 (saldırı uygulama hatası düzeltmesi; YENİDEN KOŞUDAN ÖNCE yazıldı ve commit edildi):**
  (i) Hata: PGD her örnekte İLK HAM KAÇIŞTA (model "normal" dediği an) aramayı bitiriyordu; o noktanın saldırılan seviyenin
  denetiminden geçip geçmediğine bakmıyordu. Birincil ölçü (geçerli kaçış) ile uyumsuzdu: geçersiz bir kaçış, geçerli kaçış
  aramasını sonlandırıyordu. Etkisi esas olarak geçerliliği onarımla garanti edilmeyen seviyelerde (K_generic ailesi; UNSW'de
  çıktıların %23–57'si, kaçışların ortalama %37 (MLP) ve %53'ü (CNN) geçersizdi); K0/K1/K2'de çıktıların ≥ %97'si zaten geçerliydi,
  ancak K2'de kaçışların ortalama %3–6'sı geçersizdi (K2 de bir miktar güçlenebilir).
  (ii) Nasıl bulundu: doyum kontrolünde CTU-13 K_generic'in daha güçlü ayarda düşmesi (99,2 → 96,4; monoton olmayan sonuç) ve
  UNSW K_generic'in +5,5 puan artması üzerine kod incelemesi.
  (iii) Düzeltme: arama yalnız "kaçtı ∧ saldırılan seviyede geçerli (denetleyici ∧ kırpılmadı)" olduğunda durur; hiç geçerli kaçış
  bulunamazsa ilk (rastgelesiz) başlangıcın son noktası döner. Tüm seviyelere aynı kural. Simonetto vd. (2024, CAA) geçersiz
  örneği başarısız sayar ve bir örneği ancak kısıtlara uyup yanlış sınıflandığında başarılı kabul eder; düzeltme bu tanımın PGD
  içindeki karşılığıdır. Ölçülen şey (estimand) değişmez; yalnız onu arayan kod düzeltilir. Birim testi:
  tests/test_pgd.py::test_durdurma_olcutu_gecerli_kacis_ve_monotonluk.
  (iv) Beklenen yön iki taraflıdır: K_generic güçlenirse T1 (K1 > K_generic) küçülür; T2'nin (K_generic > K2) yönü K_generic ve
  K2'deki artışların farkına bağlıdır.
  Karşılaştırılabilirlik notu: hiç geçerli kaçış bulunamayan örnekte dönen nokta artık ilk başlangıcın son noktasıdır (eskiden ilk ham
  kaçış noktası); bu nedenle ham kaçış %, geçerli % ve L0/L2/L∞ eski sürümle karşılaştırılamaz. Birincil ölçü (geçerli kaçış)
  bundan etkilenmez. Aktarım notu (önceden de geçerliydi): kaynak modelin baştan kaçırdığı örnekler değişmeden hedefe gider ve
  hedefin paydasında kalır; aktarım oranları bu yüzden de alt sınırdır.
  Uygulama notu: adım içi geçerlilik denetimi yalnız modelin kaçtığı satırlarda yapılır (davranışı değiştirmeyen hızlandırma).
  (v) Önceden taahhüt: TÜM deneyler (doyum, ana, β; iki veri seti) yeni kodla yeniden koşulur ve sonuç ne çıkarsa çıksın YENİ
  sonuçlar birincildir. İlk sürüm sonuçları `results/ip5_eski_durdurma/` altında saklanır ve raporda Ek "Durdurma ölçütünün etkisi"
  başlığıyla, 8 testin tamamı ve hücre ortalamaları yan yana verilir; seçici raporlama yapılmaz. K0/K1 satırlarının eski ve yeni
  sürümde ≈ aynı çıkması regresyon denetimi olarak kontrol edilir.
  (vi) λ/mod seçimi aynı önceden tanımlı prosedürle (yalnız train; UNSW'de tohum-güvenli havuz; λ ∈ {0; 0,1; 1}, mod ∈ {düz,
  türevli}; geçerli kaçışı en büyük, eşitlikte en küçük λ) yeni kodla yinelenir: `results/ip3/v2_*`.
  (vii) Ana ayar (50 adım × 5 başlangıç) değişmez. Yeni doyum kontrolünde artışı ≥ 1 puan olan seviye "alt sınır" olarak
  işaretlenir, yönü (T1/T2'ye etkisi) yazılır. Bu koşudan sonra saldırı kodunda yalnız belgelenmiş hata düzeltmesi yapılır ve
  her biri bu kayda girer.
- **2026-11-29 (val metrikleri hesaplandıktan sonra; 2026-11-28 (i) kuralı DEĞİŞTİRİLMEDİ, yalnız uygulama sonucu ve sapma
  bildirimi):** Kural yazıldığı gibi uygulandı (60 eğitim; yeniden üretilen test karışıklık matrisleri
  deneyle birebir aynı). CTU-13'te yalnız 1D-CNN tohum 10 işaretlendi (val F1 0,260; val FPR 0,135); 8 test bu tohum çıkarılarak
  yinelenir. Tohum 3 işaretlenmedi (val F1 farkı 0,066 < 0,10). UNSW-NB15'te kuralın FPR bileşeni üç modelde 30/30 tohumu
  işaretledi (val FPR 0,057–0,161); bu nedenle ön kayıtlı duyarlılık analizi UNSW-NB15 için yapılamaz. Bu bir belirleme
  hatasıdır: mutlak eşik (0,01) CTU-13'e göre seçilmiş, UNSW-NB15'in kural yazılırken bilinen temel FPR düzeyi (~%6–8)
  gözetilmemiştir. Yeni bir eşik tanımlanmaz. Bilgi olarak (kayıt dışı): ön kayıtlı F1 bileşeni tek başına UNSW-NB15'te hiçbir
  tohumu dışlamaz (0/30), dolayısıyla F1'e dayalı bir duyarlılık analizi birincil analizle özdeştir.
- **2026-11-30 (birincil analiz sonuçları bilindikten SONRA; keşifsel ek koşu, ön kayıtlı test DEĞİL):**
  Birincil analizdeki β ayrıştırması (değişiklik kaydı 2026-11-28) iki nedenle güvenilir değildir: (i) K_generic ve K2(β = 2)
  ana deneyin birleşik skorundan, K2(β = 10⁶) ise yalnız K2 saldırısından gelir; (ii) kurallar ile bütçe etkileşimli
  olabildiğinden (pilot: bütçesiz K1→K2 farkı ~6, β = 2'de ~17 puan) tek sıralı ayrıştırma sıraya bağlıdır. Bu nedenle 2×2
  keşifsel tasarım koşulur: kural seti {K_generic, K2} × bütçe {yok (β = 10⁶), β = 2}. Yeni seviyeler veri YAML'larına eklenir
  (kod değişikliği yok): `K_generic_butce` (K_generic + K2'nin bütçe ilişkileri; onarım: bütçe tavanı, sonra K_generic'in
  onarımı) ve `K2_butcesiz` (K2'nin aynen kopyası, bütçe `beta_sinirsiz` = 10⁶). Deneyler `ip7_2x2_unsw`, `ip7_2x2_ctu`: yalnız
  MLP, 10 bölme tohumu, ana deneyle aynı saldırı ayarı; dört hücre TEK koşuda, aynı saldırı çıktı kümesiyle (K1, K_generic
  ailesi, K_generic_butce, K2, K2_butcesiz saldırıları; K0 çıkarıldı, çünkü çıktıları başka seviyede geçerli değil) birleşik
  skorla puanlanır. Raporlanacaklar (betimsel; p değeri yok): dört hücrenin tohum başına değerleri, ortalama ve medyanı; kural
  etkisi her bütçe düzeyinde (K_generic − K2_butcesiz; K_generic_butce − K2), bütçe etkisi her kural setinde
  (K_generic − K_generic_butce; K2_butcesiz − K2) ve etkileşim (farkların farkı), her biri için HL kestirimi, %95 GA ve tohum
  işaretleri. UNSW-NB15'te K2, K_generic'in alt kümesi olmadığından "kural etkisi" iki kural setinin net farkı olarak
  yorumlanır. Ana deneydeki K_generic ve K2 hücreleri bu koşuda saldırı kümesi farklı olduğu için birebir aynı çıkmayabilir;
  fark raporlanır. Bu koşu birincil analizi ve 8 testi değiştirmez.
- **2026-11-30 (2×2 denetiminden sonra; sonuçlar bilindikten SONRA bulunan uygulama hatasının düzeltilmesi):**
  UNSW-NB15'te K2 geçerlilik denetleyicisi türetilmiş (sload, sinpkt) ve yan etki (dload, dinpkt) sütunlarını yalnız train
  sınırıyla sınıyordu; tehdit modeli (§2) bu sütunları "onarımla hesaplanır, doğrudan değiştirilmez" diye tanımlar. Düzeltme
  (yalnız YAML, K2 ve K2_butcesiz): her biri için K2 onarımının oran koruyan formülüne eşitlik ilişkisi (rtol 0,01); bağlı temel
  sütunlar değişmediyse orijinal değer de kabul edilir (temiz veride dur = 0, sinpkt > 0 olan 3 satır). Duman testi (tohum 1–2,
  tam ayar): temiz test geçerliliği değişmedi (%99,918); K2 ve K2_butcesiz saldırılarının K2 maskeleri eskisiyle birebir aynı;
  boşluktan yararlanan çıktılar artık geçersiz (ör. K_generic_butce tohum 1: 205 → 0). CTU-13 değişmez. Yeniden koşulanlar:
  ip5_unsw_ana, ip5_doyum_unsw_taban, ip5_doyum_unsw_doyum, ip7_2x2_unsw. ip5_unsw_beta yeniden koşulmaz (yalnız K2 saldırısı
  var; onun maskeleri değişmiyor). ÖNCEDEN TAAHHÜT: sonuç ne çıkarsa çıksın düzeltilmiş sürüm birincildir; düzeltme hipotezi
  kayıran yönde (K2 düşer, T2 büyür) olduğundan eski ve yeni 8 test ekte yan yana verilir ve sapma tablosunda bildirilir
  (Tür: ölçüm/uygulama; Neden: gözden kaçırma; Zamanlama: sonuçlar bilindikten sonra). Eski çıktılar
  `results/eski_k2_denetim/` altına taşınır.
