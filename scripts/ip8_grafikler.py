"""Rapor grafikleri (PNG 300 dpi + SVG) → results/grafikler/.

  sekil1_seviyeler : birleşik geçerli kaçış, veri × model, K0/K1/K_generic/K2; tohumlar eşleştirilmiş çizgilerle, medyan çubuğu
  sekil2_beta      : K2'nin göreli bütçe β'ya duyarlılığı (MLP), K_generic başvuru çizgisi
  sekil3_2x2       : kural seti × bütçe (MLP, keşifsel), tohum başına ince çizgiler + ortalama

Girdiler: results/ip6_analiz/birincil/betimsel.csv, results/ip5_*_beta, results/ip7_analiz/hucreler.csv.
Kullanım: .\\.venv\\Scripts\\python.exe -X utf8 scripts\\ip8_grafikler.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT = Path("results/grafikler")
METIN, IKINCIL, IZGARA = "#191919", "#666666", "#e6e6e6"
MAVI, TURUNCU, NOKTA = "#257de0", "#f47230", "#257de0"
VERI_AD = {"UNSW": "UNSW-NB15", "CTU": "CTU-13 (Neris)"}
MODEL_AD = {"mlp": "MLP", "cnn": "1D-CNN"}
SEVIYE_AD = {"K0": "K0", "K1": "K1", "K_generic": "K_generic", "K2": "K2"}

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9, "axes.edgecolor": IKINCIL, "axes.labelcolor": METIN,
    "xtick.color": IKINCIL, "ytick.color": IKINCIL, "text.color": METIN, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": IZGARA, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False, "svg.fonttype": "none", "savefig.bbox": "tight",
})


DIL = "tr"  # "en": İngilizce etiketler, dosya adına _en eklenir (bitirme raporu)
EN = {'Geçerli kaçış oranı (%)': 'Valid evasion rate (%)', 'Noktalar: 10 bölme tohumu (aynı tohum çizgiyle bağlı). Kalın çubuk ve seviye adının altındaki sayı: medyan. ': 'Points: 10 data-split seeds (the same seed is joined by a line). Thick bar and number under the level name: median. ', 'Ölçü: tüm saldırı çıktılarının birleşimi, seviyenin denetleyicisiyle.': "Measure: union of all attack outputs, checked by the level's validator.", 'Göreli bütçe β (öznitelik ≤ β × özgün değer)': 'Relative budget β (feature ≤ β × original value)', 'Kalın çizgi: K2 ortalaması (10 tohum); ince çizgiler: tek tek tohumlar. ': 'Thick line: K2 mean (10 seeds); thin lines: individual seeds. ', 'β = 2 ana deneylerin önceden sabitlenmiş değeri; ∞: bütçe sınırı yok.': 'β = 2 is the value fixed before the main experiments; ∞: no budget limit.', 'Genel kurallar': 'Generic rules', 'NIDS kuralları': 'NIDS-specific rules', 'bütçe yok': 'no budget', 'Keşifsel 2×2 ayrıştırma: dört hücre aynı saldırı çıktılarıyla puanlandı. Kalın çizgi: ortalama ': 'Exploratory 2×2 design: all four cells scored on the same attack outputs. Thick line: mean ', '(10 tohum); ince çizgiler: tohumlar.': '(10 seeds); thin lines: seeds.', 'K_generic (bütçesiz) ': 'K_generic (no budget) '}


def _t(s: str) -> str:
    return EN.get(s, s) if DIL == "en" else s


def _kaydet(fig, ad: str) -> None:
    ad = ad + ("_en" if DIL == "en" else "")
    for uz in ("png", "svg"):
        fig.savefig(OUT / f"{ad}.{uz}", dpi=300)
    plt.close(fig)
    print("yazıldı:", OUT / f"{ad}.png")


def _v(x: float) -> str:
    return f"{x:.1f}" if DIL == "en" else f"{x:.1f}".replace(".", ",")


def _tohumlar(s: str) -> pd.Series:
    d = json.loads(s)
    return pd.Series({int(k): v for k, v in d.items()}).sort_index()


def sekil1() -> None:
    b = pd.read_csv("results/ip6_analiz/birincil/betimsel.csv")
    sev = list(SEVIYE_AD)
    fig, eks = plt.subplots(2, 2, figsize=(7.2, 5.4), sharey=True)
    for i, d in enumerate(VERI_AD):
        for j, m in enumerate(MODEL_AD):
            ax = eks[i, j]
            t = pd.DataFrame({lv: _tohumlar(b[(b.veri == d) & (b.model == m) & (b.seviye == lv)].tohum_basina.iloc[0])
                              for lv in sev})
            x = np.arange(len(sev))
            for _, r in t.iterrows():                     # eşleştirilmiş tohumlar
                ax.plot(x, r.values, color=NOKTA, alpha=0.18, lw=0.8, zorder=1)
            rng = np.random.default_rng(0)
            for k, lv in enumerate(sev):
                ax.scatter(k + rng.uniform(-0.06, 0.06, len(t)), t[lv], s=14, color=NOKTA, edgecolor="white",
                           linewidth=0.6, zorder=3)
                med = t[lv].median()
                ax.hlines(med, k - 0.22, k + 0.22, color=METIN, lw=2, zorder=4)
            ax.set_xticks(x, [SEVIYE_AD[s] + "\n" + _v(t[s].median()) for s in sev])
            ax.set_xlim(-0.4, len(sev) - 0.6)
            ax.set_ylim(-3, 103)
            ax.set_title(f"{VERI_AD[d]} · {MODEL_AD[m]}", loc="left")
            if j == 0:
                ax.set_ylabel(_t("Geçerli kaçış oranı (%)"))
    fig.text(0.01, -0.02, _t("Noktalar: 10 bölme tohumu (aynı tohum çizgiyle bağlı). Kalın çubuk ve seviye adının altındaki sayı: medyan. ") +
             "\n" + _t("Ölçü: tüm saldırı çıktılarının birleşimi, seviyenin denetleyicisiyle."), fontsize=7.5, color=IKINCIL,
             va="top")
    fig.tight_layout()
    _kaydet(fig, "sekil1_seviyeler")


def sekil2() -> None:
    b = pd.read_csv("results/ip6_analiz/birincil/betimsel.csv")
    betalar = [1.5, 2, 5, 1e6]
    etiket = [_v(1.5), "2", "5", "∞"]
    fig, eks = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for ax, d in zip(eks, VERI_AD):
        k = pd.read_csv(f"results/ip5_{d.lower()}_beta/kosular.csv")
        k = k[(k.saldiri == "birlesik") & (k.model == "mlp")]
        t = k.pivot_table(index="split_seed", columns="parametreler", values="gecerli_kacis_%", aggfunc="first")
        t.columns = [json.loads(c)["beta"] for c in t.columns]
        sat = lambda lv: b[(b.veri == d) & (b.model == "mlp") & (b.seviye == lv)].tohum_basina.iloc[0]  # noqa: E731
        t[2] = _tohumlar(sat("K2")).reindex(t.index)
        t = t[betalar]
        x = np.arange(len(betalar))
        for _, r in t.iterrows():
            ax.plot(x, r.values, color=MAVI, alpha=0.18, lw=0.8)
        ax.plot(x, t.mean().values, color=MAVI, lw=2, marker="o", ms=5, mec="white", mew=1, zorder=3, label="K2")
        for xi, v in zip(x, t.mean().values):
            ax.annotate(_v(v), (xi, v), xytext=(-6, 7), textcoords="offset points", ha="right", fontsize=7.5)
        kg = _tohumlar(sat("K_generic")).mean()
        ax.axhline(kg, color=IKINCIL, lw=1, ls=(0, (4, 3)))
        ax.annotate(_t("K_generic (bütçesiz) ") + _v(kg), (x[0] - 0.1, kg), xytext=(0, 4), textcoords="offset points",
                    fontsize=7.5, color=IKINCIL)
        ax.set_xticks(x, etiket)
        ax.set_xlabel(_t("Göreli bütçe β (öznitelik ≤ β × özgün değer)"))
        ax.set_title(f"{VERI_AD[d]} · MLP", loc="left")
        ax.set_ylim(-3, 105)
    eks[0].set_ylabel(_t("Geçerli kaçış oranı (%)"))
    fig.text(0.01, -0.06, _t("Kalın çizgi: K2 ortalaması (10 tohum); ince çizgiler: tek tek tohumlar. ") +
             _t("β = 2 ana deneylerin önceden sabitlenmiş değeri; ∞: bütçe sınırı yok."), fontsize=7.5, color=IKINCIL)
    fig.tight_layout()
    _kaydet(fig, "sekil2_beta")


def sekil3() -> None:
    h = pd.read_csv("results/ip7_analiz/hucreler.csv")
    seriler = [(_t("Genel kurallar"), MAVI, ["K_generic", "K_generic_butce"]), (_t("NIDS kuralları"), TURUNCU, ["K2_butcesiz", "K2"])]
    fig, eks = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    for ax, d in zip(eks, VERI_AD):
        x = np.array([0, 1])
        for (ad, renk, (a, c)), dy in zip(seriler, (6, -6)):
            ta, tc = (_tohumlar(h[(h.veri == d) & (h.seviye == s)].tohum_basina.iloc[0]) for s in (a, c))
            for i in ta.index:
                ax.plot(x, [ta[i], tc[i]], color=renk, alpha=0.18, lw=0.8)
            y = [ta.mean(), tc.mean()]
            ax.plot(x, y, color=renk, lw=2, marker="o", ms=5, mec="white", mew=1, zorder=3, label=ad)
            for xi, v, ha, dx in ((0, y[0], "right", -8), (1, y[1], "left", 8)):
                ax.annotate(_v(v), (xi, v), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                            fontsize=7.5)
        ax.set_xticks(x, [_t("bütçe yok"), "β = 2"])
        ax.set_xlim(-0.45, 1.45)
        ax.set_ylim(-3, 105)
        ax.set_title(f"{VERI_AD[d]} · MLP", loc="left")
    eks[0].set_ylabel(_t("Geçerli kaçış oranı (%)"))
    eks[1].legend(loc="upper right", fontsize=8)
    fig.text(0.01, -0.06, _t("Keşifsel 2×2 ayrıştırma: dört hücre aynı saldırı çıktılarıyla puanlandı. Kalın çizgi: ortalama ") +
             _t("(10 tohum); ince çizgiler: tohumlar."), fontsize=7.5, color=IKINCIL)
    fig.tight_layout()
    _kaydet(fig, "sekil3_2x2")


if __name__ == "__main__":
    import sys
    DIL = sys.argv[1] if len(sys.argv) > 1 else "tr"
    OUT.mkdir(parents=True, exist_ok=True)
    sekil1()
    sekil2()
    sekil3()
