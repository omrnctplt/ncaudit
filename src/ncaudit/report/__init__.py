"""Rapor üretici: bir deneyin sonuçlarından CSV özetleri, PNG grafik ve tek dosyalık HTML rapor.

    rapor_uret(Path("results/<deney>"))  ->  ozet.csv, temiz_ozet.csv, gecerli_kacis.png, rapor.html

Özet: (saldırı, model, seviye, parametreler) başına tekrarlar (bölme tohumları) üzerinden ortalama ± ss ve %95 bootstrap güven aralığı;
kaçış, geçerli kaçış, geçerlilik, L0/L2/L∞. İstatistiksel karşılaştırmalar (Wilcoxon, Holm) analiz planına göre ayrı yapılır
(`istatistik_tablosu`), burada yalnız betimleyici özet ve grafik vardır.
Etik sınır raporun başında yazılıdır.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ..stats import bootstrap_ga  # noqa: E402

__all__ = ["ozetle", "rapor_uret"]

ETIK = ("Bu araç yalnızca kişinin kendi saldırı tespit modelini savunma amacıyla test etmesi içindir. Çalışma özellik uzayında "
        "yürür; araç gerçek ağ paketi üretmez ve göndermez. Özellik uzayında geçerli bir örnek, gerçek trafikte üretilebilir "
        "olmak zorunda değildir.")
RENK = {"mlp": "#257de0", "cnn": "#f47230", "xgb": "#00b894"}
METIN, IKINCIL, IZGARA = "#1f1f1f", "#5c5c5c", "#e6e6e6"
OLCULER = ["kacis_%", "gecerli_kacis_%", "gecerli_%", "kirpilan_%", "L0", "L2", "Linf"]


def ozetle(kosular: pd.DataFrame) -> pd.DataFrame:
    anahtar = ["saldiri", "model", "seviye", "parametreler"]
    satirlar = []
    for k, g in kosular.groupby(anahtar, sort=False):
        r = dict(zip(anahtar, k))
        r["tekrar"] = int(g.split_seed.nunique())
        for o in OLCULER:
            if o not in g or g[o].isna().all():
                continue
            x = g[o].dropna().to_numpy(float)
            r[f"{o}_ort"] = float(x.mean())
            r[f"{o}_ss"] = float(x.std(ddof=1)) if len(x) > 1 else 0.0
            if o == "gecerli_kacis_%" and len(x) > 1:
                r[f"{o}_ga_alt"], r[f"{o}_ga_ust"] = bootstrap_ga(x, n_tekrar=5000)
        satirlar.append(r)
    return pd.DataFrame(satirlar)


def _grafik(oz: pd.DataFrame, seviye_sirasi: list[str], dosya: Path, baslik: str) -> None:
    """Birincil ölçü (analiz planı): birleşik geçerli kaçış. Daire = beyaz kutu (birlesik), elmas = aktarım (birlesik_aktarim_*).
    Birleşik satır yoksa (eski deneyler) tek saldırı satırları gösterilir. Saldırı yapılandırması olan seviyeler (*_onarimli) çizilmez."""
    birlesik = oz[oz.saldiri.str.startswith("birlesik")]
    veri = birlesik if len(birlesik) else oz
    seviye_sirasi = [s for s in seviye_sirasi if not s.endswith("_onarimli") and s in set(veri.seviye)]
    modeller = [m for m in ("mlp", "cnn", "xgb") if m in set(veri.model)]
    seriler = [(m, sal) for m in modeller for sal in sorted(set(veri[veri.model == m].saldiri))]
    fig, ax = plt.subplots(figsize=(8, 4), dpi=200)
    x = np.arange(len(seviye_sirasi))
    gen = 0.8 / max(len(seriler), 1)
    for i, (m, sal) in enumerate(seriler):
        g = veri[(veri.model == m) & (veri.saldiri == sal)].set_index("seviye").reindex(seviye_sirasi)
        y = g["gecerli_kacis_%_ort"].to_numpy(float)
        lo = g["gecerli_kacis_%_ga_alt"].to_numpy(float) if "gecerli_kacis_%_ga_alt" in g else np.full(len(g), np.nan)
        hi = g["gecerli_kacis_%_ga_ust"].to_numpy(float) if "gecerli_kacis_%_ga_ust" in g else np.full(len(g), np.nan)
        xi = x - 0.4 + gen * (i + 0.5)
        aktarim = "aktarim" in sal
        etiket = m.upper() + (" (MLP'den aktarım)" if aktarim else (" (beyaz kutu)" if m != "xgb" else ""))
        ax.scatter(xi, y, s=40, color=RENK[m], marker="D" if aktarim else "o", label=etiket,
                   edgecolor="none", zorder=3)
        ok = np.isfinite(lo) & np.isfinite(hi)
        ax.vlines(xi[ok], lo[ok], hi[ok], color=RENK[m], linewidth=2, zorder=2)
    ax.set_xticks(x)
    ax.set_xticklabels(seviye_sirasi, fontsize=9, color=METIN)
    ax.set_ylabel("Geçerli kaçış (%)", fontsize=9, color=IKINCIL)
    ax.tick_params(colors=IKINCIL, labelsize=8)
    ax.grid(axis="y", color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        ax.spines[k].set_color(IZGARA)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax.set_title(baslik, loc="left", fontsize=10, color=METIN)
    fig.tight_layout()
    fig.savefig(dosya, facecolor="white")
    plt.close(fig)


def _tablo_html(df: pd.DataFrame) -> str:
    tablo = df.to_html(index=False, float_format=lambda v: f"{v:.3f}", na_rep="—", border=0, classes="t", escape=True)
    return f"<div class='tablo'>{tablo}</div>"


def rapor_uret(klasor: Path, seviye_sirasi: list[str] | None = None) -> Path:
    klasor = Path(klasor)
    kosular = pd.read_csv(klasor / "kosular.csv")
    oz = ozetle(kosular)
    oz.to_csv(klasor / "ozet.csv", index=False)
    temiz = pd.read_csv(klasor / "temiz.csv") if (klasor / "temiz.csv").exists() else pd.DataFrame()
    t_oz = pd.DataFrame()
    if len(temiz):
        t_oz = temiz.groupby("model")[["accuracy", "precision", "recall", "f1", "fpr"]].agg(["mean", "std"])
        t_oz.columns = [f"{a}_{b}" for a, b in t_oz.columns]
        t_oz = t_oz.reset_index()
        t_oz.to_csv(klasor / "temiz_ozet.csv", index=False)
    seviye_sirasi = seviye_sirasi or list(dict.fromkeys(kosular.seviye))
    grafikler = []
    for i_p, prm in enumerate(dict.fromkeys(oz.parametreler)):
        ad = "gecerli_kacis" + ("" if len(set(oz.parametreler)) == 1 else f"_{i_p + 1}")   # deterministik ad
        _grafik(oz[oz.parametreler == prm], seviye_sirasi, klasor / f"{ad}.png",
                f"Birleşik geçerli kaçış — {klasor.name}" + ("" if prm == "{}" else f" — {prm}"))
        grafikler.append((prm, f"{ad}.png"))
    cfg = (klasor / "deney.yaml").read_text(encoding="utf-8") if (klasor / "deney.yaml").exists() else ""
    gorunen = ["saldiri", "model", "seviye", "parametreler", "tekrar", "kacis_%_ort", "kacis_%_ss",
               "gecerli_kacis_%_ort", "gecerli_kacis_%_ss", "gecerli_kacis_%_ga_alt", "gecerli_kacis_%_ga_ust",
               "gecerli_%_ort", "L0_ort", "L2_ort", "Linf_ort"]
    govde = [f"<h1>ncaudit raporu — {html.escape(klasor.name)}</h1>",
             f"<p class='etik'>{html.escape(ETIK)}</p>",
             "<h2>Temiz performans (test)</h2>", _tablo_html(t_oz) if len(t_oz) else "<p>—</p>",
             "<h2>Saldırı altında (tekrarlar üzerinden ortalama ± ss; %95 bootstrap GA)</h2>",
             _tablo_html(oz[[c for c in gorunen if c in oz.columns]])]
    for prm, f in grafikler:
        govde.append(f"<figure><img src='{f}' alt='Geçerli kaçış, {html.escape(prm)}'><figcaption>"
                     f"Parametreler: {html.escape(prm)}. Birleşik geçerli kaçış (birincil ölçü). Daire: beyaz kutu; elmas: MLP'den aktarım. "
                     "Dikey çizgi: %95 bootstrap GA (tekrarlar)."
                     "</figcaption></figure>")
    govde += ["<h2>Deney yapılandırması</h2>", f"<pre>{html.escape(cfg)}</pre>",
              "<p class='not'>Ayrıntılı koşular: kosular.csv · özet: ozet.csv · temiz: temiz_ozet.csv</p>"]
    stil = ("body{font-family:system-ui,sans-serif;max-width:1100px;margin:2rem auto;color:#1f1f1f;line-height:1.45}"
            ".tablo{overflow-x:auto;margin:.5rem 0 1.5rem}table.t{border-collapse:collapse;font-size:12px}"
            "table.t th,table.t td{padding:4px 8px;border-bottom:1px solid #e6e6e6;text-align:right}"
            "table.t th{background:#f6f6f6}.etik{background:#fff6e5;padding:.6rem 1rem;border-left:4px solid #f2a600}"
            "img{max-width:100%}pre{background:#f6f6f6;padding:1rem;overflow:auto}.not{color:#5c5c5c}")
    sayfa = (f"<!doctype html><html lang='tr'><head><meta charset='utf-8'><meta name='viewport' "
             f"content='width=device-width,initial-scale=1'><title>ncaudit — {html.escape(klasor.name)}</title>"
             f"<style>{stil}</style></head><body>{''.join(govde)}</body></html>")
    (klasor / "rapor.html").write_text(sayfa, encoding="utf-8")
    return klasor / "rapor.html"
