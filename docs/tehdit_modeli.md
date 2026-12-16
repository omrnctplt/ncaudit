# Tehdit Modeli — v1.2

> UNSW-NB15 veri setinin 42 girdi özelliğinin gerçekçi bir saldırganın yetenekleri açısından sınıflandırılması ve kısıt seviyelerinin (K0, K1, K2) tanımı. Veri gözlemleri kopyaları silinmiş eğitim kümesinden (107.868 satır, orijinal birimler) alınmıştır.
>
> **v1.1 (pilot sonrası eklenen kural):** K2'ye paket boyutu sınırı eklenmiştir: 24 ≤ sbytes/spkts ≤ 1504 bayt (eğitim verisindeki en küçük ve en büyük ortalama paket boyu; üst sınır Ethernet MTU'suna karşılık gelir). Onarım yalnızca artırarak yapılır: paket eklenirse her pakete en az 24 bayt eklenir, bayt eklenirse yeterli sayıda paket eklenir. Gerekçe: Apruzzese vd. (2022), *"the feature values of the perturbed samples do not result in impossible numbers"* (Bölüm 5). Bu kural olmadan pilotta K2 örneklerinin %26'sı fiziksel olarak imkânsız paket boyları üretmiştir.
>
> **v1.2 (kontrol deneyi sonrası eklenen kurallar):**
> - **Göreli bütçe (β):** Sadece artırılabilir temel büyüklükler (`dur`, `spkts`, `sbytes`, `sjit`, `ackdat`; K1'de ayrıca `tcprtt`) orijinal değerlerinin en fazla β katına çıkabilir. Gerekçe: MinMax ölçeklemede ε, özelliğin veri setindeki aralığının bir kesridir; ε = 0,05 toplam kaynak bayt için yaklaşık 718 KB ek veri demektir, oysa saldırı akışlarının ortanca büyüklüğü 854 bayttır. Göreli bütçe, saldırganın ek yükünü orijinal akışa göre sınırlar (Han vd., 2021 ile uyumlu). Ana sonuçlar β = 2 için; β = 1,5 ve β = 5 birlikte, yalnızca ε ile sınırlı durum referans olarak verilir.
> - **Bütçe onarımdan sonra da geçerlidir:** Paket ve bayt sayıları bütçeyi aşmayacak şekilde aşağı yuvarlanır; paket boyutu sınırı ek paket yerine dolgu azaltılarak sağlanır.
> - **Sıfır kuralı:** Orijinal değeri sıfır olan temel büyüklük her β'da sıfır kalır (boş bir alanı doldurmak akışı yeniden tasarlamak demektir).
> - **TCP kuralı:** `ackdat` ve `tcprtt` TCP el sıkışmasına bağlıdır; TCP olmayan akışlarda tanımsız olduğu için bu akışlarda değiştirilmez (Eddy, 2022, RFC 9293).

## 1. Saldırgan varsayımları

1. **Konum:** Saldırgan izlenen ağda bir veya daha fazla cihazı ele geçirmiş ve kendi gönderdiği zararlı trafiği kontrol ediyor. Apruzzese vd. bunu "tipik" senaryo olarak tanımlıyor: *"an attacker that has already established a foothold into one (or more) device of the monitored network perimeter"* (Apruzzese vd., Bölüm 4).
2. **Kontrol edemedikleri:** Hedef sunucunun cevabı, ağın geri kalanındaki trafik, NIDS'in kendisi ve özellik çıkarma bileşeni.
3. **İşlevsellik:** Değişiklikler saldırının zararlı işlevini bozmamalı: *"it is necessary to ensure that the perturbations maintain the malicious logic of the original sample"* (Apruzzese vd., Bölüm 5). Bu nedenle saldırının zorunlu bayt ve paketleri silinemez, sadece eklenebilir.
4. **Bilgi düzeyi:** Gradyan tabanlı FGSM/PGD için **beyaz kutu** (white-box) varsayımı kullanılıyor. Apruzzese vd. bunun gerçekte olası olmadığını belirtiyor: *"it is unlikely that an adversary may get power on the internal configuration of the ML model"* (Bölüm 4.2). Bu nedenle sonuçlarımız gerçekçi saldırganın başarısı için bir **üst sınır** olarak yorumlanmalı. Sınırlılıklar bölümünde belirtilecek.
5. **Uzay:** Pertürbasyon özellik uzayında yapılıyor (feature space), gerçek paket üretilmiyor (problem space değil). Kaynak, özellik uzayında ek kontrol gerektiğini söylüyor: *"when simulating attacks at the feature-space it is also needed to check that all inter-dependencies between features are maintained, and that the feature values of the perturbed samples do not result in impossible numbers"* (Bölüm 5). K2 seviyesinin gerekçesi bu. **Özellik uzayında geçerli bir örnek, gerçek trafikte mutlaka üretilebilir değildir:** örneğin paket boyutu üst sınırı fiziksel bir sınırdır, protokole özgü olağan paket boylarını ve TCP'de ek veri paketlerinin karşı tarafta doğuracağı onay paketlerini kapsamaz. Sunucu tarafı özellikleri sabit kabul edildiği için bu etki büyük bütçelerde artar.

## 2. Sınıflar

- **D (değiştirilemez):** Saldırgan kontrol edemez.
- **A (sadece artırılabilir):** Dolgu, ek paket ya da gecikmeyle artırılabilir, ama zorunlu içerik silinemeyeceği için azaltılamaz.
- **S (iki yönde değiştirilebilir):** Saldırganın hamleleriyle hem artabilir hem azalabilir.
- **K2 rolü:** **T** = temel (doğrudan pertürbe edilir), **R** = türetilmiş (onarımla hesaplanır, doğrudan değiştirilmez), **Y** = yan etki (sunucu tarafı ama `dur` değişince formül gereği değişir), **D** = sabit.

## 3. Özellik tablosu (42 özellik)

Resmi tanımlar veri setinin özellik açıklama dosyasından (NUSW-NB15_features) kısaltılarak alınmıştır. Tartışmalı özelliklerin değerlendirmesi Bölüm 4'tedir.

| # | Özellik | Resmi tanım (kısa) | Taraf | K1 | K2 | Gerekçe |
|---|---|---|---|---|---|---|
| 1 | dur | Kaydın toplam süresi | kaynak/akış | **A** | T | Gecikme eklenebilir. Süreyi kısaltmak saldırı adımlarını atlamak demek. Apruzzese örneği: "adding some communication delays". |
| 2 | proto | İşlem protokolü | — | **D** | D | Protokol değişirse saldırı işlevi değişir (one-hot). |
| 3 | service | Servis (http, dns…) | — | **D** | D | Saldırı belirli bir servisi hedefliyor (one-hot). |
| 4 | state | Bağlantı durumu ve protokolü | — | **D** | D | Bağlantının sonucunu iki taraf birlikte belirler (one-hot). |
| 5 | spkts | Kaynak → hedef paket sayısı | kaynak | **A** | T | Ek (dolgu) paket gönderilebilir, zorunlu paketler silinemez. |
| 6 | dpkts | Hedef → kaynak paket sayısı | hedef | **D** | D | Sunucunun cevabı. |
| 7 | sbytes | Kaynak → hedef bayt | kaynak | **A** | T | Dolgu (padding) eklenebilir, zorunlu baytlar silinemez. |
| 8 | dbytes | Hedef → kaynak bayt | hedef | **D** | D | Sunucunun cevabı. |
| 9 | rate | (resmi tanımı yok) | akış | **S** | R | Veriden bulunan formül: (spkts+dpkts−1)/dur (%99,93). Paket artarsa yükselir, süre artarsa düşer. |
| 10 | sttl | Kaynak → hedef TTL | kaynak | **D** | D | Ana deneyde sabit, duyarlılık analizinde serbest (bkz. 4.1). |
| 11 | dttl | Hedef → kaynak TTL | hedef | **D** | D | Sunucunun işletim sistemi ve yolu belirler. |
| 12 | sload | Kaynak bit/saniye | kaynak | **S** | R | ≈ sbytes×8/dur (zayıf ilişki). Bayt artarsa yükselir, süre artarsa düşer. |
| 13 | dload | Hedef bit/saniye | hedef | **D** | **Y** | Sunucu tarafı, ama dur'a bağlı. K2'de dur değişince oranla güncellenir. |
| 14 | sloss | Kaynak yeniden iletim/kayıp paket | kaynak | **D** | D | Yeniden iletim spkts ve sbytes'ı da değiştirir; kapsam dışı (bkz. 4.4). |
| 15 | dloss | Hedef yeniden iletim/kayıp | hedef | **D** | D | Sunucu tarafı. |
| 16 | sinpkt | Kaynak paketler arası süre (ms) | kaynak | **S** | R | ≈ 1000×dur/(spkts−1). Gecikme eklenirse artar, ek paket gönderilirse azalır. |
| 17 | dinpkt | Hedef paketler arası süre (ms) | hedef | **D** | **Y** | Sunucu tarafı, ama dur'a bağlı (oranla güncellenir). |
| 18 | sjit | Kaynak jitter (ms) | kaynak | **A** | T | Gönderim zamanlaması düzensizleştirilebilir (bkz. 4.5). |
| 19 | djit | Hedef jitter (ms) | hedef | **D** | D | Sunucu ve ağ belirler. |
| 20 | swin | Kaynak TCP pencere değeri | kaynak | **D** | D | Protokol (TCP/değil) ile iç içe (bkz. 4.3). |
| 21 | stcpb | Kaynak TCP başlangıç sıra no. | kaynak | **D** | D | Rastgele başlangıç sıra numarası; anlamlı bir saldırı yüzeyi değil (bkz. 4.3). |
| 22 | dtcpb | Hedef TCP başlangıç sıra no. | hedef | **D** | D | Sunucu belirler. |
| 23 | dwin | Hedef TCP pencere değeri | hedef | **D** | D | Sunucu belirler. |
| 24 | tcprtt | TCP kurulum RTT = synack + ackdat | akış | **A** | R | Veride `tcprtt = synack + ackdat` (%100). ackdat artabildiği için tcprtt de artabilir. |
| 25 | synack | SYN → SYN_ACK süresi | hedef | **D** | D | Sunucunun cevap süresi. |
| 26 | ackdat | SYN_ACK → ACK süresi | kaynak | **A** | T | Saldırgan ACK'ini geciktirebilir (bkz. 4.5). |
| 27 | smean | Kaynak ortalama paket boyu | kaynak | **S** | R | = floor(sbytes/spkts+0,5) (%100). Dolguyla artar, küçük ek paketlerle azalır. |
| 28 | dmean | Hedef ortalama paket boyu | hedef | **D** | D | dbytes ve dpkts sabit olduğu için değişmez. |
| 29 | trans_depth | HTTP istek/cevap derinliği | kaynak/akış | **D** | D | Ek HTTP istekleri gerektirir, protokol anlamını değiştirir (bkz. 4.4). |
| 30 | response_body_len | Sunucunun HTTP içerik boyu | hedef | **D** | D | Sunucunun cevabı. |
| 31 | ct_srv_src | Son 100 bağlantıda aynı servis + kaynak | pencere | **D** | D | Pencere sayacı; tek akış manipülasyonu varsayımı (bkz. 4.2). |
| 32 | ct_state_ttl | Durum ve TTL aralığına göre sayaç | türetilmiş | sttl'e bağlı | sttl'e bağlı | state ile sttl/dttl'den türetiliyor. sttl değiştirilemezse bu da değiştirilemez. |
| 33 | ct_dst_ltm | Son 100'de aynı hedef adres | pencere | **D** | D | Pencere sayacı; tek akış manipülasyonu varsayımı (bkz. 4.2). |
| 34 | ct_src_dport_ltm | Son 100'de aynı kaynak + hedef port | pencere | **D** | D | Pencere sayacı; tek akış manipülasyonu varsayımı (bkz. 4.2). |
| 35 | ct_dst_sport_ltm | Son 100'de aynı hedef + kaynak port | pencere | **D** | D | Pencere sayacı; tek akış manipülasyonu varsayımı (bkz. 4.2). |
| 36 | ct_dst_src_ltm | Son 100'de aynı kaynak + hedef | pencere | **D** | D | Pencere sayacı; tek akış manipülasyonu varsayımı (bkz. 4.2). |
| 37 | is_ftp_login | FTP oturumu kullanıcı/şifreyle açıldı mı | akış | **D** | D | Oturum anlamını değiştirir. Not: belgede ikili, veride 0–4 değerleri var (veri tuhaflığı). |
| 38 | ct_ftp_cmd | FTP oturumunda komutlu akış sayısı | akış | **D** | D | FTP saldırısının işlevine bağlı. |
| 39 | ct_flw_http_mthd | HTTP'de GET/POST'lu akış sayısı | akış | **D** | D | Ek HTTP istekleri gerektirir (bkz. 4.4). |
| 40 | ct_src_ltm | Son 100'de aynı kaynak adres | pencere | **D** | D | Pencere sayacı; tek akış manipülasyonu varsayımı (bkz. 4.2). |
| 41 | ct_srv_dst | Son 100'de aynı servis + hedef | pencere | **D** | D | Pencere sayacı; tek akış manipülasyonu varsayımı (bkz. 4.2). |
| 42 | is_sm_ips_ports | Kaynak/hedef IP ve port eşit mi | — | **D** | D | Adresleme bilgisi. Saldırılarda hiç 1 değil. |

## 4. Tartışmalı özellikler: değerlendirilen seçenekler ve gerekçe

### 4.1 `sttl` (en etkili karar)
- **Veri:** Normal trafikte sttl = 31 (%65), 254 (%27), 62 (%7). Saldırılarda 254 (%72) ya da 62 (%28); **hiç 31 yok.** sttl = 31 tek başına "kesin normal" anlamına gelmektedir. Bu büyük ihtimalle test ortamının topolojisinden kaynaklanan bir **veri seti artefaktıdır** (saldırı makineleri ile normal makineler farklı ağ konumundadır).
- **Teknik durum:** TTL'nin başlangıç değerini gönderen makine belirler, yani teknik olarak saldırgan kontrolündedir.
- **Değerlendirilen seçenekler:** (a) değiştirilemez; (b) iki yönde değiştirilebilir; (c) ana deneyde değiştirilemez, duyarlılık analizinde değiştirilebilir.
- **Seçilen: (c).** Model gerçek saldırı davranışı yerine topolojiyi öğrenmiş olabilir; saldırının bu artefaktı kullanması dayanıklılık ölçümünü bozar. Öte yandan teknik olarak mümkün olduğu için etkisi ayrıca raporlanır. Pilottaki "K1 + sttl serbest" senaryosu bu duyarlılık analizidir.

### 4.2 `ct_*` pencere sayaçları (7 özellik)
- Bu sayaçlar son 100 bağlantıdan hesaplanır. Saldırgan ek bağlantı açarak artırabilir, ancak başkalarının trafiğini kontrol edemez; ek bağlantılar da tespit sistemi tarafından ayrıca incelenir.
- **Değerlendirilen seçenekler:** (a) değiştirilemez (tek akış manipülasyonu); (b) sadece artırılabilir (en fazla 100).
- **Seçilen: (a)** ana deney için; (b) tam deneylerde duyarlılık analizi olarak incelenecektir. Böylece K1 yalnızca tek bir akışın kendi özelliklerini değiştirir.

### 4.3 TCP alanları `swin`, `stcpb`
- Veride swin neredeyse ikilidir: 255 (TCP) ya da 0 (TCP değil). stcpb rastgele bir başlangıç sıra numarasıdır (TCP olmayanlarda 0).
- **Seçilen: değiştirilemez.** swin protokolle iç içedir; stcpb rastgele olduğu için değiştirilebilir sayılması anlamsız bir saldırı yüzeyi açar.

### 4.4 `sloss`, `trans_depth`, `ct_flw_http_mthd`
- sloss: saldırgan bilerek yeniden iletim yapabilir, ancak bu spkts ve sbytes'ı da artırır (K2'de ek ilişki gerektirir). trans_depth ve ct_flw_http_mthd ek HTTP istekleri gerektirir ve protokol anlamını değiştirir.
- **Seçilen: değiştirilemez.** Kapsamı dar tutar; sınırlılık olarak raporlanır.

### 4.5 `sjit` ve `ackdat` (zamanlama)
- Saldırgan gönderim zamanlamasını düzensizleştirebilir (sjit artar) ve ACK'ini geciktirebilir (ackdat artar, tcprtt de onunla birlikte artar).
- **Seçilen: sadece artırılabilir.** Zamanlama saldırganın en doğal kontrol alanıdır ve Apruzzese vd. (2022)'nin "gecikme ekleme" örneğiyle uyumludur.

### 4.6 Türetilmiş özelliklerin K1'deki yönü
- `smean`, `sinpkt`, `sload` ve `rate` ilk taslakta "sadece artırılabilir" olarak düşünülmüştür. Formüller incelendiğinde bunların iki yönde de değişebildiği görülmüştür: küçük ek paketler smean'i, ek paketler sinpkt'yi düşürür.
- **Seçilen: K1'de iki yönde değiştirilebilir (S).** K2'de bu özellikler doğrudan değiştirilmez, onarımla yeniden hesaplanır.

## 5. Sonuç: kısıt seviyeleri

- **K0 (kısıtsız):** 195 girdi sütununun tamamı ε içinde değişebilir (literatürdeki ve referans çalışmadaki kurgu).
- **K1'de değiştirilebilen sütunlar (10):** dur, spkts, sbytes, sjit, ackdat, tcprtt (**A**); smean, sload, rate, sinpkt (**S**). Diğer 29 sayısal sütun ve 156 one-hot sütun sabittir.
- **K2'de doğrudan pertürbe edilen temel sütunlar (5):** dur, spkts, sbytes, sjit, ackdat (hepsi A).
  - Onarımla hesaplananlar: smean, sload, rate, sinpkt, tcprtt (= synack + ackdat).
  - Yan etki olarak değişenler: dload, dinpkt.
  - Ek kurallar: paket ve bayt sayıları tam sayı; 24 ≤ sbytes/spkts ≤ 1504 (v1.1); göreli bütçe β, sıfır kuralı, TCP dışı akışlarda `ackdat`/`tcprtt` sabit (v1.2).
- **Geçerlilik tanımları:** Bir örnek, yalnızca değiştirilebilir sütunları değiştirmiş, artırılabilirleri azaltmamış, one-hot kodlamayı korumuş ve [0,1] içinde kalmışsa **K1-geçerli** sayılır. K2'nin değiştirebildiği küme T (temel), R (türetilmiş) ve Y (yan etki) sütunlarıdır. Bir örnek yalnızca bu sütunları değiştirmiş, artırılabilirleri azaltmamış, one-hot kodlamayı korumuş, tamsayı kurallarını, doğrulanmış ilişkileri, paket boyutu sınırını ve göreli bütçeyi sağlıyorsa **K2-geçerli** sayılır. Yan etki sütunları (`dload`, `dinpkt`) K1'de sabittir, K2'de `dur` ile birlikte değişir; bu nedenle K2 örnekleri katı K1 tanımını her zaman sağlamaz, yani K2, K1'in alt kümesi değildir.
- **Duyarlılık analizi (tam deneylerde, İP3):** K1 + sttl serbest; ct_* sayaçları sadece artırılabilir (en fazla 100).

### 5.1 Literatürdeki yakın tehdit modelleriyle karşılaştırma

Alhussien vd. (2024) da UNSW-NB15'te protokol, durum ve servisi değiştirilemez kabul eder, `tcprtt` ile `synack + ackdat` ilişkisini bağımlılık kısıtı olarak kullanır ve değiştirilebilirlik, değer, bağımlılık ve dağılım kısıtlarını birlikte uygular. Bu belgedeki modelin farkları: (i) kısıtlar K1 (değiştirilebilirlik ve yön) ve K2 (buna ek olarak veride doğrulanmış tutarlılık, tamsayı ve paket boyutu kuralları) olarak iki ayrı seviyeye ayrılmıştır; iki seviye arasındaki fark bu ek kısıtların birlikte uygulanmasının etkisini gösterir, tutarlılığın tek başına etkisini değil; (ii) ilişkilerin veride ne kadar tuttuğu ölçülmüştür (Bölüm 3); (iii) kısıtlar saldırıdan sonra değil, PGD'nin her adımında onarımla uygulanır; (iv) saldırganın ek yükü göreli bütçeyle sınırlanır.

## 6. Kaynaklar (bu belge için)

- N. Alhussien, A. Aleroud, A. Melhem, S. Y. Khamaiseh, "Constraining Adversarial Attacks on Network Intrusion Detection Systems: Transferability and Defense Analysis," *IEEE Transactions on Network and Service Management*, 21(3):2751–2772, 2024, DOI 10.1109/TNSM.2024.3357316.
- W. Eddy (Ed.), "Transmission Control Protocol (TCP)," RFC 9293, IETF, 2022, DOI 10.17487/RFC9293.
- D. Han vd., "Evaluating and Improving Adversarial Robustness of Machine Learning-Based Network Intrusion Detectors," *IEEE Journal on Selected Areas in Communications*, 39(8):2632–2647, 2021, DOI 10.1109/JSAC.2021.3087242.

- G. Apruzzese, M. Andreolini, L. Ferretti, M. Marchetti, M. Colajanni, "Modeling Realistic Adversarial Attacks against Network Intrusion Detection Systems," *ACM Digital Threats: Research and Practice*, 3(3):1–19, 2022, DOI 10.1145/3469659. Alıntılar arXiv HTML sürümünden alınmıştır: https://arxiv.org/html/2106.09380
- N. Moustafa, J. Slay, "UNSW-NB15: A Comprehensive Data Set for Network Intrusion Detection Systems," MilCIS 2015, 1–6, DOI 10.1109/MilCIS.2015.7348942. Resmi özellik açıklamaları veri setiyle birlikte dağıtılan NUSW-NB15_features dosyasındadır.
