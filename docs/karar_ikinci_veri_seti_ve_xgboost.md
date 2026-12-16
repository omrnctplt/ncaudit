# Karar kaydı: ikinci veri seti ve XGBoost'a saldırı (2026-11-28)

> Karar kaydı. Kaynak: alan incelemesi (2026-11-28) → **Ömer onayladı (2026-11-28): "uzmanın önerisini dinle".**
> Aşağıdaki sayı ve alıntılar alan incelemesinin raporundandır; "DOĞRULANACAK" işaretliler henüz bizim tarafımızdan sınanmadı.

## Karar 1 — İkinci veri seti: TabularBench'in CTU-13 (Neris) sürümü

**Uygulama biçimi:** Veri ve metadata Hugging Face'teki CSV'lerden (`serval-uni-lu/tabularbench`: `ctu_13/ctu_13_neris.csv`,
`ctu_13/ctu_13_neris_metadata.csv`) alınır; ncaudit ana ortamına TabularBench kurulmaz. Kısıtlar YAML'a şablon/desenle
çevrilir; çevirinin doğruluğu ayrı ortamda (`.venv-tabularbench/`) TabularBench'in `ConstraintChecker`'ıyla örnek örnek sınanır.

**Gerekçe (alan incelemesinin bulguları):**
- TabularBench 5 veri seti içeriyor (CTU, LCLD, MALWARE, URL, WIDS); UNSW-NB15 yok. CTU-13: 198.128 satır, 756 özellik,
  432 değiştirilebilir, 360 kısıt; lisans CC BY-NC-SA 4.0 (`docs/source/datasets.md`).
- Sınırlar/değiştirilebilirlik/tip metadata CSV'de; ilişkiler Python kodunda (`tabularbench/datasets/samples/ctu_13_neris.py`)
  kendi ifade gramerleriyle. 360 ilişki = 2 (protokol toplamı = bayt toplamı) + 34 (paket boyu ≤ 1500, 17 port × 2 yön)
  + 324 (min ≤ sum, max ≤ sum, min ≤ max; 3 × 18 port × 2 yön × 3 büyüklük).
- Gereken işlemler (`+`, `==`, `<=`, güvenli bölme, aile toplamı) basit bir ifade diline sığar; desen/şablon desteğiyle
  YAML ~10–20 satır. Desen desteği motorun genel özelliği olarak M3'te iki veri seti birlikte düşünülerek tasarlanmalı.
  Desen olmadan betikle üretilirse raporda "YAML otomatik üretildi" diye açıkça yazılır.
- CTU-13, K_generic'in bizim kurgumuz olmadığı (benchmark'ın kendi kısıtlarının aynen kullanıldığı) tek veri seti →
  hocanın 2. maddesi için en güçlü dayanak.
- M2 ile M3 bağımsız: ncaudit'in CTU'yu çalıştırması için TabularBench gerekmez.

**Kıyasın sınırı:** TabularBench'in raporladığı sayılarla birebir kıyas **iddia edilmez** (modeller TabTransformer/TabNet/RLN/STG/VIME;
norm L2; saldırı CAA/MOEVA; ortam Python `>=3.8.1,<3.11`, torch 1.12.1). Kıyas kısıt kümesi düzeyinde: aynı model + aynı ncaudit
saldırısı, yalnız kısıt seviyesi değişir.

**Riskler:**
- HF yol hatası: TabularBench kodu `ctu_13_neris/ctu_13_neris.csv` istiyor, gerçek yol `ctu_13/ctu_13_neris.csv` → yerel yol verilerek çözülür.
- Sınıf dengesizliği: yakalama gününe göre bölme (ilk 143.046 satır train; test günü iki train gününün arasında — 2026-11-28 düzeltmesi, `docs/karar_k_generic.md`). Train 139.584 normal / 3.462 botnet (~%2,42);
  test 54.675 normal / **407 botnet** (~%0,74) — alan incelemesinin akış sayımı. Geniş güven aralıkları; train/test oran kayması
  eşik seçiminde ve FPR yorumunda dikkate alınır.
- 756/757: CSV'de etiket dışı 757 sütun var; fazlası muhtemelen `window_timestamp`. Girdide kalırsa sızıntı riski → **DOĞRULANACAK (M2)**.
- `dyn_min`: Belge "saldırgan azaltamaz" diyor, metadata'da 432 sütunda `dyn_min=True`, ama `main` dalındaki kodun bu sütunu
  okumadığı görülüyor → K_generic "belgeye mi koda mı göre" sorusu ayrı bir alan kararıdır. **DOĞRULANACAK (M2'de çalıştırarak)**.
- CTU kısıtları zaten kısmen alana özgü (paket boyu ≤ 1500, min ≤ max ≤ sum) → K_generic–K2 farkı küçük çıkabilir (bulgu sayılır).
- CTU'da K2 adayları: alt paket boyu (taban veriden), sıfır bağlaşımı, göreli bütçe β, sıfır kuralı, tamsayı onarımı — **ayrı alan kararı**.

**B planı:** CTU YAML çevirisi 4. güne kadar çapraz doğrulamadan geçmezse NF-UNSW-NB15-v2.

**Seçilmeyenler:** NF-UNSW-NB15-v2 (aynı pcap'lerden türetilmiş → "başka veri seti" iddiası zayıf; TabularBench karşılığı yok),
CIC-IDS2017 (belgelenmiş etiketleme sorunları, Engelen vd. 2021; TabularBench karşılığı yok).

## Karar 2 — XGBoost'a saldırı: MLP'den aktarım (ana), gradyansız arama (B planı)

- MLP'ye karşı K0/K_generic/K1/K2'de üretilen **aynı** geçerli örnekler XGBoost'a (ve ayrıca 1D-CNN'e) verilir; sonuç **alt sınır** olarak raporlanır.
- Geçerlilik örneğin özelliğidir, hedef modele bağlı değildir → ek kod/YAML gerekmez; maliyet yalnızca `predict`.
- Modeller arası iddia: mutlak oranlar değil, kısıt seviyelerinin **sıralaması** (**güncel: K0 ≥ K1 ≥ K_generic ≥ K2**; ilk yazılan "K0 > K_generic ≥ K1 > K2" K_generic'te yön kuralı olmadığı varsayımına dayanıyordu ve 2026-11-28'de geçersiz oldu, bkz. `docs/karar_k_generic.md`). Beyaz kutu (MLP, CNN) ve
  aktarım (CNN, XGBoost) ayrı tablolarda.
- "XGBoost daha dayanıklı" sonucu aktarımdan çıkarılamaz.
- **B planı:** Aktarım her seviyede sıfıra yakın çıkarsa, sabit bir alt örneklemde ncaudit içinde YAML onarımlı basit gradyansız
  arama. Alt örneklem büyüklüğü Ömer'in kararı. (CTU'da 407 test botnet örneği olduğundan orada tamamına uygulanabilir.)
- **Seçilmeyenler:** TabularBench MOEVA (ayrı ortam + kısıtların ikinci dilde yazılması → "tek YAML" ilkesine aykırı; kısıtları amaç
  olarak ele alıyor; varsayılan ayarlarla örnek başına ~10 bin sorgu — tahmin, ölçülmedi), ART HopSkipJump/Boundary (K2 ilişkileri,
  artırılabilirlik, bütçe desteklenmiyor; minimum bozulma odaklı), ağaca özgü MILP (Kantchelian vd. 2016; takvim dışı),
  ayrı taklit modeli (MLP zaten vekil).
- Risk: XGBoost'un `sttl` gibi değiştirilemez özelliklere dayanması → düşük K1/K2 kaçışı; özellik önemleriyle raporlanır. Üç model tohumu.
- XGBoost ana ortamda kurulu değil; sürüm ilgili adımda sabitlenir.

## Savunmak için bilinmesi gerekenler
1. Neden CTU-13? → Benchmark'ın kendi NIDS veri seti; K_generic uydurulmadı.
2. 360 kısıt YAML'a nasıl? → Üç şablonun tekrarı; desenle yazıldı; benchmark'ın denetleyicisiyle doğrulandı.
3. TabularBench sayılarıyla kıyas? → Hayır; model/norm/saldırı farklı; kıyas kısıt kümesi düzeyinde.
4. XGBoost'a nasıl? → Aktarım; alt sınır; sıralama kıyaslanır.
5. Neden MOEVA değil? → Ayrı ortam + ikinci kısıt dili + CPU maliyeti; sınırlılık/gelecek çalışma.

## Öneri metnine girecek cümleler (taslak)
- "İkinci veri seti olarak, TabularBench'te kısıtlarıyla birlikte yayımlanan CTU-13 (Neris) sürümü seçilmiştir. Bu veri setinde genel kısıt seviyesi, benchmark'ın kendi kısıt kümesi aynen kullanılarak kurulmuş ve YAML çevirisinin doğruluğu benchmark'ın kısıt denetleyicisiyle sınanmıştır."
- "Gradyan bilgisi bulunmayan XGBoost modeli, MLP üzerinde üretilen ve kısıt denetiminden geçen örneklerin aktarımıyla değerlendirilmiştir. Elde edilen kaçış oranları gerçek bir saldırganın başarısı için alt sınır olarak yorumlanmış; modeller arası karşılaştırma mutlak oranlar yerine kısıt seviyelerinin sıralaması üzerinden yapılmıştır."

## DOĞRULANACAK
- 756/757 (`window_timestamp` girdi mi?); `dyn_min` uygulanıyor mu; TabularBench'in model ölçeklemesi (`TabScaler`) — M2'de.
- CTU özelliklerinin anlamı (pencere uzunluğu, min/max bağlantı başına mı) — FENCE tam metni okunamadı.
- MOEVA örnek başı CPU süresi (tahmin). Papernot vd. 2016'da DNN→ağaç aktarım oranı (yalnız özet okundu).
- MoEvA2'de saldırılan modeller (PDF okunamadı). NF-UNSW-NB15-v2 lisansı.
- Python 3.8.10 önerisi: **DOĞRULANDI** (README: "We recommend using Python 3.8.10."; `pyproject.toml`: `>=3.8.1,<3.11`).

## Kaynaklar (alan incelemesinin listesi)
Künyesi Crossref ile doğrulananlar:
- Simonetto, Ghamizi, Cordy 2024. TabularBench. NeurIPS 37 (D&B), 78394–78430. DOI 10.52202/079017-2492 · arXiv:2408.07579
- Simonetto, Ghamizi, Cordy 2024. CAA. NeurIPS 37, 27817–27849. DOI 10.52202/079017-0873
- Simonetto, Dyrmishi, Ghamizi, Cordy, Le Traon 2022. MoEvA2/C-PGD. IJCAI-22, 1313–1319. DOI 10.24963/ijcai.2022/183
- Chernikova, Oprea 2022. FENCE. ACM TOPS 25(4). DOI 10.1145/3544746
- García, Grill, Stiborek, Zunino 2014. Computers & Security 45, 100–123. DOI 10.1016/j.cose.2014.05.011
- Sarhan, Layeghy, Portmann 2022. MONET 27(1), 357–370. DOI 10.1007/s11036-021-01843-0
- Sarhan, Layeghy, Moustafa, Portmann 2021. LNICST, 117–135. DOI 10.1007/978-3-030-72802-1_9
- Sharafaldin, Habibi Lashkari, Ghorbani 2018. ICISSP, 108–116. DOI 10.5220/0006639801080116
- Engelen, Rimmer, Joosen 2021. IEEE SPW, 7–12. DOI 10.1109/SPW53761.2021.00009

Yalnız sayfası/özeti okunanlar: Papernot, McDaniel, Goodfellow 2016 (arXiv:1605.07277); Kantchelian, Tygar, Joseph 2016 (ICML, PMLR 48, 2387–2396).

Kod/veri: https://github.com/serval-uni-lu/tabularbench · https://huggingface.co/datasets/serval-uni-lu/tabularbench ·
https://pypi.org/project/tabularbench/ · https://staff.itee.uq.edu.au/marius/NIDS_datasets/
