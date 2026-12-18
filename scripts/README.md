# scripts/ — deney, analiz ve doğrulama betikleri

Hepsi proje kökünden çalıştırılır (`.\.venv\Scripts\python.exe -X utf8 scripts\<ad>.py`, PowerShell betikleri için
`powershell -ExecutionPolicy Bypass -File scripts\<ad>.ps1`). Ham veri `data/raw/` altında olmalıdır (git dışı; bkz. ana README).
Çıktıların nereye gittiği ve hangisinin güncel olduğu: [results/README.md](../results/README.md).

## Kısaltmalar

| Kısaltma | Anlamı |
|---|---|
| İP0–İP9 | İş paketi (İngilizce belgelerde WP). Liste ve tarihler: [docs/revised_proposal.md](../docs/revised_proposal.md) iş planı tablosu, `m4_gantt.py`. |
| M1–M4 | İP0–İP1 içindeki hazırlık adımları (kilometre taşları): M1 UNSW-NB15 42/49 özellik analizi, M2 TabularBench denemesi, M3 YAML kısıt motoru, M4 Gantt şeması. Açılım belgelerde ayrıca yazılı değildir; adlar `m4_gantt.py` iş listesinden ve `docs/m1_*.md`, `docs/m3_*.md` raporlarından gelir. |
| T1, T2 | Ön kayıtlı hipotez testleri ([docs/analiz_plani.md](../docs/analiz_plani.md)): T1 = K1 > K_generic (genel kısıtların katkısı), T2 = K_generic > K2 (NIDS'e özgü kısıtların katkısı); her veri seti × beyaz kutu model için → 8 tek yönlü Wilcoxon testi, Holm düzeltmesi. |
| K0, K1, K_generic, K2 | Kısıt seviyeleri ([docs/tehdit_modeli.md](../docs/tehdit_modeli.md), [docs/karar_k_generic.md](../docs/karar_k_generic.md)): kısıtsız → değiştirilebilir sütunlar → genel (TabularBench türü) kurallar → NIDS'e özgü tam kısıt. |
| Kabul testi | Aracın pilot çalışmanın ([docs/pilot_sonuclari.md](../docs/pilot_sonuclari.md)) sonuçlarını yeniden üretmesi ([docs/kabul_testi.md](../docs/kabul_testi.md)). |

## 1. Yeniden üretim zinciri (bu sırayla)

| Sıra | Betik | Ne yapar |
|---|---|---|
| 1 | `ip2_modeller.py` | Üç modeli (MLP, 1D-CNN, XGBoost) bir veri seti YAML'ıyla eğitir, temiz metrikleri yazar. |
| 2 | `ip3_v2_sec.sh` | Saldırı ayarı (λ, gradyan modu) seçimini yalnız train örnekleriyle koşar; her seçim için `ip3_ceza_sec.py`'yi çağırır. |
| 2a | `ip3_ceza_sec.py` | K_generic saldırısı için λ ve modu seçer (tek seçim; `ip3_v2_sec.sh` tarafından çağrılır). |
| 3 | `ip5_kos.ps1` | İP5 ana, β ve doyum deneylerini (`configs/experiments/ip5_*.yaml`) sırayla koşar; kaldığı yerden devam eder. |
| 4 | `ip7_kos.ps1` | Keşifsel 2×2 deneylerini (`configs/experiments/ip7_*.yaml`) koşar. |
| 5 | `k2_duzeltme_kos.ps1` | K2 denetleyici düzeltmesinden sonraki UNSW yeniden koşusu. Güncel YAML'larla 3–4. adımlar düzeltmeyi zaten içerir; bu betik yalnız o tarihsel koşuyu belgeler. |
| 6 | `ip6_val_kos.ps1` | `ip6_val_metrikleri.py`'yi iki paralel süreçte (tohum 1–5, 6–10) başlatır. |
| 6a | `ip6_val_metrikleri.py` | Eğitim kalite kuralı için doğrulama (val) metriklerini, modelleri yeniden eğiterek hesaplar. |

## 2. Analiz, grafik ve belge

| Betik | Ne yapar |
|---|---|
| `ip6_analiz.py` | Ön kayıtlı analiz: 8 test + Holm, etki büyüklükleri, betimsel tablolar; `--haric` ile duyarlılık / keşifsel yinelemeler. |
| `ip7_analiz.py` | 2×2 ayrıştırmanın betimsel özeti (p değeri yok). |
| `ip8_grafikler.py` | Rapor şekilleri 1–3 (`en` argümanıyla İngilizce); yalnız depodaki CSV'leri okur. |
| `ip9_rapor_tablolari.py` | Bitirme raporunun Ek B tablolarını sonuç CSV'lerinden üretir. |
| `m4_gantt.py` | M4: iş planı Gantt şeması (TR taslak + EN). |
| `belge_pdf.py` | Markdown belgeyi Edge/Chrome başsız kipiyle PDF'e çevirir (`docs/*.pdf`). |
| `izle.ps1` | Koşan deney zincirini izleme paneli; yalnız okur. |

## 3. Tek seferlik doğrulama

| Betik | Ne yapar |
|---|---|
| `m1_sutun_eslestirme.py` | M1: UNSW-NB15 ham (49) ile resmî (45) sütunları eşler. |
| `m2_tabularbench_dene.py` | M2: TabularBench'i ayrı ortamda (`.venv-tabularbench`) CTU-13 ile sınar. |
| `m3_unsw_dogrula.py` | M3: UNSW YAML'ı pilotun veri sayılarını ve temiz veri ihlal oranlarını veriyor mu. |
| `m3_onarim_dogrula.py` | M3: onarımın (repair) doğruluğu; NumPy ve torch onarımı aynı mı. |
| `m3_ctu_capraz.py` | M3: CTU YAML'ını TabularBench denetleyicisiyle satır satır karşılaştırır (ncaudit tarafı). |
| `m3_ctu_tb_denetle.py` | M3: aynı çapraz doğrulamanın TabularBench tarafı (ayrı ortam). |
| `m3_ctu_k2_dogrula.py` | CTU-13 K2'nin temiz veride sağlanması ve onarımı. |
| `tasinabilirlik_nf.py` | NF-UNSW-NB15-v2'de dondurulmuş motor + yalnız YAML sınaması. |
| `ip2_mlp_kabul.py` | Kabul testi: pilot yapılandırmasında MLP temiz metrikleri. |
| `ip4_kabul_pgd.py` | Kabul testi: pilot yapılandırmasında PGD geçerli kaçış oranları. |
| `ip8_kabul_fgsm.py` | Kabul testi eki: K0-FGSM'in pilotla karşılaştırılması. |
| `ip5_sure_olc.py` | İP5 tasarımı için CNN'e karşı PGD süre ölçümü. |
