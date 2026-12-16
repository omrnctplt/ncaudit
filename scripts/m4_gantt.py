"""M4: TASLAK Gantt şeması (Ömer, 2026-11-29: "tarihleri uydurmada yapabiliriz sonra").

Biten işlerin tarihleri gerçektir (git geçmişi). İleriki işler iş paketi süre tahminleri
ve bağımlılıklarla yerleştirilmiş TASLAK tarihlerdir; hocaya gitmeden önce Ömer'le düzeltilecek.
Çıktı: results/m4/gantt_taslak.png (+ .csv). Renk: durum (bitti / sürüyor / planlı), ayrıca çubuğun yanında metinle yazılı.
"""
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

D = date
IS = [  # (iş paketi, başlangıç, bitiş [dahil], durum) — biten işler git geçmişinden (2026-12-01 güncellemesi)
    ("İP0  Kurulum, veri kaydı, M1 (42/49), M2 (TabularBench)", D(2026, 11, 27), D(2026, 11, 28), "Bitti"),
    ("İP1  YAML kısıt motoru + iki veri seti (M3)",               D(2026, 11, 28), D(2026, 11, 28), "Bitti"),
    ("İP2  Modeller: MLP, 1D-CNN, XGBoost",                       D(2026, 11, 28), D(2026, 11, 28), "Bitti"),
    ("İP4  Kabul testi (pilot değerleri)",                        D(2026, 11, 28), D(2026, 11, 28), "Bitti"),
    ("—    Taşınabilirlik sınaması (NF-UNSW-NB15-v2)",            D(2026, 11, 28), D(2026, 11, 28), "Bitti"),
    ("İP3  Saldırılar: PGD, cezalı PGD, aktarım (+ düzeltme)",    D(2026, 11, 28), D(2026, 11, 29), "Bitti"),
    ("İP5  Deneyler (2 veri seti × seviye × 3 model × 10 tohum)", D(2026, 11, 28), D(2026, 12, 1), "Bitti"),
    ("İP6  İstatistik, ön kayıtlı analiz, rapor, grafikler",      D(2026, 11, 28), D(2026, 12, 1), "Bitti"),
    ("İP7  Denetimler, düzeltmeler, README",                      D(2026, 11, 29), D(2026, 12, 1), "Bitti"),
    ("İP8  Revize öneri metni + sapma tablosu + Gantt",           D(2026, 12, 1), D(2026, 12, 3), "Sürüyor"),
    ("İP9  Bitirme raporu ve sunum",                              D(2026, 12, 4), D(2026, 12, 21), "Planlı"),
]
RENK = {"Bitti": "#257de0", "Sürüyor": "#f47230", "Planlı": "#00b894"}   # dataviz paleti 1-3 (doğrulandı)
# İngilizce sürüm (revize öneri, Şekil 1; tarihler Ömer onayıyla 2026-12-02): aynı tarihler, WP adları
IS_EN = [
    ("WP0  Setup, data registration, 42/49 features, TabularBench test", D(2026, 11, 27), D(2026, 11, 28), "Done"),
    ("WP1  YAML constraint engine, two dataset specifications",          D(2026, 11, 28), D(2026, 11, 28), "Done"),
    ("WP2  Models: MLP, 1D-CNN, XGBoost",                                 D(2026, 11, 28), D(2026, 11, 28), "Done"),
    ("WP4  Acceptance test against the pilot study",                     D(2026, 11, 28), D(2026, 11, 28), "Done"),
    ("—    Portability check (NF-UNSW-NB15-v2)",                          D(2026, 11, 28), D(2026, 11, 28), "Done"),
    ("WP3  Attacks: PGD, penalised PGD, transfer, FGSM",                  D(2026, 11, 28), D(2026, 11, 29), "Done"),
    ("WP5  Experiments (2 datasets × 4 levels × 3 models × 10 seeds)",    D(2026, 11, 28), D(2026, 12, 1), "Done"),
    ("WP6  Statistics, pre-registered analysis, figures",                 D(2026, 11, 28), D(2026, 12, 1), "Done"),
    ("WP7  Audits, fixes and re-runs, documentation",                     D(2026, 11, 29), D(2026, 12, 1), "Done"),
    ("WP8  Revised proposal, tests, CI, Docker, dataset guide",           D(2026, 12, 1), D(2026, 12, 3), "In progress"),
    ("WP9  Graduation report and presentation",                           D(2026, 12, 4), D(2026, 12, 21), "Planned"),
]
RENK_EN = {"Done": "#257de0", "In progress": "#f47230", "Planned": "#00b894"}
METIN, IKINCIL, IZGARA = "#1f1f1f", "#5c5c5c", "#e6e6e6"


def ciz(IS, RENK, baslik, bugun_etiket, dosya, out) -> None:
    fig, ax = plt.subplots(figsize=(11, 5.2), dpi=200)
    fig.patch.set_facecolor("white")
    for i, (ad, b, s, durum) in enumerate(IS):
        y = len(IS) - 1 - i
        bas = mdates.date2num(b)
        gen = (s - b).days + 1
        ax.barh(y, gen, left=bas, height=0.56, color=RENK[durum], edgecolor="white", linewidth=2)
        ax.text(bas + gen + 0.15, y, durum, va="center", ha="left", fontsize=8, color=IKINCIL)
    ax.set_yticks(range(len(IS)))
    ax.set_yticklabels([a for a, *_ in IS][::-1], fontsize=8.5, color=METIN)
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    ax.tick_params(axis="x", labelsize=8, colors=IKINCIL)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    for k in ("top", "right", "left"):
        ax.spines[k].set_visible(False)
    ax.spines["bottom"].set_color(IZGARA)
    bugun = mdates.date2num(D(2026, 12, 2))
    ax.axvline(bugun, color=IKINCIL, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(bugun + 0.1, len(IS) - 0.45, bugun_etiket, fontsize=7.5, color=IKINCIL)
    ax.set_xlim(mdates.date2num(D(2026, 11, 26)), mdates.date2num(D(2026, 12, 24)))
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=k) for k, c in RENK.items()], loc="upper right", frameon=False,
              fontsize=8, ncol=3)
    ax.set_title(baslik, loc="left", fontsize=11, color=METIN)
    fig.tight_layout()
    fig.savefig(out / dosya, facecolor="white")
    plt.close(fig)
    print(out / dosya)


def main() -> None:
    out = Path("results/m4")
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(IS, columns=["is_paketi", "baslangic", "bitis", "durum"]).to_csv(out / "gantt_taslak.csv", index=False)
    ciz(IS, RENK, "ncaudit — iş planı (biten işler git geçmişinden; ileri tarihler Ömer onaylı, 2026-12-02)", "bugün (02.12)",
        "gantt_taslak.png", out)
    ciz(IS_EN, RENK_EN, "Work packages and timeline (2026)", "2 Dec", "gantt_en.png", out)


if __name__ == "__main__":
    main()
