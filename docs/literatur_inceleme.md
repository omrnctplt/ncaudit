# Literatür inceleme — aday makalelerin okunması (İÇ DOSYA, hocaya gitmez)

Tarih: 12 Kasım 2026. Künyeler açık kayıtlarla (Crossref/OpenAlex) doğrulandı.
Alıntılar makale metninden birebir alındı (≤15 kelime). Tam metinler arXiv PDF'lerinden `pdftotext` ile okundu.
Bu yüzden Yunan harfleri gibi bazı simgeler metne geçmemiş olabilir. Bu durum ilgili satırda belirtildi.
**Önemli:** arXiv sürümü ile dergi sürümü arasında fark olabilir. Sayfa numarası yerine bölüm numarası verildi.
SCIE durumu belirlenmedi; her dergi için "MJL'de kontrol edilecek".

**Erişim etiketleri:** TAM = tam metin okundu · ÖZET = yalnız özet okundu (OpenAlex özet kaydı ya da
yayıncı/kurum sayfası) · AÇILAMADI.

Bizim boşluk iddiamız (karşılaştırma ölçütü): *"aynı model üzerinde K0/K1/K2 (tutarlılık dahil)
saldırılarının başarı + L0 + değişiklik büyüklüğü ile karşılaştırılması ve bu seviyelerde adversarial
eğitimin kıyası incelenen çalışmalarda görülmemiştir"*.

---

## A. Metne girmiş ama tabloda olmayanlar

### A1. Han vd. 2021 — IEEE JSAC — TAM (arXiv:2005.07519)
**Künye (TÜBİTAK):** Han, D., Wang, Z., Zhong, Y., Chen, W., Yang, J., Lu, S., Shi, X., Yin, X. 2021. "Evaluating and Improving Adversarial Robustness of Machine Learning-Based Network Intrusion Detectors", IEEE Journal on Selected Areas in Communications, 39 (8), 2632-2647. DOI: 10.1109/jsac.2021.3087242
**İndeks:** Dergi (IEEE) — MJL'de kontrol edilecek.

| Sütun | İçerik |
|---|---|
| Veri seti | Kitsune ve CIC-IDS2017 (altı saldırı trafiği). "six well-known attacks from two up-to-date traffic datasets" (§VIII-A) |
| Yöntem | Gri/kara kutu, **trafik uzayında** saldırı: GAN ile hedef özellik üretimi + PSO ile trafik mutasyonu (paket ekleme, zamanlama). Savunma: adversarial feature reduction (AFR). |
| Saldırgan bütçesi | İki oran: "The first overhead ... is the rate of the number of crafted packets to that of original packets." ve "The second overhead ... is the rate of time elapsed of mutated traffic" (§VI-B, "Overhead budget"). Deneylerde düşük ve yüksek bütçe karşılaştırılıyor: "a lower (= 0.2, = 2) and a higher budget (= 0.5, = 5)" (§VIII-B). **Simge adları (muhtemelen λ) PDF'den metne geçmedi — DOĞRULANACAK.** |
| Temel sonuçlar | "our attack achieves >97% MER/DER on half of the traffic sets" (§VIII-B). Bütçe etkisi: "GAN+PSO with larger [bütçe] have 20-30% higher MER/DER" (§VIII-B). AT hakkında: "AT has a very limited and unstable defensive effect" (§VIII-G). |
| Sınırlılık (bizim değerlendirmemiz) | UNSW-NB15 yok. Özellik uzayında kısıt seviyesi karşılaştırması (K0/K1/K2) yok. Bütçe paket sayısı ve süre oranı olarak tanımlı; özellik başına göreli değişiklik değil. |
| Bizimle ilişkisi | **Göreli bütçe β'mızın öncülü.** Bütçe oranı orijinal trafiğe göre tanımlanıyor, bu bizim "orijinal birimde göreli bütçe" fikrimizle aynı mantıkta. Ancak onlarınki trafik uzayında (paket sayısı/süre oranı), bizimki özellik uzayında (özellik başına oran). Metinde "Han vd.'nin paket ve süre oranı bütçesinden esinlenen" diye anılabilir, "aynı tanım" denmemeli. |
| Boşluk iddiasıyla ilişkisi | **Destekliyor / dokunmuyor.** Aynı model üzerinde kısıtsız–kısıtlı karşılaştırma ya da K1/K2 ayrımı yok. AT kısıtlı/kısıtsız karşılaştırması da yok (yalnız AT, FS ve AFR kıyaslanıyor). |

### A2. Debicha vd. 2023 — Computers & Security — TAM (arXiv:2303.06664)
**Künye (TÜBİTAK):** Debicha, I., Cochez, B., Kenaza, T., Debatty, T., Dricot, J. M., Mees, W. 2023. "Adv-Bot: Realistic adversarial botnet attacks against network intrusion detection systems", Computers & Security, 129, 103176. DOI: 10.1016/j.cose.2023.103176
**İndeks:** Dergi (Elsevier) — MJL'de kontrol edilecek.

| Sütun | İçerik |
|---|---|
| Veri seti | "the CTU-13 [54] and CSE-CIC-IDS2018 [55] datasets were used" (§3.2). Yalnız botnet trafiği. |
| Yöntem | Kara kutu, vekil modeller (MLP, RF, KNN) ve aktarım. Değiştirilebilir etkenler süre, paket sayısı, giden/gelen bayt (§3.1). 15 maskeli kombinasyon (§3.6). Her adımdan sonra `Proj()` ile sözdizimsel ve anlamsal kısıtlar uygulanıyor. Türetilmiş özellikler yeniden hesaplanıyor: "the Proj function will make sure that the dependents features will change values accordingly" (§3.5). Savunma: özellik gruplarına göre MLP alt dedektörlerinden oluşan bir adversarial dedektör (§3.7). |
| Temel sonuçlar | "on average, the detection rate dropped to 21.9%" (§4.2, saldırganın kendi modelleri arası aktarım). |
| Sınırlılık | UNSW-NB15 yok. Kısıtsız (K0) taban saldırı ile aynı model üzerinde karşılaştırma yapılmıyor. L0/L2 raporu yok, yalnız "differences in perturbation" analizi var (§4). AT yalnız karşılaştırma tabanı ("adversarial training detection", §4.4). |
| Bizimle ilişkisi | **K2 yaklaşımımızın (temel özellik değiştir, türetilmişi yeniden hesapla) doğrudan öncülü.** Debicha'nın `Proj()`'u bizim onarım adımımıza denk düşüyor. |
| Boşluk iddiasıyla ilişkisi | **Daraltıyor.** "Türetilmiş özellikleri yeniden hesaplayan tutarlılık onarımı" tek başına yeni değil. Bizim farkımız: UNSW-NB15, aynı modelde K0/K1/K2 seviye karşılaştırması, L0/büyüklük ölçümü ve seviyelere göre AT. |

---

## B. Hakemin önerdiği çalışmalar

### B1. Chernikova & Oprea 2022 — FENCE — ACM TOPS — TAM (arXiv:1909.10480v4)
**Künye (TÜBİTAK):** Chernikova, A., Oprea, A. 2022. "FENCE: Feasible Evasion Attacks on Neural Networks in Constrained Environments", ACM Transactions on Privacy and Security, 25 (4), 1-34. DOI: 10.1145/3544746
**İndeks:** Dergi (ACM) — MJL'de kontrol edilecek.

| Sütun | İçerik |
|---|---|
| Veri seti | CTU-13 (Neris botnet senaryoları 1, 2, 9) ve MADE kötü amaçlı alan adı verisi (§5.1, §6.1). |
| Yöntem | Kısıtlı gradyan saldırısı (Projected/PGD tabanlı ve Penalty). Bir "aile"nin temsilci özelliği gradyanla güncelleniyor, bağımlılar yeniden hesaplanıyor: "the dependent features are updated with the UPDATE_DEP algorithm" (§3.4). Desteklenen kısıtlar: aralık, oran, one-hot, istatistiksel ve doğrusal/doğrusal olmayan bağımlılıklar (§3.4). Pertürbasyon L2 uzaklığıyla ölçülüyor. |
| Temel sonuçlar | "The attack reaches 99% success rate at [L2] distance 16" (§5.3). C&W'nin kısıtları ihlal ettiği gösteriliyor (§3.2, Tablo 2). AT: "success rate ... drops for the adversarially-trained model and reaches only 16.5%" (§6.5). |
| Sınırlılık | UNSW-NB15 yok. Kısıtsız ve kısıtlı saldırıların aynı ölçütte başarı karşılaştırması yok (taban saldırılar rastgele özellik seçimi). AT yalnız kısıtlı örneklerle yapılmış; kısıtsız AT ile kıyas yok. L0 raporu yok. |
| Bizimle ilişkisi | **K2 + PGD + onarım fikrinin en güçlü öncülü.** Bizim "temel özellik değiştir, türetilmişi yeniden hesapla" yaklaşımımız FENCE'in "family / UPDATE_DEP" yapısıyla aynı mantıkta. Metinde FENCE'e atıf yapmak **zorunlu**. |
| Boşluk iddiasıyla ilişkisi | **Daraltıyor (önemli).** "Tutarlılık koşullarını PGD'ye her adımda dahil etmek" yeni değil (FENCE 2019/2022). Bizim yeniliğimiz bu tekniğin değil, **karşılaştırmalı tasarımın** (K0/K1/K2 aynı modelde, L0 + büyüklük, seviyelere göre AT) ve UNSW-NB15'e özgü veri üzerinde doğrulanmış kuralların katkısı olarak yazılmalı. |

### B2. Sheatsley vd. 2022 — Journal of Computer Security — TAM (arXiv:2011.01183v3, "Adversarial Examples in Constrained Domains")
**Künye (TÜBİTAK):** Sheatsley, R., Papernot, N., Weisman, M. J., Verma, G., McDaniel, P. 2022. "Adversarial examples for network intrusion detection systems", Journal of Computer Security, 30 (5), 727-752. DOI: 10.3233/jcs-210094
**İndeks:** Dergi (IOS Press) — MJL'de kontrol edilecek. arXiv başlığı dergi başlığından farklı. arXiv kaydına göre "accepted to Journal of Computer Security"; arXiv metni ile dergi sürümünün aynı olduğu DOĞRULANACAK.

| Sütun | İçerik |
|---|---|
| Veri seti | "the NSL-KDD [44] and UNSW-NB15 [30]" (§1); ayrıca kıyas için MNIST ve GTSRB (§4). |
| Yöntem | Kısıtlar veriden öğreniliyor (birincil/ikincil özellikler; ör. protokol → bayraklar, birinci dereceden mantık, §3.3). Adaptive JSMA (kısıtlara uyan L0 saldırısı) ve Histogram Sketch Generation (evrensel pertürbasyon). Kısıtlı (NIDS) ve kısıtsız (görüntü) alanlar karşılaştırılıyor. |
| Temel sonuçlar | "misclassification rates in constrained domains that were comparable to those of unconstrained domains (greater than 95%)" (Özet). "constraints do not appear to make a domain robust" (Özet). Yalnız beş rastgele özellik değiştirilebilirken bile "~50% success rate" (§1, katkı 3). |
| Sınırlılık | Kısıtlar mantıksal/kategorik (protokol–servis–bayrak) türde; `sbytes=spkts×smean` gibi aritmetik tutarlılık yok. Karşılaştırma alanlar arası (NIDS ve görüntü), **aynı NIDS modelinde K0 ve kısıtlı saldırı karşılaştırması değil**. Değiştirilen özelliklerin büyüklüğü sınırsız (JSMA). AT yok. |
| Bizimle ilişkisi | **Bulgularımızla çelişen önemli bir karşı-kanıt**: onlarda kısıtlar başarıyı düşürmüyor, bizde K1/K2 kaçışı çok düşük (pilot: ε=0,15'te %4,1 ve %0,6). Olası nedenler: L0 saldırısı + sınırsız büyüklük ↔ bizim L∞ ε / göreli bütçemiz; bizim artırılabilirlik (yön) kuralımız; aritmetik tutarlılık. Tartışma bölümünde ele alınmalı. L0'ı birincil ölçüt olarak kullanması da metrik seçimimizi destekliyor. |
| Boşluk iddiasıyla ilişkisi | **Daraltıyor.** UNSW-NB15'te "kısıtlı ve kısıtsız" karşılaştırması ve L0 ölçümü yapılmış. Ama aynı model üzerinde değil, tutarlılık seviyesi ayrımı (K1/K2) yok ve AT yok. |

### B3. Teuffenbach vd. 2020 — CD-MAKE, LNCS 12279 — ÖZET (tam metin açılamadı)
**Künye (TÜBİTAK):** Teuffenbach, M., Piatkowska, E., Smith, P. 2020. "Subverting Network Intrusion Detection: Crafting Adversarial Examples Accounting for Domain-Specific Constraints", Lecture Notes in Computer Science, 301-320. DOI: 10.1007/978-3-030-57321-8_17
**İndeks:** Konferans bildirisi (LNCS kitap serisi), dergi değil.
**Erişim:** IFIP/HAL tam metin sayfası bot doğrulaması (CAPTCHA benzeri) gösterdi, bırakıldı. Springer giriş istedi. Lancaster kaydında "Full text not available". Univie sunucusu bağlantıyı reddetti. Yalnız Lancaster kaydındaki özetin bir özeti alındı (birebir alıntı alınamadı).

| Sütun | İçerik |
|---|---|
| Veri seti | Özette yalnızca "iki kıyaslama veri seti" deniyor, adları yok — DOĞRULANACAK. |
| Yöntem (özete göre) | Mevcut saldırı algoritmaları NIDS özellik kısıtlarına göre genişletiliyor. Her özelliği değiştirmenin zorluğu optimizasyon hedefine ekleniyor. Yeni bir saldırı maliyeti ölçütü tanımlanıyor. |
| İkincil kaynak | Grini vd. (2025, §II) bu çalışmayı şöyle anıyor: "enhance the Carlini & Wagner attack by incorporating some feature limitations and weightings". |
| Bizimle ilişkisi | "Özellik başına değiştirme maliyeti/ağırlığı" bizim göreli bütçe fikrimize yakın. |
| Boşluk iddiasıyla ilişkisi | Özetten kesin bir şey söylenemez. Muhtemelen **hafif daraltıyor** (özellik bazlı kısıt + maliyet ölçütü). K0/K1/K2 ve AT karşılaştırması özette yok. |

### B4. Simonetto vd. 2022 — IJCAI (MoEvA2 / C-PGD) — TAM (arXiv:2112.01156)
**Künye (TÜBİTAK):** Simonetto, T., Dyrmishi, S., Ghamizi, S., Cordy, M., Le Traon, Y. 2022. "A Unified Framework for Adversarial Attack and Defense in Constrained Feature Space", Proceedings of the Thirty-First International Joint Conference on Artificial Intelligence, 1313-1319. DOI: 10.24963/ijcai.2022/183
**İndeks:** Konferans (IJCAI).

| Sütun | İçerik |
|---|---|
| Veri seti | LCLD (kredi), CTU-13 (botnet, FENCE'in özellik mühendisliği yapılmış sürümü), Malware, URL (§5.1). CTU-13 için "324 immutable features and 360 feature relationship constraints" (§5.1). |
| Yöntem | Kısıt dili (doğrusal ve doğrusal olmayan ilişkiler, §2.1). C-PGD (kısıtlar kayıp fonksiyonunda) ve MoEvA2 (genetik, çok amaçlı). Savunma: kısıtlı örneklerle adversarial retraining + "engineered constraints". |
| Temel sonuçlar | "PGD and PGD + SAT fail to generate any constrained adversarial examples" (§6.1). CTU-13'te C-PGD de başarısız: "the attack fails to generate any constrained adversarial examples" (§6.1). LCLD'de C-PGD %9,85 (§6.1). "adversarial retraining remains an effective defense against constrained attacks" (§6.2). |
| Sınırlılık | NIDS'te yalnız CTU-13 kullanılmış, UNSW-NB15 yok. Kısıtsız örneklerle yapılan AT ile kısıtlı AT karşılaştırması yok (bunu Dyrmishi vd. 2023 yapıyor). L0 raporu yok. |
| Bizimle ilişkisi | **B planı ve pilot bulgusu için güçlü dayanak:** kısıtlı gradyan saldırısının çok zayıf kalması (bizim K2 %0,6) literatürde de görülüyor. MoEvA2/CAA, B planındaki "kısıtı destekleyen başka saldırı" adayı. |
| Boşluk iddiasıyla ilişkisi | **Daraltıyor.** Kısıtlı saldırı + kısıtlı AT birlikte değerlendirilmiş, ama tablo verisi genelinde ve NIDS için yalnız CTU-13'te. K0/K1/K2 seviye ayrımı ve L0/büyüklük karşılaştırması yok. |

### B5. (Tarama sırasında bulunan, EN KRİTİK) Alhussien vd. 2024 — IEEE TNSM — TAM (NSF PAR'daki yayıncı PDF'i: par.nsf.gov/servlets/purl/10559006)
ElShehaby & Matrawy (2026) Ek B'den bulundu.
**Künye (TÜBİTAK):** Alhussien, N., Aleroud, A., Melhem, A., Khamaiseh, S. Y. 2024. "Constraining Adversarial Attacks on Network Intrusion Detection Systems: Transferability and Defense Analysis", IEEE Transactions on Network and Service Management, 21 (3), 2751-2772. DOI: 10.1109/tnsm.2024.3357316
**İndeks:** Dergi (IEEE) — MJL'de kontrol edilecek.

| Sütun | İçerik |
|---|---|
| Veri seti | "We employed the UNSW-NB15 and IoT-23 datasets" (§V-A). UNSW-NB15'ten dengeli örneklem: "17,814 benign flows and 17,814 attack flows" (§V-A). One-hot + Min-Max (§V-A). |
| Yöntem | Dört tür kısıt: "feature mutability constraints, feature value constraints, feature dependency constraints and distribution preserving constraints" (Özet). Değiştirilemezler: "I ∈ {protocol, state, service}" (§IV-A). Bağımlılık örnekleri: ortalama paketler arası süre = süre / paket sayısı (§IV-A); `tcprtt` ile synack+ackdat ilişkisi ve `sttl` (§IV-A). Saldırılar: ZOO (kara kutu), DeepFool ve C&W (beyaz kutu), DNN 256-256-128 (§V-B). Kısıtlar saldırıdan sonra projeksiyonla uygulanıyor (Algoritma 1, satır 6–8). |
| Temel sonuçlar | C&W kısıtsız %99,30 → kısıtlı UNSW'de "drops to 42.20%" (§V-D). DeepFool kısıtlı UNSW'de "very low ASR of x ≤ 0.001%" (§V-D). AT: kısıtlı ve kısıtsız örneklerle yeniden eğitim karşılaştırılıyor: "both constrained and unconstrained AEs improved the model's robustness" (§V-D-3). Bazı senaryolarda "unconstrained AEs add more robustness" (§V-D-3). |
| Sınırlılık | Kısıtlar tek paket halinde uygulanıyor, **sadece maske/yön (K1) ile tutarlılık dahil (K2) ayrı seviye olarak ölçülmüyor**. FGSM/PGD yok; ε yok. **L0 ve değişiklik büyüklüğü raporlanmıyor** (yalnız ASR, Acc ve üretim süresi). Kısıtlar saldırı içinde değil sonradan projeksiyonla uygulanıyor. AT örnekleri çoğunlukla başka modelden aktarılıyor (SMSS/DMSS/SMDS/DMDS senaryoları). Tutarlılık kurallarının veride ne kadar tuttuğu raporlanmıyor. ElShehaby & Matrawy (Ek B-C) bunu yalnız özellik uzayında kalmakla eleştiriyor. |
| Bizimle ilişkisi | **En yakın çalışma (ElShehaby'nin önüne geçiyor).** Aynı veri seti, aynı ön işleme (one-hot + MinMax), aynı değiştirilemez kategorikler, kısıtlı vs kısıtsız saldırı ve kısıtlı vs kısıtsız AT. **Tabloya eklenmesi ve metinde atıf yapılması zorunlu.** |
| Boşluk iddiasıyla ilişkisi | **İddiayı kısmen ÇÜRÜTÜYOR.** "UNSW-NB15'te kısıtlı ve kısıtsız saldırı karşılaştırması" ve "kısıtlı ve kısıtsız örneklerle AT karşılaştırması" artık yeni değil. **Hâlâ geçerli olanlar:** (i) K1 ile K2'nin ayrı seviyeler olarak karşılaştırılması (tutarlılığın marjinal etkisi), (ii) L0 / L2 / L∞ / orijinal birim değişiklik büyüklüğü ile eşdeğerlik analizi, (iii) kısıtların PGD'nin her adımında onarımla uygulanması (sonradan projeksiyon değil) ve göreli bütçe β, (iv) tutarlılık kurallarının veride doğrulanıp sapma oranının raporlanması, (v) AT'nin aynı modelde K0/K1/K2 örnekleriyle ve saldırılar savunmalı modele karşı yeniden üretilerek ölçülmesi. |

---

## D. Kontroller

### D1. Grini vd. 2025 — "%80,3 geçersiz" hangi veri setinde? — TAM (arXiv:2505.01328)
**Künye güncellemesi (önemli):** Artık ön baskı değil, **konferans bildirisi**: Grini, A., Taheri, O., El Khamlichi, B., El Fallah-Seghrouchni, A. 2025. "Constrained Network Adversarial Attacks: Validity, Robustness, and Transferability", 2025 21st International Conference on Distributed Computing in Smart Systems and the Internet of Things (DCOSS-IoT), 771-776. DOI: 10.1109/dcoss-iot65416.2025.00117. → `literatur_tablosu.md` satır 9'daki "Ön baskı (arXiv'de yayın yeri yok)" ifadesi düzeltilmeli.
- **Veri seti: NSL-KDD.** "We utilize the established NSL-KDD dataset [19] to evaluate our approach" (§IV-A-1). Mevcut tabloda "IoT/NIDS (özette veri seti adı belirtilmemiş)" yazıyor → "NSL-KDD" olarak düzeltilmeli.
- %80,3, bir MLP üzerinde saldırı yöntemleri arasındaki **en yüksek** geçersizlik oranı: "with our findings indicating rates as high as 80.3%" (§IV-B). Şekil 1'de değerler arasında "80.29%" görünüyor (MLP). Hangi saldırıya ait olduğu şekil metninden kesin çıkarılamadı — DOĞRULANACAK (PGD/FGSM/BIM'den biri olabilir).
- Ayrıca: "PGD, FGSM, and BIM are less suitable ... given their propensity to modify all traffic attributes" (§IV-B). Bu ifade L0 ölçümümüzü destekliyor.
- Saldırılar yalnız saldırı örneklerine uygulanmış: "we generate adversarial examples solely from the malicious traffic" (§IV-A-1). Bizim tasarımımızla aynı.
- **Boşluk iddiasıyla ilişkisi:** Geçerlilik oranını (bizim AS2) ölçüyor ama kısıtlar **saldırı sonrası filtre** olarak uygulanıyor ("acts as a filter for adversarial examples", §III-B). Kısıtlı saldırı üretimi ve AT yok. **Destekliyor.**

### D2. Hasan vd. 2026 (IoT) — aynı %80,3'ü Grini'den mi alıyor? — ÖZET (tam metin açılamadı)
- Özet (CSU Research Output sayfası, Chrome ile okundu): "render up to 80.3% of adversarial examples invalid under real-world constraints". Makale bir **derleme** ("Review article", 41 sayfa, CC BY).
- Tam metin PDF'i (CSU deposu) Cloudflare bot doğrulaması gösterdi, bırakıldı. ScienceDirect sayfası için Chrome okuma izni yok, WebFetch 403 verdi. **%80,3'ün kaynağı tam metinden doğrulanamadı.**
- **Çıkarım (kanıt değil):** Aynı sayı (%80,3), aynı ifade kalıbı ("overstate real-world vulnerabilities"; Grini: "significantly overstating real-world vulnerabilities") ve derleme türü, sayının Grini vd.'den (NSL-KDD) aktarıldığını düşündürüyor. **DOĞRULANACAK:** Ömer PDF'i tarayıcıdan açıp "80.3" araması yapmalı.
- **Öneri:** Doğrulanana kadar öneri metninde %80,3 Hasan'a değil **Grini vd. 2025'e (NSL-KDD)** atfedilmeli. Hasan yalnızca "derleme, aynı sonuca varıyor" diye anılmalı. Mevcut tabloda Hasan satırındaki alıntı korunabilir, ama "Pilot bulgumuz bunun UNSW-NB15'teki sayısal karşılığı" cümlesi Grini'ye taşınmalı.

### D3. ElShehaby & Matrawy 2026 (JISA) — tam metin açık mı, yöntem bize ne kadar yakın? — TAM (arXiv:2409.07448v4, 18 Haz 2025)
- **Erişim:** OpenAlex'e göre hibrit açık erişim (oa_status=hybrid). arXiv v4 tam metin okundu. JISA sürümüyle farkı DOĞRULANACAK.
- **Tehdit modeli:** Saldırgan özellik vektörüne erişemiyor, yalnız paket/akış değiştirebiliyor: "can only access and alter network packets or flows (problem-space modifications)" (§II).
- **Yöntem:** Beş alanın geometrik ortalaması olan Perturb-ability Score (PS) (§III-B). Savunma: PS'ye dayalı özellik seçimi (Option A) ve maskeleme (Option B) (§IV).
- **Pertürbasyon düzeyleri sistematiği (§X-A, bizim K0/K1/K2'ye çok benziyor):** "Level 1 ... without taking NIDS features constraints into consideration"; "Level 2 ... taking NIDS features constraints (correlations, categorical and binary features)". Level 3–4 problem uzayında.
- **Deneyler:** Alhussien vd.'nin kısıtlı ZOO ve C&W saldırıları UNSW-NB15'te: kısıtlı C&W ASR %59,70 → PS maskesiyle %0,00 (§X-C, Tablo XI). AT: kısıtlı ZOO %0,81, kısıtlı C&W %3,89 (§X-D, Tablo XII).
- **Bize yakınlığı:** Kısıt bilgisini **savunma** (özellik çıkarma/maskeleme) için kullanıyor. Aynı modelde Level 1 ile Level 2 saldırı başarısını karşılaştırmıyor. L0/büyüklük yok. AT yalnız kısıtlı örneklerle, kısıtsız AT ile kıyaslanmıyor. Özellik bazlı PS sınıflandırması (yüksek/orta/düşük), bizim tehdit modeli tablomuzla (değiştirilebilir/artırılabilir/değiştirilemez) **karşılaştırılabilir**. Tehdit modeli belgesinde UNSW-NB15 PS tablosuyla yan yana konması önerilir.
- **Boşluk iddiasıyla ilişkisi:** **Destekliyor** (Level sistematiği bizim seviyelerimizin literatürdeki karşılığı, ama seviyeler arası deneysel karşılaştırma yapılmıyor). Tabloda "en yakın çalışma" etiketi Alhussien vd. 2024'e verilmeli.

---

## C. literatur_adaylar.md — öncelikli 8 dergi + 4 bildiri

Künyelerin hepsi `dogrula.py doi` ile doğrulandı. Özet metinleri OpenAlex özet kaydından okundu (ÖZET), tam metinler arXiv'den okundu (TAM). MDPI sayfaları WebFetch'e 403 döndü.

### C1. Zhang vd. 2025 — ETA — IEEE TDSC — TAM, kısmen (arXiv:2401.10691)
**Künye:** Zhang, H., Han, D., Zhuang, S., Wang, Z., Sun, J., Liu, Y., Liu, J., Dong, J. 2025. "Explainable and Transferable Adversarial Attack for ML-Based Network Intrusion Detectors", IEEE Transactions on Dependable and Secure Computing, 22 (5), 5090-5107. DOI: 10.1109/tdsc.2025.3560486 — Dergi, MJL'de kontrol edilecek.
- Veri seti: arXiv sürümünde "Two of these datasets are: CIC-IDS2017 and Kitsune" (§5.1). **Dergi özeti "three NIDSs datasets" diyor** → sürüm farkı, DOĞRULANACAK.
- Yöntem: Aktarıma dayalı kara kutu saldırısı, ISFS (önemli-hassas özellik seçimi). Trafik uzayı kısıtları özellik uzayı kısıtlarına çevriliyor: "we transform the traffic-space constraints ... into feature-space constraints" (§4.1.1, Tanım 3).
- Sonuç: "an average attack success rate of 70%, a 30% improvement" (§1, arXiv).
- Boşluk iddiasıyla ilişkisi: **Dokunmuyor.** Aktarım ve açıklanabilirlik odaklı. UNSW-NB15 yok, K seviyesi karşılaştırması yok, AT yok. Ek deney (aktarılabilirlik) için kaynak olarak kullanılabilir.

### C2. Ennaji vd. 2025 — IEEE Access (derleme) — TAM (arXiv:2409.18736v3)
**Künye:** Ennaji, S., de Gaspari, F., Hitaj, D., Kbidi, A., Vincenzo Mancini, L. 2025. "Adversarial Challenges in Network Intrusion Detection Systems: Research Insights and Future Prospects", IEEE Access, 13, 148613-148645. DOI: 10.1109/access.2025.3600984 — Dergi, MJL'de kontrol edilecek.
- **arXiv:2409.18736'nın dergi sürümü olduğu teyit edildi** (OpenAlex aynı kayıtta arXiv konumunu listeliyor, başlık ve yazarlar aynı). → `literatur_tablosu.md`deki "bulunan tek kayıt arXiv" notu düzeltilmeli. Künyede "Kbidi, A." Crossref'ten geliyor; arXiv'de "ALICIA K BIDI" yazıyor → yazar adı DOĞRULANACAK.
- İlgili alıntı: "Due to the difficulties in adhering to the constraints and interdependencies among features" (§1, katkılar) — kısıtlı saldırıların az çalışıldığını söylüyor.
- Boşluk iddiasıyla ilişkisi: **Destekliyor** (derleme, motivasyon kaynağı).

### C3. Ennaji, Benkhelifa, Mancini 2026 — Complex & Intelligent Systems — TAM, kısmen (arXiv:2506.20576)
**Künye:** Ennaji, S., Benkhelifa, E., Mancini, L. V. 2026. "Vulnerability disclosure through adaptive black-box adversarial attacks in network intrusion detection systems", Complex & Intelligent Systems, 12 (1), 18. DOI: 10.1007/s40747-025-02115-0 — Dergi, MJL'de kontrol edilecek. (Aday listesinde yıl 2025 yazıyor; Crossref'e göre 2026, 12(1).)
- Veri seti: "derived from the CSE-CIC-IDS2018 dataset" (§IV).
- Yöntem: Değişim noktası tespiti ve nedensellik analiziyle hassas özellik seçimi, az sorgulu kara kutu saldırı (Özet).
- Boşluk iddiasıyla ilişkisi: **Dokunmuyor.** Kara kutu, tek veri seti, AT yok.

### C4. He vd. 2026 — TabAttackBench — Expert Systems with Applications — TAM, kısmen (arXiv:2505.21027)
**Künye:** He, Z., Ouyang, C., Wen, L., Liu, C., Moreira, C. 2026. "TabAttackBench: A benchmark for adversarial attacks on tabular data", Expert Systems with Applications, 301, 130491. DOI: 10.1016/j.eswa.2025.130491 — Dergi, MJL'de kontrol edilecek. (Crossref yılı 2026.)
- Veri setleri: on bir veri seti, "spanning finance, energy, and healthcare domains" (Özet). **NIDS verisi yok.**
- Yöntem: FGSM, BIM, PGD, DeepFool, C&W; dört algılanamazlık ölçütü. Sparsity tanımı: "the number of features whose values differ between x and x~" (Tanım 11), yani L0.
- Sonuç: "ℓ∞-based attacks achieving higher success but lower subtlety" (Özet).
- Boşluk iddiasıyla ilişkisi: **Destekliyor**: başarıyı ε dışında L0/yakınlık ölçütleriyle değerlendirmenin yerleşik bir yaklaşım olduğunu gösteriyor (hocanın uyarısına dayanak). NIDS'te değil.

### C5. Wang & Yan 2025 — Electronics (AuxAtWGAN) — ÖZET (MDPI 403)
**Künye:** Wang, G., Yan, Q. 2025. "A Method for Improving the Robustness of Intrusion Detection Systems Based on Auxiliary Adversarial Training Wasserstein Generative Adversarial Networks", Electronics, 14 (11), 2171. DOI: 10.3390/electronics14112171 — Dergi, MJL'de kontrol edilecek.
- Özet: FGSM, PGD ve C&W ile karışık örnekler, WGAN tabanlı dedektör. Sonuç: "average attack success rate ... decreases to 27.56%" (Özet). Veri seti özette yok — DOĞRULANACAK.
- Boşluk iddiasıyla ilişkisi: **Dokunmuyor.** Özette kısıt yok (kısıtsız kurgu). Grup 1'e (kısıtsız AT) örnek.

### C6. Yang vd. 2026 — HAD — IEEE TIFS — ÖZET (erken erişim, cilt/sayfa yok)
**Künye:** Yang, S., Zheng, X., Li, J., Xu, J., Ngai, E. C. H. 2026. "HAD: Hierarchical Adversarial Defense for Network Intrusion Detection", IEEE Transactions on Information Forensics and Security, 1-1. DOI: 10.1109/tifs.2026.3750723 — Dergi, MJL'de kontrol edilecek.
- Özet: "perturbations are typically constrained to a limited subset of features to preserve traffic semantics". EP (Evasion Potential) ölçütüyle özellikleri "manipulable and non-manipulable" diye ayırıyor. Kontrastif öğrenmeye dayalı savunma.
- Boşluk iddiasıyla ilişkisi: **Hafif daraltıyor**: özellik değiştirilebilirliği maskesi (K1 benzeri) savunmada kullanılıyor. K0/K1/K2 saldırı karşılaştırması özette yok. Veri setleri özette yok — DOĞRULANACAK.

### C7. Nikolskaya & Rybolovlev 2026 — Programming and Computer Software — ÖZET (kapalı erişim)
**Künye:** Nikolskaya, A. G., Rybolovlev, D. A. 2026. "On the Formalization of Constrained Adversarial Attacks in Network Traffic Analysis", Programming and Computer Software. DOI: 10.1134/s0361768826700544 — Dergi (cilt/sayfa henüz yok), MJL'de kontrol edilecek.
- Özet: Kavramsal derleme, deney yok gibi görünüyor. "the effectiveness of constrained attack methods and constraint-handling approaches remains an open question" (Özet).
- Boşluk iddiasıyla ilişkisi: **Destekliyor** (2026 tarihli bir dergi makalesi, kısıt ele alma yöntemlerinin etkinliğini "açık soru" olarak tanımlıyor). Motivasyon cümlesi için iyi bir kaynak.

### C8. Li, Qiao, Lee 2025 — Future Internet — ÖZET (MDPI 403)
**Künye:** Li, M., Qiao, Y., Lee, B. 2025. "Adversarial Robustness Evaluation for Multi-View Deep Learning Cybersecurity Anomaly Detection", Future Internet, 17 (10), 459. DOI: 10.3390/fi17100459 — Dergi, MJL'de kontrol edilecek.
- Özet: FGSM, "with the ε parameter increasing from 0.01 to 0.2", "on the TON_IoT and UNSW-NB15 datasets". Çok görüşlü (multi-view) model tek görüşlüden daha dayanıklı.
- Boşluk iddiasıyla ilişkisi: **Destekliyor** — UNSW-NB15'te **kısıtsız** FGSM, bizim ε aralığımızla aynı (0,01–0,2). Grup 1'e (kısıtsız ε-topu) 2025 tarihli ikinci bir dergi örneği.

### Bildiriler
**C9. Brockmann vd. 2025 — IEEE LCN — ÖZET (kapalı).** Brockmann, D., Lanfer, E., Wintering, N., Aschenbruck, N. 2025. "Now You See Me / Now You Don't: Constrained Adversarial Attacks in Network Intrusion Detection Across Datasets and Machine Learning Models", 2025 IEEE 50th Conference on Local Computer Networks (LCN), 1-9. DOI: 10.1109/lcn65610.2025.11146065.
- Özet: altı mimari, üç kara kutu saldırısı, dört NID veri seti; "use a highly restricted feature subset to apply perturbations to". Sonuç: "attack success rates of 0.1-36.9%". Pertürbasyon küçültme ve özellik analizi var ("single features greatly impact classification").
- Boşluk iddiasıyla ilişkisi: **Daraltıyor (hafif)**: kısıtlı alt kümeyle saldırı + değişen özellik analizi. Ama özette kısıtsız karşılaştırma ve AT yok; veri setlerinin adları özette yok (UNSW-NB15 dahil mi — DOĞRULANACAK).

**C10. Hasan vd. 2025 — IEEE LCN — ÖZET (kapalı).** Hasan, M. M., Islam, R., Mamun, Q., Islam, M. Z., Gao, J. 2025. "Implementing Practical Problem-Space Adversarial Attacks on Modern Network Intrusion Detection Systems", 2025 IEEE 50th Conference on Local Computer Networks (LCN), 1-7. DOI: 10.1109/lcn65610.2025.11146360.
- Özet: Scapy ile problem uzayı saldırıları, "evasion rates reaching 72% for reconnaissance traffic". Hasan vd. 2026 derlemesiyle aynı yazarlar.
- Boşluk iddiasıyla ilişkisi: **Dokunmuyor** (problem uzayı). Sınırlılık bölümümüz (özellik uzayı) için referans.

**C11. Catillo, Pecchia, Villano 2025 — LNCS — AÇILAMADI (kapalı, OpenAlex'te özet yok).** Catillo, M., Pecchia, A., Villano, U. 2025. "Detection of Adversarial Examples by Adversarial Training: A Study on the Suitability of FGSM for Hardening NIDS Against Problem-Space Attacks", Lecture Notes in Computer Science, 232-249. DOI: 10.1007/978-3-032-00644-8_14.
- Yalnız başlığa göre: **FGSM ile (kısıtsız) AT'nin problem uzayı saldırılarına karşı yeterliliği**, yani AS3'ün doğrudan konusu. İçerik okunmadı. **Ömer erişim yolu arayabilir (kütüphane).** Okunmadan boşluk değerlendirmesi yapılamaz.

**C12. Verkerken vd. 2026 — ACM ASIA CCS — TAM, kısmen (arXiv:2605.25822).** Verkerken, M., D'hooge, L., Volckaert, B., De Turck, F., Apruzzese, G. 2026. ""What is the Problem Space?" Defining Host-space Adversarial Perturbations against Network Intrusion Detection Systems", Proceedings of the ACM Asia Conference on Computer and Communications Security, 1043-1059. DOI: 10.1145/3779208.3807482.
- Sistematik literatür taraması: "through a systematic literature review (n=316), we found that prior work applied perturbations by manipulating pre-collected datapoints" (Özet). Deneyler CICIDS17/18 ve gerçek ağda SSH kaba kuvvet (§5).
- Boşluk iddiasıyla ilişkisi: **Dokunmuyor, ama sınırlılığımızı keskinleştiriyor.** Özellik uzayındaki her çalışma (bizimki dahil) "host-space" açısından gerçekçilik iddiasında sınırlı. Sınırlılık paragrafında atıf yapılmalı ("gerçekçiliğe yaklaşır, garanti etmez").

---

## E. SONUÇ

### E1. İddiayı çürüten/daraltan çalışmalar
| Çalışma | Etki | Neyi aldı |
|---|---|---|
| **Alhussien vd. 2024 (TNSM)** | **Kısmen çürütüyor** | UNSW-NB15'te aynı DNN üzerinde kısıtlı vs kısıtsız saldırı ve kısıtlı vs kısıtsız AT. Değiştirilebilirlik + değer + bağımlılık kısıtları. |
| Chernikova & Oprea 2022 (FENCE, TOPS) | Daraltıyor | Bağımlılıkları her PGD adımında güncelleyen kısıtlı saldırı + kısıtlı AT (CTU-13). |
| Simonetto vd. 2022 (IJCAI) | Daraltıyor | Kısıtlı PGD'nin başarısızlığı, kısıtlı adversarial retraining (CTU-13). |
| Sheatsley vd. 2022 (JCS) | Daraltıyor | UNSW-NB15'te kısıtlı saldırı, L0 ölçümü. Ters bulgu: kısıtlar başarıyı düşürmüyor. |
| Debicha vd. 2023 (C&S) | Daraltıyor | Türetilmiş özellikleri yeniden hesaplayan `Proj()` onarımı. |
| Dyrmishi vd. 2023 (S&P, tabloda var) | Daraltıyor | Gerçekçi vs gerçek dışı örneklerle AT. |
| HAD 2026, Brockmann 2025 | Hafif daraltıyor (yalnız özet) | Değiştirilebilir özellik alt kümesi. |

**Yeniden ifade önerisi:** "UNSW-NB15'te kısıtlı ve kısıtsız saldırılar (Sheatsley vd., 2022; Alhussien vd., 2024) ve kısıtlı adversarial eğitim (Chernikova & Oprea, 2022; Simonetto vd., 2022; Alhussien vd., 2024) daha önce incelenmiştir. Ancak incelenen çalışmalarda kısıtlar tek bir paket olarak ele alınmış; **yalnız değiştirilebilirlik/yön kısıtının (K1) ve veride doğrulanmış özellikler arası tutarlılığın (K2) etkisi aynı model üzerinde ayrı seviyeler olarak**, saldırı başarısının yanı sıra **değiştirilen özellik sayısı (L0) ve orijinal birimlerdeki değişiklik büyüklüğüyle** birlikte karşılaştırılmamış ve adversarial eğitim bu üç seviyede, saldırılar savunmalı modele karşı yeniden üretilerek kıyaslanmamıştır." Ayrıca "ilk kez" gibi kesin ifadelerden kaçınılmalı, "incelenen çalışmalarda" kaydı korunmalı.

### E2. Tabloya eklenmesi önerilen makaleler (en fazla 8; 2025–2026 SCIE adayları önde)
1. **Alhussien vd. 2024, IEEE TNSM** — en yakın çalışma (2024, ama zorunlu).
2. **Li, Qiao, Lee 2025, Future Internet** — UNSW-NB15, kısıtsız FGSM, ε 0,01–0,2 (Grup 1). (yalnız özet okundu)
3. **Nikolskaya & Rybolovlev 2026, Programming and Computer Software** — kısıtlı saldırının açık soru olduğu (yalnız özet).
4. **Zhang vd. 2025, IEEE TDSC (ETA)** — trafik uzayı kısıtları, aktarılabilirlik (ek deney).
5. **He vd. 2026, ESWA (TabAttackBench)** — L0/sparsity ölçütünün dayanağı.
6. **Ennaji vd. 2025, IEEE Access** — mevcut "Ennaji arXiv" satırının dergi sürümü (yeni satır değil, düzeltme).
7. **Chernikova & Oprea 2022, ACM TOPS (FENCE)** — B bölümüne, yöntemsel öncül.
8. **Sheatsley vd. 2022, JCS** — B bölümüne, UNSW-NB15'te ters bulgu.
(Simonetto 2022 IJCAI, Debicha 2023 ve Han 2021 metinde atıf olarak kalabilir; tablo yeri sınırlıysa Debicha 9. sırada.)

**Mevcut tabloda düzeltilmesi gerekenler:** Grini → DCOSS-IoT 2025 bildirisi, veri seti NSL-KDD. Ennaji → IEEE Access 2025. "En yakın çalışma" etiketi ElShehaby'den Alhussien'e. %80,3'ün atfı Grini'ye (Hasan'dan doğrulanana kadar).

### E3. Okunamayanlar
- **Teuffenbach vd. 2020:** HAL bot doğrulaması, Springer giriş, Lancaster'da tam metin yok → yalnız özetin özeti.
- **Hasan vd. 2026 (IoT) tam metni:** CSU PDF'i Cloudflare doğrulaması, ScienceDirect'e Chrome izni yok → %80,3'ün kaynağı doğrulanamadı.
- **Catillo vd. 2025 (LNCS):** kapalı, özet bulunamadı.
- **Yalnız özet:** Electronics 2025 ve Future Internet 2025 (MDPI 403), HAD (TIFS), Nikolskaya, LCN bildirileri (Brockmann, Hasan).
- Han 2021 PDF'inde bütçe simgeleri (λ?) metne geçmedi.


---

## F. Açık veritabanı taraması (OpenAlex, 2026-11-12) — ek makaleler

Künyeler `dogrula.py doi` ile Crossref/OpenAlex'ten doğrulandı. Okuma yolları: Itzhakev için arXiv:2412.07326v3 HTML (dergi sürümü değil; fark olabilir, DOĞRULANACAK; metnin 232.876 karakterinin ilk 200.000'i okundu, sonu Ek C'nin ortası, okunmadı); Nowroozi için yazar kabul edilmiş el yazması (AAM, Greenwich GALA, CC BY; yayıncı sürümü değil) `pdftotext` ile; Alatawi için IEEE Xplore sayfası (yalnız özet; gövde metni sayfada JS ile yükleniyor, alınamadı); Sharma & Chen için OpenAlex özet kaydı (MDPI sitesi 403, Chrome'da alan adı izni yok). Alıntılar ≤15 kelime. SCIE durumu belirlenmedi; MJL'de kontrol edilecek.

**Ana soru (dört makale için ortak cevap):** Hiçbiri aynı model üzerinde değiştirilebilirlik kısıtı ile özellikler arası tutarlılığı AYRI seviyeler (K1 / K2) olarak karşılaştırmıyor; hiçbiri kısıtsız ve kısıtlı adversarial eğitimi kıyaslamıyor. Bu, Itzhakev (tam metnin okunan kısmı) ve Nowroozi (AAM tam metin) için metinden doğrulandı. Alatawi için yalnız özetten (derleme olduğu için zaten kendi deneyi yok); Sharma & Chen için yalnız özet kaydından, "yalnız özet" ihtiyatıyla.

### F1. Alatawi 2026 — IEEE Access — YALNIZ ÖZET (derleme)
**Künye (TÜBİTAK):** Alatawi, H. A. 2026. "Adversarial Evasion in Machine-Learning-Based Network Intrusion Detection: A Systematic Review, Threat Modeling, and Research Roadmap", IEEE Access, 14, 122143-122176. DOI: 10.1109/access.2026.3720554
**İndeks:** Dergi (IEEE Access, açık erişim, CC) — MJL'de kontrol edilecek. Yayın tarihi (IEEE Xplore): 04 Ağustos 2026.

| Sütun | İçerik |
|---|---|
| Okuma düzeyi | Yalnız özet (IEEE Xplore sayfası; bölüm başlıkları I–V listede görünüyor ama gövde metni alınamadı). |
| Veri seti | Deney yok; derleme: "186 studies published between 2018 and 2026" (Özet). |
| Yöntem | Kitchenham temelli sistematik derleme; yaşam döngüsü farkındalıklı NIDS tehdit modeli; üretim / dayanıklılık değerlendirmesi / savunma olmak üzere üç alan; "perturbation-realism taxonomy" (Özet). |
| Temel sonuçlar | "much reported evasion success reflects diagnostic feature-space sensitivity rather than executable, deployable adversarial risk" (Özet). Savunmalar için: "many defenses demonstrate component-level robustness rather than system-level resilience" (Özet). Gerçekçilik sınıflaması özet düzeyinde: "ranging from feature-level manipulation to executable packet-level attacks". |
| Sınırlılık | Gövde okunamadığı için hangi çalışmaların kısıt seviyesi karşılaştırması yaptığı bilinmiyor. Derleme olduğu için kendi deneyi yok. |
| Bizimle ilişkisi | Tehdit modeli ve "özellik uzayı başarısı dağıtılabilir risk değildir" çerçevesi bizim sınırlılık paragrafımızı ve tehdit modeli gerekçemizi destekliyor; atıf için uygun. Özetteki "protocol semantics, feature dependencies" ifadesi tutarlılığın NIDS'e özgü bir sorun olarak kabul edildiğini gösteriyor. Gerçekçilik taksonomisinin sınıf adları gövdeden okunmadı; K0/K1/K2'yi bu taksonomiye eşlemek DOĞRULANACAK. |
| Boşluk iddiasıyla ilişkisi | **Destekliyor (dolaylı, yalnız özet).** Özet "gerçekçi değerlendirme"nin eksik olduğunu söylüyor; bizim iddiamızı doğrudan çürüten bir ifade yok. Ancak 186 çalışmalık taramada bizim tasarımı yapan bir çalışma olup olmadığı özetten bilinemez. Gövde okunmadan "hiçbiri yapmıyor" gerekçesi olarak kullanılmamalı. |

### F2. Itzhakev, Giloni, Elovici, Shabtai 2026 — Applied Soft Computing — TAM, kısmen (arXiv:2412.07326v3)
**Künye (TÜBİTAK):** Itzhakev, Y., Giloni, A., Elovici, Y., Shabtai, A. 2026. "Addressing key challenges of adversarial attacks and defenses in the tabular domain: A methodological framework for coherence and consistency", Applied Soft Computing, 186, 113998. DOI: 10.1016/j.asoc.2025.113998
**İndeks:** Dergi (Elsevier) — MJL'de kontrol edilecek. Crossref yılı 2026; arXiv ilk sürümü Aralık 2024.

| Sütun | İçerik |
|---|---|
| Okuma düzeyi | TAM, kısmen: arXiv v3 HTML, Bölüm 1–7 ve Ek C'nin ortasına kadar. Dergi sürümü okunmadı (Elsevier yönlendirmesi içerik vermedi). |
| Veri seti | NIDS DEĞİL. Hate (Twitter, 4.971 kayıt), ICU (ölüm tahmini), VideoTQ (özel veri) (§4.1). ICU'da "45 of which are mutable" (§4.1). |
| Yöntem | Hedef modeller dört ağaç tabanlı model: XGBoost, GB, LightGBM, RF (§4.3). Saldırılar: sorgu tabanlı (Boundary, HopSkipJump; geçerlilik ve düzenlenebilirlik kısıtlarıyla) ve aktarım tabanlı (sinir vekil + beş özellik seçimi, §4.4). Bağımlı özellikler: "for each dependent feature, we train a regression model on the benign samples" (§3.2). Kalite ölçütleri: CSAD (sınıfa özgü anomali tespiti) ve SHAP tabanlı tutarsızlık. |
| Temel sonuçlar | Boundary başarısı Hate'te %100, ICU'da %98,6–99,9 (Tablo 3). Hate'te L0: aktarım saldırıları yaklaşık 7, sorgu saldırıları yaklaşık 103 özelliği değiştiriyor (§5.2). CSAD, VideoTQ RF için %66,6 ve %87,6, standart yaklaşım %0 (§5.5). |
| Sınırlılık | Bağımlılık yalnız ICU'da var: "only the ICU dataset contains dependent features." (§4.5); dört özellik ayarlanmış. Bağımlı özellik adımı için ablasyon yok. Kısıtlı–kısıtsız saldırı karşılaştırması yok. Adversarial training deneyi yok; yalnız tartışmada geçiyor: "when defenders rely on query-based attacks as part of defense strategies (e.g., adversarial training)" (§6). Ağaç tabanlı modeller, gradyan saldırısı (PGD) yok. |
| Bizimle ilişkisi | Tutarlılığı (bağımlı özellikleri regresyonla yeniden tahmin) tabular saldırıya katmak Debicha/FENCE hattına bir örnek daha; yöntemleri öğrenilmiş bağımlılık, bizimki veride doğrulanmış kurallar. "Başarı ile örnek tutarlılığı arasında denge" mesajı K1/K2 bulgumuza yakın: "Designing adversarial attacks for tabular data thus requires balancing sample coherence and the attack success rate." (§7). |
| Boşluk iddiasıyla ilişkisi | **Dokunmuyor / hafif destekliyor.** NIDS ve UNSW-NB15 yok, K1/K2 ayrımı yok, AT yok. Hakem "tabular alanda tutarlılık yeni değil" derse ek örnek olarak kullanılabilir; iddiamızı çürütmez. |

### F3. Sharma & Chen 2024 — Electronics — YALNIZ ÖZET (OpenAlex)
**Künye (TÜBİTAK):** Sharma, S., Chen, Z. 2024. "A Systematic Study of Adversarial Attacks Against Network Intrusion Detection Systems", Electronics, 13 (24), 5030. DOI: 10.3390/electronics13245030
**İndeks:** Dergi (MDPI, açık erişim) — MJL'de kontrol edilecek. OpenAlex atıf sayısı: 40.

| Sütun | İçerik |
|---|---|
| Okuma düzeyi | Yalnız özet. mdpi.com 403 verdi; Chrome'da alan adı izni yok; Purdue tez sayfası ve Bohrium engelledi. OpenAlex özet kaydı ve arama sonucu özeti kullanıldı (birebir alıntı alınamadı; özetten aktarma). |
| Veri seti | NSL-KDD (UNSW-NB15 değil). Dokuz NIDS modeli, beyaz ve kara kutu. |
| Yöntem (özete göre) | Görüntü alanından uyarlanan saldırılar: PGD, aktarım, ZOO, Boundary, HopSkipJump. Modeller arasında LR, MLP, KNN, Label Spreading ve ağaç tabanlılar var. |
| Temel sonuçlar (özete göre) | Sekiz modelde saldırı başarısı %86'nın üzerinde; LR ve MLP tüm saldırılara açık; örnek tabanlı modeller (KNN, LS) daha dirençli. Arama özetinde PGD'nin LR ve MLP'yi 0,18 bütçesiyle yenebildiği yazıyor (arama özeti, MDPI'den doğrulanmadı, DOĞRULANACAK). |
| Sınırlılık | Özetten: görüntü alanından uyarlanmış, kısıtsız saldırılar. Kısıt, tutarlılık veya adversarial training özette geçmiyor; gövde okunmadığı için kesin söylenemez. |
| Bizimle ilişkisi | K0 tipi NIDS saldırılarında yüksek başarı için ek kaynak. UNSW-NB15 değil, NSL-KDD. |
| Boşluk iddiasıyla ilişkisi | **Dokunmuyor (yalnız özet).** Tabloya eklenmesi gerekmiyor; en fazla "kısıtsız saldırılarda yüksek başarı yaygın" cümlesine ek atıf. |

### F4. Nowroozi, Mohammadi, Rahdari, Taheri, Conti 2025 — IEEE TNSM — TAM (yazar kabul edilmiş el yazması)
**Künye (TÜBİTAK):** Nowroozi, E., Mohammadi, M., Rahdari, A., Taheri, R., Conti, M. 2025. "A Random Deep Feature Selection Approach to Mitigate Transferable Adversarial Attacks", IEEE Transactions on Network and Service Management, 22 (6), 5301-5310. DOI: 10.1109/tnsm.2025.3594253
**İndeks:** Dergi (IEEE) — MJL'de kontrol edilecek. Okunan sürüm AAM (sayfa üstbilgisi: "author's version which has not been fully edited"); yayıncı sürümüyle fark olabilir.

| Sütun | İçerik |
|---|---|
| Okuma düzeyi | TAM (AAM, Greenwich GALA, CC BY). |
| Veri seti | UNSW-NB15, dengeli alt küme; "447,266 training, 127,786 validation, and 63,890 test samples" (§IV-A). Metinde 42 özellik tutuldu deniyor, ama §IV-B'de proto ve state çıkarıldığı ve dur, spkts, dpkts, sbytes, dbytes, sjit, djit, sinpkt, dinpkt, tcprtt gibi alanların anıldığı görülüyor; modelde gerçekte hangi özelliklerin olduğu tutarsız, DOĞRULANACAK. |
| Yöntem | Kaynak ağ CNN (özellikler 6×7 matrise dizilip 64×64'e yeniden boyutlandırılıyor); hedef ağ: CNN düzleştirme katmanından rastgele özellik alan SVM (RDFS savunması). Saldırılar Foolbox ile: DeepFool, BIM, FGSM, I-FGSM, L-BFGS, C&W, JSMA, PGD (Tablo II); etiket çevirme zehirlemesi. 500 kötü amaçlı test örneği (§IV-D). |
| Kısıt | Kısıt mekanizması yok; yalnız özellik seçimi: "Proto (protocol type) and state (connection state) were also removed" (§IV-B). Aynı bölümde: "not allowing changes to be made to the functional or highly correlated attributes". Bunun kodda nasıl uygulandığı gösterilmiyor; Tablo II parametreleri tek bir Foolbox kurgusu gibi okunuyor (çıkarım, DOĞRULANACAK). |
| Temel sonuçlar | Özet: "over 80% against label-flipping poisoning and over 60% against all major types of exploratory attacks". Aktarım senaryosunda "70% to 90% (without RDFS) to 25-45% (with RDFS)" (§IV-D). CNN test doğruluğu "95.86%" (§IV-A). |
| Sınırlılık | Savunma özellik rastgeleleştirme (SVM). Adversarial training yalnız ilgili çalışmalar bölümünde "expensive" diye geçiyor (§III), uygulanmamış. Kısıtlı–kısıtsız saldırı karşılaştırması, tutarlılık kuralları ve L0 yok (yalnız Max dist ve L1 dist, Tablo II). Özelliklerin görüntü gibi dizilmesi NIDS özellik semantiğiyle uyumsuz. |
| Bizimle ilişkisi | Aynı veri seti ve aktarılabilirlik teması (bizim ek MLP→RF deneyimiz). Savunmada alternatif bir çizgi. |
| Boşluk iddiasıyla ilişkisi | **Dokunmuyor.** UNSW-NB15'te yapılmış ama kısıt seviyesi karşılaştırması ve kısıtlı/kısıtsız adversarial training karşılaştırması yok. |

### F5. Özet değerlendirme
- **Boşluk iddiası:** Dört makale de iddiayı çürütmüyor ve daraltmıyor. Alhussien 2024 hâlâ en yakın çalışma (B5). Itzhakev, tabular alanda tutarlılık fikrinin NIDS dışı bir örneği.
- **Tabloya ekleme önerisi:** Nowroozi 2025 (UNSW-NB15 + aktarılabilirlik) ve Alatawi 2026 (tehdit modeli çerçevesi; yalnız özet okundu) eklenmeye değer. Itzhakev 2026 isteğe bağlı. Sharma & Chen 2024'e gerek yok.
- **Okunamayanlar:** Alatawi gövdesi, Sharma & Chen gövdesi, Itzhakev dergi sürümü ve arXiv metninin son ~33.000 karakteri.
