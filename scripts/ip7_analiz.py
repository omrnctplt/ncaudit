"""2×2 keşifsel ayrıştırma (kurallar × göreli bütçe) — docs/analiz_plani.md değişiklik kaydı 2026-11-30. Betimsel; p değeri yok.

Hücreler (MLP, birleşik skor, aynı saldırı çıktı kümesi):
  K_generic (kural: genel, bütçe yok)      K_generic_butce (kural: genel, β = 2)
  K2_butcesiz (kural: NIDS, bütçe yok)      K2 (kural: NIDS, β = 2)
Farklar (her biri HL + %95 GA + tohum işaretleri):
  kural etkisi | bütçe yok : K_generic − K2_butcesiz        kural etkisi | β = 2 : K_generic_butce − K2
  bütçe etkisi | genel     : K_generic − K_generic_butce    bütçe etkisi | NIDS  : K2_butcesiz − K2
  etkileşim                : (K_generic_butce − K2) − (K_generic − K2_butcesiz)

Kullanım: .\\.venv\\Scripts\\python.exe -X utf8 scripts\\ip7_analiz.py
"""
import json
from pathlib import Path

import pandas as pd

from ncaudit.stats import hodges_lehmann

DENEY = {"UNSW": "ip7_2x2_unsw", "CTU": "ip7_2x2_ctu"}
ANA = {"UNSW": "ip5_unsw_ana", "CTU": "ip5_ctu_ana"}
HUCRE = ["K_generic", "K_generic_butce", "K2_butcesiz", "K2"]


def _tablo(deney: str) -> pd.DataFrame:
    k = pd.read_csv(Path("results") / deney / "kosular.csv")
    k = k[(k.saldiri == "birlesik") & (k.model == "mlp")]
    t = k.pivot_table(index="split_seed", columns="seviye", values="gecerli_kacis_%", aggfunc="first")
    if k.duplicated(["split_seed", "seviye"]).any():
        raise RuntimeError(f"{deney}: yinelenen satır")
    return t


def _fark(ad: str, x: pd.Series) -> dict:
    hl = hodges_lehmann(x.to_numpy(float), 0 * x.to_numpy(float))
    return {"fark": ad, "ort": x.mean(), "medyan": x.median(), "HL": hl["hl"], "GA_alt": hl["ga_alt"], "GA_ust": hl["ga_ust"],
            "isaret_+": int((x > 0).sum()), "isaret_0": int((x == 0).sum()), "isaret_-": int((x < 0).sum())}


def main() -> None:
    out = Path("results/ip7_analiz")
    out.mkdir(parents=True, exist_ok=True)
    hucre, fark, karsi = [], [], []
    for d, deney in DENEY.items():
        t = _tablo(deney)
        if len(t) != 10 or t[HUCRE].isna().any().any():
            raise RuntimeError(f"{d}: eksik hücre (n = {len(t)})")
        for h in HUCRE + ["K1"]:
            hucre.append({"veri": d, "seviye": h, "ort": t[h].mean(), "ss": t[h].std(ddof=1), "medyan": t[h].median(),
                          "min": t[h].min(), "max": t[h].max(),
                          "tohum_basina": json.dumps({int(i): round(float(v), 2) for i, v in t[h].items()})})
        F = {"kural | bütçe yok (Kg − K2_butcesiz)": t.K_generic - t.K2_butcesiz,
             "kural | β = 2 (Kg_butce − K2)": t.K_generic_butce - t.K2,
             "bütçe | genel kurallar (Kg − Kg_butce)": t.K_generic - t.K_generic_butce,
             "bütçe | NIDS kuralları (K2_butcesiz − K2)": t.K2_butcesiz - t.K2,
             "etkileşim (kural|β=2 − kural|bütçe yok)": (t.K_generic_butce - t.K2) - (t.K_generic - t.K2_butcesiz),
             "toplam (Kg − K2)": t.K_generic - t.K2}
        for ad, x in F.items():
            fark.append({"veri": d, **_fark(ad, x)})
        # ana deneyle karşılaştırma (saldırı kümesi farklı: ana deneyde K0 ve (UNSW'de) K2_butcesiz/Kg_butce yok)
        f_ana = Path("results") / ANA[d] / "kosular.csv"
        if not f_ana.exists():
            print(f"[uyarı] {f_ana} yok; ana deneyle karşılaştırma atlandı ({d})")
            continue
        a = pd.read_csv(f_ana)
        a = a[(a.saldiri == "birlesik") & (a.model == "mlp")].pivot_table(index="split_seed", columns="seviye",
                                                                            values="gecerli_kacis_%", aggfunc="first")
        for h in ["K1", "K_generic", "K2"]:
            dx = t[h] - a[h].reindex(t.index)
            karsi.append({"veri": d, "seviye": h, "ana_ort": a[h].mean(), "2x2_ort": t[h].mean(), "fark_ort": dx.mean(),
                          "fark_min": dx.min(), "fark_max": dx.max()})
    H, Fk, K = pd.DataFrame(hucre), pd.DataFrame(fark), pd.DataFrame(karsi)
    H.to_csv(out / "hucreler.csv", index=False)
    Fk.to_csv(out / "farklar.csv", index=False)
    K.to_csv(out / "ana_deneyle_karsilastirma.csv", index=False)
    pd.set_option("display.width", 250)
    print("Hücreler:\n", H.drop(columns="tohum_basina").round(2).to_string(index=False))
    print("\nFarklar (HL, %95 GA, işaret +/0/−):\n", Fk.round(2).to_string(index=False))
    print("\nAna deneyle karşılaştırma:\n", K.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
