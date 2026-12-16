"""İstatistik yardımcıları: eşleştirilmiş tek yönlü Wilcoxon, Holm düzeltmesi, bootstrap güven aralığı, eşleştirilmiş etki büyüklüğü.

Tasarım (önceki çalışma kararlarıyla uyumlu): tekrarlar = bölme tohumları; aynı tohumdaki iki seviye eşleştirilmiş gözlemdir.
Not: n tekrarla tek yönlü kesin Wilcoxon'un ulaşabileceği en küçük p = 1 / 2^n (n = 5 → 0,031; n = 10 → 0,00098).
"""
from __future__ import annotations

import numpy as np
from scipy import stats

__all__ = ["wilcoxon_tek_yonlu", "holm", "bootstrap_ga", "eslestirilmis_etki", "hodges_lehmann"]


def wilcoxon_tek_yonlu(a, b, alternatif: str = "greater") -> dict:
    """H1: a > b (alternatif='greater') ya da a < b ('less'). Eşleştirilmiş; sıfır farklar 'wilcox' yöntemiyle atılır.
    Küçük n'de kesin dağılım kullanılır (scipy 'auto')."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape or a.ndim != 1:
        raise ValueError("a ve b aynı uzunlukta tek boyutlu olmalı")
    d = a - b
    if np.allclose(d, 0):
        return {"n": len(d), "istatistik": np.nan, "p": 1.0, "not": "tüm farklar sıfır"}
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("Wilcoxon girdisinde NaN/sonsuz var (eksik koşu?)")
    r = stats.wilcoxon(a, b, alternative=alternatif, zero_method="wilcox")
    return {"n": len(d), "n_etkin": int((d != 0).sum()), "istatistik": float(r.statistic), "p": float(r.pvalue)}


def holm(p_degerleri: dict[str, float], alfa: float = 0.05) -> dict[str, dict]:
    """Holm–Bonferroni: ailedeki p'ler küçükten büyüğe; i. sıradaki için eşik alfa / (m − i). Düzeltilmiş p monoton."""
    if any(not np.isfinite(v) for v in p_degerleri.values()):
        raise ValueError(f"Holm: NaN p değeri var: {p_degerleri}")
    adlar = sorted(p_degerleri, key=lambda k: p_degerleri[k])
    m = len(adlar)
    sonuc, onceki, reddet_devam = {}, 0.0, True
    for i, ad in enumerate(adlar):
        p = p_degerleri[ad]
        duz = min(1.0, max(onceki, (m - i) * p))
        onceki = duz
        esik = alfa / (m - i)
        reddet = reddet_devam and p <= esik
        reddet_devam = reddet
        sonuc[ad] = {"p": p, "p_holm": duz, "esik": esik, "reddedildi": reddet}
    return sonuc


def bootstrap_ga(x, istatistik=np.mean, n_tekrar: int = 10000, guven: float = 0.95, seed: int = 0) -> tuple[float, float]:
    """Yüzdelik bootstrap güven aralığı."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_tekrar, len(x)))
    dagilim = np.apply_along_axis(istatistik, 1, x[idx])
    a = (1 - guven) / 2
    return float(np.quantile(dagilim, a)), float(np.quantile(dagilim, 1 - a))


def eslestirilmis_etki(a, b) -> dict:
    """Eşleştirilmiş farkın ortalaması, ss'si ve rank-biserial korelasyon (Wilcoxon'un etki büyüklüğü)."""
    d = np.asarray(a, float) - np.asarray(b, float)
    d = d[d != 0]
    if len(d) == 0:
        return {"ort_fark": 0.0, "ss_fark": 0.0, "rank_biserial": 0.0}
    r = stats.rankdata(np.abs(d))
    rb = (r[d > 0].sum() - r[d < 0].sum()) / r.sum()
    dd = np.asarray(a, float) - np.asarray(b, float)
    return {"ort_fark": float(dd.mean()), "ss_fark": float(dd.std(ddof=1)) if len(dd) > 1 else 0.0,
            "rank_biserial": float(rb)}


def hodges_lehmann(a, b, guven: float = 0.95) -> dict:
    """Eşleştirilmiş farkın Hodges–Lehmann kestirimi (Walsh ortalamalarının medyanı) ve Wilcoxon'a dayalı kesin güven aralığı.
    Güven aralığı: sıralı Walsh ortalamalarından k. ve (M+1−k). değer; k, kesin işaretli sıra dağılımının alt kritik değerinden."""
    d = np.asarray(a, float) - np.asarray(b, float)
    n = len(d)
    w = np.sort(np.array([(d[i] + d[j]) / 2 for i in range(n) for j in range(i, n)]))
    M = len(w)
    hl = float(np.median(w))
    # kesin dağılım: T+ için P(T+ <= t); 2^n alt küme sayımı (n <= 20 için uygun)
    sayim = np.zeros(n * (n + 1) // 2 + 1)
    sayim[0] = 1
    for r in range(1, n + 1):
        sayim[r:] = sayim[r:] + sayim[:-r].copy() if r < len(sayim) else sayim[r:]
    kum = np.cumsum(sayim) / 2 ** n
    alfa2 = (1 - guven) / 2
    k = int(np.searchsorted(kum, alfa2, side="right"))      # P(T+ <= k-1) <= alfa/2 olan en büyük k
    k = max(k, 1)
    return {"hl": hl, "ga_alt": float(w[k - 1]), "ga_ust": float(w[M - k]), "n": n,
            "gercek_guven": float(1 - 2 * kum[k - 1]) if k - 1 < len(kum) else float("nan")}
