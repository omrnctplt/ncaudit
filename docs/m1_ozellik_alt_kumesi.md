# UNSW-NB15: 49 sütunlu ham sürüm ile 42 özellikli resmî bölüm arasındaki ilişki

## Kısa yanıt

UNSW-NB15'in ham kayıtlarındaki 49 sütunun 47'si özellik, 2'si etikettir (`attack_cat`, `Label`). Veri setinin
yazarlarının yayımladığı resmî eğitim/test bölümünde ise 42 özellik, 2 etiket ve bir satır numarası (`id`) vardır.
Aradaki fark şöyle oluşur:

**47 ham özellik − 6 tanımlayıcı/zaman sütunu + 1 türetilmiş özellik (`rate`) = 42 özellik.**

Bu çalışmada resmî bölümün 42 özelliği değiştirilmeden kullanılmıştır. Hiçbir özellik tarafımızca çıkarılmamış ya da eklenmemiştir.

## Sütun sütun eşleştirme

| Durum | Sütunlar | Sayı |
|---|---|---|
| Aynı adla korunan | proto, state, dur, sbytes, dbytes, sttl, dttl, sloss, dloss, service, swin, dwin, stcpb, dtcpb, trans_depth, tcprtt, synack, ackdat, is_sm_ips_ports, ct_state_ttl, ct_flw_http_mthd, is_ftp_login, ct_ftp_cmd, ct_srv_src, ct_srv_dst, ct_dst_ltm, ct_src_ltm, ct_src_dport_ltm, ct_dst_sport_ltm, ct_dst_src_ltm | 30 |
| Yalnız büyük/küçük harfi değişen | Sload→sload, Dload→dload, Spkts→spkts, Dpkts→dpkts, Sjit→sjit, Djit→djit | 6 |
| Yeniden adlandırılan | smeansz→smean, dmeansz→dmean, res_bdy_len→response_body_len, Sintpkt→sinpkt, Dintpkt→dinpkt | 5 |
| Resmî bölümde bulunmayan | srcip, sport, dstip, dsport (adres ve portlar), Stime, Ltime (başlangıç ve bitiş zaman damgaları) | 6 |
| Ham sürümde bulunmayan | rate (türetilmiş özellik), id (satır numarası) | 2 |
| Etiketler | attack_cat, Label→label | 2 |

Böylece 30 + 6 + 5 = 41 özellik ham sürümden gelir; `rate` ile birlikte 42 olur.

## Değerlerin de aynı olduğunun doğrulanması

Adların eşleşmesi tek başına aynı tanımın kullanıldığını göstermez. Bu nedenle resmî bölümün satırları ham kayıtlarla
satır düzeyinde eşleştirilmiştir. Eşleştirmede TCP başlangıç sıra numaraları (`stcpb`, `dtcpb`) ile protokol, durum,
paket ve bayt sayıları ve TTL değerleri anahtar olarak kullanılmıştır. Yalnızca anahtarı her iki tarafta da tek olan
satırlar karşılaştırılmıştır.

- **Eğitim bölümü:** Anahtarı tek olan 71.924 TCP satırının 71.881'i (%99,94) ham kayıtlarda bulunmuştur. Bu satırlar ham kayıtların 2., 3. ve 4. dosyalarından gelmektedir.
- **Test bölümü:** Anahtarı tek olan 37.313 TCP satırının 37.295'i (%99,95) bulunmuştur. Bu satırlar dört ham dosyanın hepsinden gelmektedir.
- **Ortak sütunlar:** Eşleşen satırlarda her iki bölümde de ortak 41 özelliğin ve etiketlerin değerleri **birebir aynıdır**. Bunun iki istisnası vardır:
  1. **Boş hücreler sıfırla doldurulmuş.** Ham kayıtların 2.–4. dosyalarında `ct_flw_http_mthd`, `is_ftp_login` ve `ct_ftp_cmd` sütunlarında çok sayıda boş hücre vardır (örneğin 3. dosyada `is_ftp_login` için 700.001 satırın 689.429'u). Resmî bölümde bu hücrelerin tamamı 0 olarak yer alır. Boş hücreler 0 kabul edildiğinde bu üç sütun da %100 eşleşir.
  2. **Bir saldırı kategorisinin adı değişmiş.** Ham sürümdeki `Backdoors` kategorisi resmî bölümde `Backdoor` olarak yazılmıştır.
- **`rate`:** Ham sürümde bulunmayan `rate`, eşleşen satırların ham değerlerinden (spkts + dpkts − 1) / dur formülüyle hesaplanabilmektedir. Göreli sapması %1'in altında kalan satırların oranı eğitimde %100, testte %99,995'tir. Formül "−1" terimi olmadan yazıldığında bu oran %11–17'ye düşer. Yani `rate`, akıştaki paketler arası aralık sayısının süreye oranıdır ve diğer özelliklerden türetilmiştir.

## Çıkarılan sütunlar hakkında değerlendirme

Sütunları çıkarma kararı veri setinin yazarlarına aittir. Bu çalışma, başka çalışmalarla karşılaştırılabilirliği korumak
için resmî bölümü olduğu gibi kullanmaktadır. Çıkarılan sütunların modelde yer almamasının bizim açımızdan anlamı şöyledir:

- **Adres ve port sütunları** (srcip, sport, dstip, dsport) kayıtların toplandığı test ağına özgü tanımlayıcılardır. Modelde bulunsalardı, model saldırının davranışını değil kaynağını ezberleyebilirdi.
- **Zaman damgaları** (Stime, Ltime) kaydın ne zaman oluştuğunu gösterir. Saldırıların belirli zaman aralıklarında üretildiği bir veri setinde benzer bir ezber riski taşırlar.
- Ayrıca bu sütunlar akışın kendisini değil bağlamını tanımlar. Bu nedenle özellik uzayında yürütülen kısıtlı saldırı analizinin kapsamı dışında kalırlar.

## Notlar ve sınırlılıklar

- Değer düzeyindeki doğrulama, sıra numaraları sıfırdan farklı olan TCP satırlarıyla yapılabilmiştir. Bu satırlar resmî eğitim bölümünün yaklaşık %41'ini, test bölümünün yaklaşık %45'ini oluşturur. TCP dışı satırlar için tek anahtar kurulamadığından aynı karşılaştırma yapılamamıştır. Ancak bu satırlar aynı sütunları aynı biçimde taşımaktadır.
- `is_ftp_login`, belgede ikili (0/1) olarak tanımlanmasına karşın resmî bölümde 2 ve 4 değerlerini de alır. Aynı değerler ham kayıtların 2.–4. dosyalarında da bulunmaktadır (2 değeri 30 satırda, 4 değeri 156 satırda). Bu durum resmî bölümün hazırlanmasından değil, ham kayıtların kendisinden kaynaklanmaktadır. Ayrıca her iki sürümde de `is_ftp_login` ile `ct_ftp_cmd` neredeyse tüm satırlarda aynı değeri taşır.
- Özellik tanım dosyasında `ct_*` sayaçları "son zamana (26)" göre tanımlanmıştır. 26 numaralı sütun ise `res_bdy_len`'dir. Kastedilen sütun büyük olasılıkla 30 numaralı `Ltime`'dır. Bu, tanım dosyasındaki bir numaralandırma hatasıdır.
