# Ön kayıtlı analiz planından sapmalar

Deneylere başlamadan önce bir analiz planı yazılmış ve sabitlenmiştir: birincil ölçü, 8 tek yönlü Wilcoxon testi, Holm düzeltmesi, etki büyüklükleri ve duyarlılık analizi. Aşağıdaki tabloda bu plandan her sapma ayrı bir satırda verilmiştir. Tablonun biçimi Willroth ve Atherton (2024) şablonunu izler: her sapmanın türü, nedeni, zamanlaması ve okura etkisi belirtilir. Sapmaların yanlılık riskini değerlendirmek için en önemli bilgi zamanlamadır: sonuçlar bilinmeden yapılan bir değişiklik, sonuçlar bilindikten sonra yapılandan daha az risk taşır (Lakens, 2024).

## Sapma tablosu

| No | Ön kayıttaki ifade | Sapma | Tür | Neden | Zamanlama | Okura etkisi |
|---|---|---|---|---|---|---|
| 1 | Saldırı ayarları (adım biçimi ve ceza katsayısı λ) yalnız eğitim verisiyle seçilir. | UNSW-NB15'te seçim örneklerinin %29'u, deneyin 1. bölme tohumunda test kümesine düşüyordu. Seçim, 10 tohumun hepsinde eğitim kümesinde kalan 308 saldırı örneğiyle yinelendi. Adım biçimi değişmedi; K_generic için λ 1'den 0'a indi. | Veri kullanımı | Gözden kaçırma | Deneyler başlamadan önce | Yok. Bütün deneyler düzeltilmiş seçimle koşuldu. |
| 2 | Saldırı (PGD) geçerli kaçışı arar. | Uygulamada arama, örnek seviyenin kısıtlarını sağlamasa bile ilk kaçışta duruyordu. Bu nedenle geçersiz bir kaçış, geçerli kaçış aramasını erken bitiriyordu. Durdurma koşulu "kaçtı ve seviyede geçerli" olarak düzeltildi, λ seçimi aynı önceden tanımlı yordamla yinelendi ve bütün deneyler yeniden koşuldu. | Ölçüm (uygulama hatası) | Gözden kaçırma | İlk tam sonuçlar bilindikten sonra. Düzeltme ve "yeni sonuçlar birincildir" taahhüdü yeniden koşudan önce yazıldı. | 8 testin 8'i iki sürümde de anlamlı. Etki büyüklükleri değişti; en büyük değişim: T1(CTU, MLP) HL 1,92 → 0,38. İki sürümün 8 testi Ek'te yan yana verilir. |
| 3 | Eğitimi başarısız sayılan tohumlar (doğrulama F1'i medyandan 0,10'dan fazla düşük ya da doğrulama FPR > 0,01) duyarlılık analizinde dışlanır. | Kural yazıldığı gibi uygulandı. CTU-13'te yalnız 1D-CNN tohum 10 işaretlendi. UNSW-NB15'te FPR eşiği, veri setinin temel FPR düzeyi (%6–8) nedeniyle 30 tohumun 30'unu işaretledi. Bu yüzden UNSW-NB15 için duyarlılık analizi yapılamadı. Eşik sonradan değiştirilmedi. | Dahil etme / dışlama ölçütü | Gözden kaçırma (eşik yalnız CTU-13 düşünülerek seçilmiş) | Kural doğrulama metrikleri hesaplanmadan önce yazıldı. Sorun hesaplandıktan sonra görüldü. | Birincil analiz etkilenmez. CTU-13 duyarlılık analizinde 8 testin 8'i anlamlı. F1 bileşeni tek başına UNSW-NB15'te hiçbir tohumu dışlamaz. |
| 4 | K2 geçerlilik denetleyicisi tehdit modelindeki kuralları uygular. Tehdit modeline göre türetilmiş akış istatistikleri temel büyüklüklerden hesaplanır, doğrudan değiştirilemez. | UNSW-NB15'te dört türetilmiş sütun (sload, sinpkt, dload, dinpkt) onarımda hesaplanıyor, ancak denetleyicide yalnız değer aralığıyla sınanıyordu. Bu sütunlar için onarım formülüne eşitlik kuralı eklendi; yalnız kısıt tanım dosyası değişti, kod değişmedi. UNSW-NB15 deneyleri yeniden koşuldu. | Ölçüm (uygulama hatası) | Gözden kaçırma | Sonuçlar bilindikten sonra. Düzeltme ve "düzeltilmiş sürüm birincildir" taahhüdü yeniden koşudan önce yazıldı. | Düzeltme, hipotezi destekleyen yönde (K2 düşer). 8 testin 8'i iki sürümde de anlamlı. Değişen tek etki: T2(UNSW, MLP) HL 19,29 → 19,43. K2 ortalaması MLP'de 4,88'den 4,68'e indi. Keşifsel 2×2 analizde UNSW K2 hücresi 9,09'dan 4,68'e indi ve kural etkisinin yorumu değişti. İki sürüm Ek'te yan yana verilir. |

## Ön kayıtta olmayan ek analizler

Bu analizler sonuçlar bilindikten sonra eklenmiştir. Hiçbiri 8 testin yerine geçmez ve teste girmez; betimsel ya da keşifsel olarak raporlanır.

- **Tohumlar arasında geniş dağılan hücrelerde tohum başına raporlama.** CTU-13 1D-CNN gibi değerleri tohumlar arasında geniş dağılan hücrelerde ortalama ve Hodges–Lehmann kestirimine ek olarak tohum başına değerler, medyan, en küçük ve en büyük değer ve işaret sayıları verilir.
- **Test metriğine dayalı dışlama (keşifsel).** CTU-13 1D-CNN'de test F1'i düşük iki tohum (3 ve 10) çıkarılarak 8 test yinelendi; 8'in 8'i anlamlı. Dışlama test metriğine dayandığı için bu analiz yalnız keşifseldir.
- **Göreli bütçe taraması ve tek sıralı ayrıştırma.** Bütçe taraması (β = 1,5; 2; 5; sınırsız) yalnız MLP'de yapıldı. Ayrıştırma iki terimi farklı saldırı kümelerinden aldığı ve sıraya bağlı olduğu için yalnız Ek'te verilir.
- **Kural seti × bütçe 2×2 keşifsel tasarımı.** Kuralların ve göreli bütçenin katkısı, dört hücrenin aynı saldırı çıktılarıyla puanlandığı ayrı bir koşuyla ayrıştırıldı (MLP, 10 tohum). Sonuçlar Hodges–Lehmann kestirimi, %95 güven aralığı ve tohum işaretleriyle verilir; p değeri hesaplanmaz. Tasarım koşudan önce yazılmıştır, ancak birincil sonuçlar bilindikten sonra eklenmiştir.

## Kaynaklar

- Lakens, D. 2024. “When and How to Deviate From a Preregistration”, Collabra: Psychology, 10 (1), 117094. DOI: 10.1525/collabra.117094
- Willroth, E. C., Atherton, O. E. 2024. “Best Laid Plans: A Guide to Reporting Preregistration Deviations”, Advances in Methods and Practices in Psychological Science, 7 (1), 25152459231213802. DOI: 10.1177/25152459231213802
