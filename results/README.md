# results/ — sonuç klasörleri

Bütün sayılar bu klasördeki CSV/JSON dosyalarından gelir; README, belgeler ve betikler bu yollara bağlıdır, klasörleri taşımayın.
Betiklerin ayrıntısı ve kısaltmalar (İP, M, T1/T2, K0–K2) için [scripts/README.md](../scripts/README.md).

**Durum:** GÜNCEL = raporda birincil olarak kullanılan sonuç. ARŞİV = sonradan düzeltilen bir koşunun eski çıktısı; sapmaların
etkisini göstermek için saklanır ([docs/sapma_tablosu.md](../docs/sapma_tablosu.md), [docs/analiz_plani.md](../docs/analiz_plani.md) değişiklik kaydı).
LOG = koşu günlüğü; sayılar ilgili sonuç klasöründeki CSV'lerdedir.

## Hazırlık (M1–M4)

| Klasör | İçerik | Üreten | Durum |
|---|---|---|---|
| `m1/` | UNSW-NB15 ham (49) ↔ resmî (45) sütun eşleştirmesi | `scripts/m1_sutun_eslestirme.py` | GÜNCEL |
| `m2/` | TabularBench'in ayrı ortamda CTU-13 ile sınanması | `scripts/m2_tabularbench_dene.py` | GÜNCEL |
| `m3/` | YAML motoru doğrulamaları: UNSW veri hazırlığı, onarım, CTU çapraz doğrulama, CTU K2 | `scripts/m3_*.py` | GÜNCEL |
| `m4/` | Gantt şeması (TR taslak + EN) | `scripts/m4_gantt.py` | GÜNCEL |
| `tasinabilirlik/` | NF-UNSW-NB15-v2'de "yalnız yeni YAML" sınaması | `scripts/tasinabilirlik_nf.py` | GÜNCEL |

## Modeller, saldırı ayarı ve kabul testi (İP2–İP4)

| Klasör | İçerik | Üreten | Durum |
|---|---|---|---|
| `ip2/` | Temiz model metrikleri; pilotla karşılaştırma (kabul testinin ilk parçası) | `scripts/ip2_modeller.py`, `scripts/ip2_mlp_kabul.py` | GÜNCEL |
| `ip3/v2_*` | Düzeltilmiş durdurmadan sonra λ/mod seçimi (deney YAML'larının atıf yaptığı seçim) | `scripts/ip3_v2_sec.sh` → `ip3_ceza_sec.py` | GÜNCEL |
| `ip3/` (diğerleri) | İlk seçim, güvenli tohumlarla ilk yineleme (`guvenli_*`), durdurma düzeltmesi öncesi | `scripts/ip3_ceza_sec.py` | ARŞİV (sapma 1–2) |
| `ip4/` | Kabul testi, PGD kısmı (β = 2) | `scripts/ip4_kabul_pgd.py` | GÜNCEL |
| `ip8/` | Kabul testi eki: K0-FGSM'in pilotla karşılaştırılması | `scripts/ip8_kabul_fgsm.py` | GÜNCEL |

## Ana deneyler (İP5) ve 2×2 ayrıştırma (İP7)

Her deney klasörü `ncaudit deney configs/experiments/<ad>.yaml` ile üretilir (`kosular.csv`, `ozet.csv`, `temiz.csv`, `rapor.html` …).

| Klasör | İçerik | Üreten | Durum |
|---|---|---|---|
| `ip5_unsw_ana/`, `ip5_ctu_ana/` | Ana deney: 4 seviye × 3 model × 10 tohum (8 ön kayıtlı testin girdisi) | `configs/experiments/ip5_*_ana.yaml` | GÜNCEL |
| `ip5_unsw_beta/`, `ip5_ctu_beta/` | K2 göreli bütçe taraması (MLP; β = 1,5 / 5 / ∞) | `configs/experiments/ip5_*_beta.yaml` | GÜNCEL |
| `ip5_doyum_*/` | Doyum kontrolü: taban saldırı (50 adım, 5 başlangıç) ve artırılmış saldırı (200 adım, 10 başlangıç); tek tohum, MLP | `configs/experiments/ip5_doyum_*.yaml` | GÜNCEL |
| `ip7_2x2_unsw/`, `ip7_2x2_ctu/` | Keşifsel 2×2: kural seti × bütçe (MLP) | `configs/experiments/ip7_2x2_*.yaml` | GÜNCEL |
| `ip5/` | İP5 zincirinin logları | `scripts/ip5_kos.ps1` | LOG |
| `ip7/` | 2×2 zincirinin logları | `scripts/ip7_kos.ps1` | LOG |
| `k2_duzeltme/` | K2 denetleyici düzeltmesinden sonra UNSW yeniden koşusunun logları | `scripts/k2_duzeltme_kos.ps1` | LOG |
| `ip5_eski_durdurma/` | Durdurma ölçütü düzeltilmeden önceki ilk tam koşu (deneyler, loglar, süre ölçümü, analiz) | ilk `ip5_kos.ps1` koşusu, `scripts/ip5_sure_olc.py` | ARŞİV (sapma 2) |
| `eski_k2_denetim/` | K2 denetleyici düzeltmesinden önceki UNSW koşuları | ilk `ip5_kos.ps1` / `ip7_kos.ps1` koşuları | ARŞİV (sapma 4) |

## Analiz ve grafikler (İP6–İP9)

| Klasör | İçerik | Üreten | Durum |
|---|---|---|---|
| `ip6_analiz/birincil/` | 8 ön kayıtlı test, etki büyüklükleri, betimsel tablolar | `scripts/ip6_analiz.py` | GÜNCEL |
| `ip6_analiz/duyarlilik_val/` | Ön kayıtlı duyarlılık analizi (eğitim kalite kuralı) | `scripts/ip6_analiz.py` | GÜNCEL |
| `ip6_analiz/kesifsel_test/` | Test F1'i düşük CTU 1D-CNN tohumları (3, 10) dışlanarak keşifsel yineleme | `scripts/ip6_analiz.py --haric ctu:cnn:3,10` | GÜNCEL (keşifsel) |
| `ip6_analiz/eski_durdurma/` | Aynı analiz, durdurma düzeltmesi öncesi sonuçlarla | `scripts/ip6_analiz.py --kok results/ip5_eski_durdurma` | ARŞİV (sapma 2) |
| `ip6_analiz/eski_k2_birincil/`, `eski_yeni_k2_karsilastirma.csv` | Aynı analiz, K2 düzeltmesi öncesi sonuçlarla; eski/yeni 8 test yan yana | `scripts/ip6_analiz.py` (karşılaştırma CSV'sini üreten betik depoda yok) | ARŞİV (sapma 4) |
| `ip6_val/` | Eğitim kalite kuralı için doğrulama metrikleri ve logları | `scripts/ip6_val_kos.ps1` → `ip6_val_metrikleri.py` | GÜNCEL |
| `ip7_analiz/` | 2×2 hücreleri, farklar, ana deneyle karşılaştırma | `scripts/ip7_analiz.py` | GÜNCEL |
| `grafikler/` | Rapor şekilleri 1–3 (TR ve `_en`, PNG + SVG) | `scripts/ip8_grafikler.py [en]` | GÜNCEL |
