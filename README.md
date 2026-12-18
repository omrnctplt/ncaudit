# ncaudit

[![testler](https://github.com/omrnctplt/ncaudit/actions/workflows/testler.yml/badge.svg)](https://github.com/omrnctplt/ncaudit/actions/workflows/testler.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-green)](LICENSE)

**Ağ saldırı tespit modelleri (NIDS) için kısıt farkında dayanıklılık test aracı.**
Bir tespit modelinin adversarial saldırıyla ne kadar kolay atlatıldığını, saldırganın gerçekte neyi değiştirebileceğini
tanımlayan kısıtlar altında ölçer. Kısıtlar kodda değil, bir YAML dosyasında yazılır.

![Kısıt seviyelerine göre geçerli kaçış oranı: iki veri seti, iki model, 10 tohum](results/grafikler/sekil1_seviyeler.png)

Kısıtsız saldırı (K0) neredeyse her örnekte modeli atlatıyor. Aynı saldırı NIDS'e özgü kurallarla (K2) sınırlandığında
geçerli kaçış UNSW-NB15'te %5–7'ye, CTU-13'te %0,1'e düşüyor. Kısıtsız ölçüm tehdidi olduğundan büyük gösteriyor.

Bitirme projesi: "Ağ Saldırı Tespit Sistemleri için Kısıt Farkında Dayanıklılık Test Aracının Tasarımı ve Gerçekleştirimi"
(SBTÜ Bilgisayar Mühendisliği).

## İçindekiler

- [Fikir](#fikir)
- [Sonuçlar](#sonuçlar)
- [Rapor çıktısı](#rapor-çıktısı)
- [Etik ve kullanım sınırı](#etik-ve-kullanım-sınırı)
- [Kurulum](#kurulum-windows-11-powershell)
- [Kullanım](#kullanım)
- [Veri](#veri)
- [Klasör yapısı](#klasör-yapısı)
- [Belgeler](#belgeler)

## Fikir

Makine öğrenmesi tabanlı ağ saldırı tespit sistemlerinin (NIDS) adversarial dayanıklılığı çoğunlukla saldırganın her özelliği
serbestçe değiştirebildiği varsayımıyla ölçülür. Bu varsayım, gerçekte üretilemeyecek örneklerle tehdidi abartabilir.

`ncaudit` kullanıcıdan üç şey alır:

1. bir **model**,
2. bir **veri seti**,
3. bir **YAML kısıt tanım dosyası** (hangi özellik değiştirilebilir, hangi yönde, özellikler arası hangi ilişkiler geçerli).

Ardından saldırıları farklı kısıt seviyelerinde çalıştırır:

| Seviye | Anlamı |
|---|---|
| K0 | Kısıtsız (yalnızca ε-topu ve sınırlar) |
| K1 | Değiştirilebilirlik maskesi + yön + sınırlar |
| K_generic | Genel tablo verisi kısıtları (TabularBench'in kısıt türleri) |
| K2 | NIDS'e özgü: tutarlılık, tamsayı, paket boyutu, göreli bütçe |

Araç üretilen örneklerin geçerliliğini denetler ve tekrarlara dayalı istatistiksel karşılaştırmaları (Wilcoxon, Holm düzeltmesi,
Hodges–Lehmann güven aralıkları) içeren bir HTML/CSV rapor üretir.

**Tasarım ilkesi:** Yeni bir veri seti eklemek için kod değil, yalnızca yeni bir YAML dosyası gerekir.
**Katkı:** Genel ve alana özgü değerlendirme arasındaki farkı ölçen, NIDS'e özgü bir kısıt katmanı.

## Sonuçlar

Birleşik geçerli kaçış oranı (%), 10 bölme tohumunun medyanı. Payda, modelin temiz veride yakaladığı saldırı örnekleridir.

| Veri seti | Model | K0 | K1 | K_generic | K2 |
|---|---|---:|---:|---:|---:|
| UNSW-NB15 | MLP | 97,3 | 37,0 | 25,3 | 4,6 |
| UNSW-NB15 | 1D-CNN | 100,0 | 30,3 | 15,0 | 7,0 |
| CTU-13 (Neris) | MLP | 100,0 | 100,0 | 99,7 | 0,1 |
| CTU-13 (Neris) | 1D-CNN | 100,0 | 100,0 | 54,8 | 0,1 |

Ön kayıtlı sekiz karşılaştırmanın (K1 > K_generic ve K_generic > K2; iki veri seti, iki model) sekizi de Holm düzeltmesinden
sonra anlamlı çıktı. Test tablosu: [`results/ip6_analiz/birincil/ozet.md`](results/ip6_analiz/birincil/ozet.md),
analiz planı: [`docs/analiz_plani.md`](docs/analiz_plani.md).

K2'nin etkisinin çoğu göreli bütçeden (β) geliyor. Bütçe gevşedikçe geçerli kaçış genel kısıtların düzeyine yaklaşıyor:

![Göreli bütçe β'ya göre geçerli kaçış](results/grafikler/sekil2_beta.png)

Kuralları ve bütçeyi ayıran 2×2 keşifsel deney de aynı şeyi gösteriyor:

![Kurallar × bütçe ayrıştırması](results/grafikler/sekil3_2x2.png)

Üçüncü bir veri seti (NF-UNSW-NB15-v2) kod değiştirmeden, yalnızca YAML yazılarak çalıştırıldı
([`results/tasinabilirlik/`](results/tasinabilirlik/)).

XGBoost'un gradyanı olmadığı için MLP'den aktarımla değerlendirildi; o sonuçlar alt sınırdır ve her deneyin raporunda yer alır.

## Rapor çıktısı

`ncaudit rapor` her deney klasörüne özet CSV'ler, bir grafik ve tek dosyalık bir HTML rapor yazar:

![HTML rapor: temiz performans ve saldırı altındaki özet tablo](docs/images/rapor_html.png)

Rapordaki grafik, seviye başına birleşik geçerli kaçışı beyaz kutu ve aktarım için ayrı gösterir:

![UNSW-NB15 ana deneyinin rapor grafiği](results/ip5_unsw_ana/gecerli_kacis.png)

Depodaki örnek rapor: [`results/ip5_unsw_ana/rapor.html`](results/ip5_unsw_ana/rapor.html) (indirip tarayıcıda açın).

## Etik ve kullanım sınırı

- Araç yalnızca kişinin **kendi** modelini **savunma amacıyla** test etmesi içindir: bir tespit modelinin, gerçekçi kısıtlar
  altında ne kadar kolay atlatılabildiğini ölçer.
- Çalışma tamamen **özellik uzayında** yürür. Araç gerçek ağ paketi, trafik ya da saldırı aracı **üretmez ve göndermez**;
  çıktısı yalnızca değiştirilmiş özellik vektörleri ve bunlardan hesaplanan oranlardır.
- Özellik uzayında "geçerli" sayılan bir örnek (YAML'daki kurallar sağlanıyor), gerçek trafikte üretilebilir olmak zorunda
  değildir. Geçerlilik, YAML'da yazılı kurallar kadar güçlüdür.
- Sonuçlar, kullanılan saldırı yapılandırmasına bağlı **alt sınırlardır**: daha güçlü bir saldırı daha yüksek kaçış bulabilir.

## Kurulum (Windows 11, PowerShell)

```powershell
# 1) Python 3.12 ile sanal ortam
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
#    "running scripts is disabled" hatasında (bir kez): Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

# 2) Bağımlılıklar (torch CPU sürümü requirements.txt içindeki ek depodan gelir)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
#    Birebir aynı ortam: python -m pip install -r requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cpu

# 3) Paketin kendisi (düzenlenebilir kip)
python -m pip install -e .

# 4) Testler
python -m pytest
```

## Kullanım

```powershell
# Veri seti YAML'ını doğrula: seviyeleri veriye bağlar, temiz test verisinin her seviyede geçerliliğini yazar
ncaudit denetle configs\datasets\unsw_nb15.yaml

# Bir deney YAML'ını çalıştır (bölme tohumu × model × seviye × parametre); kaldığı yerden devam eder
ncaudit deney configs\experiments\ip5_unsw_ana.yaml --out results

# Sonuç klasöründen özet CSV, grafik ve HTML rapor üret
ncaudit rapor results\ip5_unsw_ana
```

Bir kısıt seviyesi YAML'da tanımlanır; seviyeler birbirini `extends` ile genişletebilir. Kısaltılmış örnek (UNSW-NB15):

```yaml
params:
  beta: 2                       # göreli bütçe
levels:
  K1:
    mutable: [dur, spkts, sbytes, sjit, ackdat, tcprtt, smean, sload, rate, sinpkt]
    increase_only: [dur, spkts, sbytes, sjit, ackdat, tcprtt]
    bounds: data                # sınırlar yalnız train verisinden
  K2:
    extends: K_generic
    add_relations:              # denetleyicinin sınadığı kurallar
      - name: paket_alt
        expr: "spkts == 0 or sbytes >= 24 * spkts"
      - foreach: {c: [dur, spkts, sbytes, sjit, ackdat]}
        name: "butce_{c}"
        expr: "orig({c}) == 0 or {c} <= {beta} * orig({c})"
    derived:                    # saldırı sırasında her adımda uygulanan onarım
      - target: smean
        expr: "where(spkts > 0, round_half_up(safe_div(sbytes, spkts, 1)), 0)"
```

Tam tanımlar: `configs/datasets/`. Yeni bir veri seti için yeni bir YAML dosyası yazılır; kod değişikliği gerekmez. Adım adım anlatım: [`docs/yeni_veri_seti_kilavuzu.md`](docs/yeni_veri_seti_kilavuzu.md).

Saldırı türü deney YAML'ında seçilir: `attack: {type: pgd, ...}` (varsayılan; adım başı onarım, çoklu başlangıç) ya da `type: fgsm` (tek adımlı; saldırı gücü karşılaştırması için).

### Docker ile (tek komutla kurulum)

```powershell
docker build -t ncaudit .
docker run --rm ncaudit                                   # test takımı
docker run --rm -v "${PWD}/data:/app/data" -v "${PWD}/results:/app/results" ncaudit ncaudit deney configs/experiments/<deney>.yaml
```

Ham veri imaja girmez; `data/` klasörü çalıştırırken bağlanır. Her push'ta GitHub Actions bütün test takımını çalıştırır (`.github/workflows/testler.yml`); ham veri gerektiren testler orada atlanır.

### Sonuçları yeniden üretmek

```powershell
powershell -ExecutionPolicy Bypass -File scripts\ip5_kos.ps1      # 8 ana deney (CPU'da yaklaşık 1 gün)
.\.venv\Scripts\python.exe -X utf8 scripts\ip6_analiz.py           # ön kayıtlı analiz (docs/analiz_plani.md)
powershell -ExecutionPolicy Bypass -File scripts\ip7_kos.ps1      # 2×2 keşifsel ayrıştırma (kurallar × bütçe)
.\.venv\Scripts\python.exe -X utf8 scripts\ip7_analiz.py
```

Tüm tohumlar sabittir; ölçekleyici ve kodlayıcılar yalnızca train verisine fit edilir.

## Veri

Veri dosyaları git'e eklenmez; resmî kaynaktan indirilip `data/raw/` altına konur (`data/raw/` salt okunur kabul edilir):

- UNSW-NB15: `data/raw/UNSW_NB15_*.csv` (+ özellik açıklamaları)
- CTU-13 Neris (TabularBench sürümü): `data/raw/ctu13/`
- NF-UNSW-NB15-v2 (taşınabilirlik sınaması): `data/raw/nf_unsw_nb15_v2/`

## Klasör yapısı

```
src/ncaudit/        paket: constraints, attacks, models, evaluation, stats, report, deney.py, cli.py
configs/datasets/   veri seti YAML'ları
configs/experiments/ deney YAML'ları
docs/               tehdit modeli, analiz planı, pilot sonuçları, literatür, referans sonuçlar
tests/              birim testleri + bağımsızlık testleri
scripts/            deney zincirleri ve analiz betikleri
data/               veri (git dışı)
results/            deney çıktıları (CSV + PNG + HTML)
```

## Belgeler

| Belge | İçerik |
|---|---|
| [`docs/tehdit_modeli.md`](docs/tehdit_modeli.md) | Saldırganın neyi değiştirebildiği, kısıt seviyelerinin gerekçesi |
| [`docs/yeni_veri_seti_kilavuzu.md`](docs/yeni_veri_seti_kilavuzu.md) | Yeni veri seti için YAML yazımı, adım adım |
| [`docs/m3_yaml_motoru.md`](docs/m3_yaml_motoru.md) | Kısıt dilinin ve motorunun doğrulaması |
| [`docs/analiz_plani.md`](docs/analiz_plani.md) | Ön kayıtlı istatistiksel analiz planı |
| [`docs/sapma_tablosu.md`](docs/sapma_tablosu.md) | Plandan sapmalar ve gerekçeleri |
| [`docs/literatur_inceleme.md`](docs/literatur_inceleme.md) | Literatür incelemesi |

## Lisans

MIT Lisansı (`LICENSE`). Kullanım sınırı ve veri setlerinin lisans notu: `NOTICE`.
