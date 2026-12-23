# Kabul testi: tanım, tolerans ve sonuç

> Tolerans: Karar (2026-11-29). **Dondurulmuştur** — sonraki koşular bu tanıma göre değerlendirilir.
> Not: Pilot hedefleri önceden biliniyordu ve tolerans ilk sonuçlar görüldükten sonra yazıldı; gerekçesi tohumlar arası değişkenlik
> ve örnekleme gürültüsüdür (aşağıda), sonuçlara göre ayarlanmamıştır.

## Yapılandırma ([pilot çalışma](pilot_sonuclari.md))
UNSW-NB15; birleştir + kopya sil + tabakalı %70/%30 (bölme tohumu 42); one-hot + MinMax (yalnız train); MLP 195→128→64→2,
Adam 0,001, 20 epoch, batch 64; model tohumları 42, 43, 44. PGD: ε = 0,15, 50 adım, α = 2,5ε/50, 5 başlangıç, L∞;
K1 = YAML `K1_butce` (β = 2 + TCP kuralı; gradyan "duz"), K2 = YAML `K2` (β = 2; gradyan "turevli"), K0 referans.
Payda: temizken yakalanan test saldırı örnekleri.

## Tolerans
| Ölçü | Koşul |
|---|---|
| Temiz metrikler (aynı ortam) | Birebir: karışıklık matrisinin dört hücresi eşit |
| Temiz metrikler (ortam değişirse) | Her tohumda \|ΔF1\|, \|ΔAccuracy\|, \|ΔFPR\| ≤ 0,003 |
| Geçerli kaçış (K0-PGD, K1_butce, K2) | Her seviye ve tohumda \|Δ\| ≤ 0,5 puan |
| Sıralama | Her tohumda K0 > K1_butce > K2 |

Gerekçe: tohumlar arası standart sapma K1'de ~0,9, K2'de ~0,8 puan; ~17–18 bin örneklik paydada binom standart hatası ~0,16 puan;
temiz F1'in tohumlar arası standart sapması ~0,003.

## Sonuç (2026-11-28 gecesi; `results/ip2/kabul_karsilastirma.csv`, `results/ip4/kabul_karsilastirma_beta2.csv`)
| Ölçü | Sonuç | Durum |
|---|---|---|
| Temiz metrikler (3 tohum × train/test) | 6/6 birebir | ✅ |
| K0-PGD | 3/3 tohum birebir (%96,66 ± 5,52) | ✅ |
| K1_butce geçerli kaçış | en büyük \|Δ\| 0,006 puan (%21,40 ± 0,95) | ✅ |
| K2 geçerli kaçış | en büyük \|Δ\| 0,094 puan (%4,59 ± 0,79; eski %4,65 ± 0,77) | ✅ |
| Sıralama K0 > K1_butce > K2 | 3/3 tohum | ✅ |

**Kabul testi GEÇTİ.**
