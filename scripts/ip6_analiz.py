"""İP6: ön kayıtlı analiz (docs/analiz_plani.md) — 8 tek yönlü Wilcoxon testi + Holm, etki büyüklükleri, betimsel tablolar.

Birincil ölçü: BİRLEŞİK geçerli kaçış (kosular.csv, saldiri == "birlesik"), 10 bölme tohumu, eşleştirilmiş.
  T1(d,m): K1 > K_generic      T2(d,m): K_generic > K2      d ∈ {UNSW, CTU}, m ∈ {MLP, CNN}
Ek (değişiklik kaydı 2026-11-28): iki modlu hücreler için tohum başına dağılım ve işaret sayıları; β ayrıştırması (betimsel);
duyarlılık analizi (--haric ile tohum dışlama; val kuralı ya da keşifsel test-tabanlı dışlama).

Kullanım:
  .\\.venv\\Scripts\\python.exe -X utf8 scripts\\ip6_analiz.py                                  # birincil
  .\\.venv\\Scripts\\python.exe -X utf8 scripts\\ip6_analiz.py --haric ctu:cnn:3,10 --etiket kesifsel_test
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ncaudit.stats import eslestirilmis_etki, hodges_lehmann, holm, wilcoxon_tek_yonlu

VERI = {"UNSW": "ip5_unsw_ana", "CTU": "ip5_ctu_ana"}
BETA = {"UNSW": "ip5_unsw_beta", "CTU": "ip5_ctu_beta"}
DOYUM = {"UNSW": ("ip5_doyum_unsw_taban", "ip5_doyum_unsw_doyum"), "CTU": ("ip5_doyum_ctu_taban", "ip5_doyum_ctu_doyum")}
SEVIYELER = ["K0", "K1", "K_generic", "K2"]
KOK = Path("results")


def _tablo(deney: str, saldiri: str) -> pd.DataFrame:
    k = pd.read_csv(KOK / deney / "kosular.csv")
    k = k[k.saldiri == saldiri]
    t = k.pivot_table(index=["model", "split_seed"], columns="seviye", values="gecerli_kacis_%", aggfunc="first")
    if t.index.duplicated().any():
        raise RuntimeError(f"{deney}: yinelenen (model, tohum) satırı")
    return t


def _haric_coz(s: str | None) -> dict:
    """'ctu:cnn:3,10;unsw:mlp:2' → {('CTU','cnn'): {3,10}, ...}"""
    out = {}
    for parca in filter(None, (s or "").split(";")):
        d, m, t = parca.split(":")
        out[(d.upper(), m)] = {int(x) for x in t.split(",") if x}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--haric", default=None, help="duyarlılık: dışlanacak tohumlar, ör. ctu:cnn:3,10")
    ap.add_argument("--etiket", default="birincil")
    ap.add_argument("--out", type=Path, default=Path("results/ip6_analiz"))
    ap.add_argument("--kok", type=Path, default=Path("results"), help="deney klasörlerinin kökü (ör. results/ip5_eski_durdurma)")
    arg = ap.parse_args()
    global KOK
    KOK = arg.kok
    out = arg.out / arg.etiket
    out.mkdir(parents=True, exist_ok=True)
    haric = _haric_coz(arg.haric)

    # ---------- 8 test ----------
    testler, pler, betimsel = [], {}, []
    for d, deney in VERI.items():
        t = _tablo(deney, "birlesik")
        for m in ("mlp", "cnn"):
            g = t.loc[m]
            g = g[~g.index.isin(haric.get((d, m), set()))]
            if g[["K1", "K_generic", "K2"]].isna().any().any():
                raise RuntimeError(f"{d} {m}: eksik değer {g.isna().sum().to_dict()}")
            if arg.etiket == "birincil" and len(g) != 10:
                raise RuntimeError(f"{d} {m}: birincil analizde n = {len(g)} (10 bekleniyordu)")
            for ad, (ust, alt) in {"T1": ("K1", "K_generic"), "T2": ("K_generic", "K2")}.items():
                a, b = g[ust].to_numpy(float), g[alt].to_numpy(float)
                w = wilcoxon_tek_yonlu(a, b, "greater")
                hl = hodges_lehmann(a, b)
                e = eslestirilmis_etki(a, b)
                anahtar = f"{ad}({d},{m.upper()})"
                pler[anahtar] = w["p"]
                fark = a - b
                testler.append({"test": anahtar, "hipotez": f"{ust} > {alt}", "n": w["n"], "n_etkin": w.get("n_etkin", 0),
                                "W+": w["istatistik"], "p": w["p"],
                                f"ort_{ust}": a.mean(), f"ss_{ust}": a.std(ddof=1), f"ort_{alt}": b.mean(), f"ss_{alt}": b.std(ddof=1),
                                "HL_fark": hl["hl"], "HL_ga_alt": hl["ga_alt"], "HL_ga_ust": hl["ga_ust"],
                                "HL_gercek_guven": hl["gercek_guven"], "rank_biserial": e["rank_biserial"],
                                "isaret_+": int((fark > 0).sum()), "isaret_0": int((fark == 0).sum()),
                                "isaret_-": int((fark < 0).sum()), "tohumlar": ",".join(map(str, g.index))})
            for lv in SEVIYELER:
                x = g[lv].to_numpy(float)
                betimsel.append({"veri": d, "model": m, "seviye": lv, "n": len(x), "ort": x.mean(), "ss": x.std(ddof=1),
                                 "medyan": np.median(x), "min": x.min(), "max": x.max(), "n_gt50": int((x > 50).sum()),
                                 "tohum_basina": json.dumps({int(i): round(float(v), 2) for i, v in g[lv].items()})})
    h = holm(pler)
    for r in testler:
        r.update({k: h[r["test"]][k] for k in ("p_holm", "esik", "reddedildi")})
    T = pd.DataFrame(testler)
    T.to_csv(out / "testler.csv", index=False)
    pd.DataFrame(betimsel).to_csv(out / "betimsel.csv", index=False)

    # ---------- modeller arası tutarlılık (ön kayıtlı ölçüt) ----------
    tutarlilik = {d: bool(T[T.test.str.contains(f"\\({d},")].reddedildi.all()) for d in VERI}

    # ---------- aktarım (betimsel; alt sınır) ----------
    akt = []
    for d, deney in VERI.items():
        t = _tablo(deney, "birlesik_aktarim_mlp")
        for m in sorted(set(t.index.get_level_values(0))):
            g = t.loc[m]
            g = g[~g.index.isin(haric.get((d, m), set()))]
            sira = (g.K1 > g.K_generic) & (g.K_generic > g.K2)
            akt.append({"veri": d, "hedef": m, "n": len(g), "sira_K1>Kg>K2_tohum": int(sira.sum()),
                        "K1>Kg_tohum": int((g.K1 > g.K_generic).sum()), "Kg>K2_tohum": int((g.K_generic > g.K2).sum()),
                        "medyan_fark_K1-Kg": float((g.K1 - g.K_generic).median()),
                        "medyan_fark_Kg-K2": float((g.K_generic - g.K2).median()),
                        **{f"ort_{lv}": float(g[lv].mean()) for lv in SEVIYELER}})
    pd.DataFrame(akt).to_csv(out / "aktarim.csv", index=False)

    # ---------- β ayrıştırması (MLP; betimsel) ----------
    beta = []
    for d in VERI:
        k = pd.read_csv(KOK / BETA[d] / "kosular.csv")
        k = k[(k.saldiri == "birlesik") & (k.model == "mlp")]
        bt = k.pivot_table(index="split_seed", columns="parametreler", values="gecerli_kacis_%", aggfunc="first")
        ana = _tablo(VERI[d], "birlesik").loc["mlp"]
        kol = {json.loads(c)["beta"]: c for c in bt.columns}
        inf = bt[kol[max(kol)]]
        r = {"veri": d, "K_generic": ana.K_generic.mean(), "K2_beta2_ana": ana.K2.mean()}
        for b_, c in sorted(kol.items()):
            r[f"K2_beta{b_:g}"] = bt[c].mean()
        r["kural_kismi(Kg-K2inf)"] = float((ana.K_generic - inf.reindex(ana.index)).mean())
        r["butce_kismi(K2inf-K2ana)"] = float((inf.reindex(ana.index) - ana.K2).mean())
        hk = hodges_lehmann(ana.K_generic.to_numpy(float), inf.reindex(ana.index).to_numpy(float))
        r.update({"kural_HL": hk["hl"], "kural_HL_ga": f"[{hk['ga_alt']:.2f}, {hk['ga_ust']:.2f}]"})
        beta.append(r)
    pd.DataFrame(beta).to_csv(out / "beta_ayristirma.csv", index=False)

    # ---------- doyum kontrolü ----------
    doy = []
    for d, (ta, do) in DOYUM.items():
        a, b = _tablo(ta, "birlesik").loc["mlp"].iloc[0], _tablo(do, "birlesik").loc["mlp"].iloc[0]
        for lv in a.index:
            if lv.endswith("_onarimli"):
                continue
            doy.append({"veri": d, "seviye": lv, "taban_50x5": a[lv], "doyum_200x10": b[lv], "artis": b[lv] - a[lv],
                        "doymus(<1 puan)": bool(b[lv] - a[lv] < 1)})
    pd.DataFrame(doy).to_csv(out / "doyum.csv", index=False)

    # ---------- K0 saldırı çıktılarının diğer seviyelere katkısı (denetim) ----------
    k0 = []
    for d, deney in VERI.items():
        for f in sorted((KOK / deney / "maskeler").glob("*_K0.npz")):
            z = np.load(f)
            for key in z.files:
                if key.endswith("|_yakalanan") or key.endswith("|K0"):
                    continue
                k0.append({"veri": d, "dosya": f.name, "anahtar": key, "gecerli_kacis_sayisi": int(z[key].sum())})
    K0 = pd.DataFrame(k0)
    K0.to_csv(out / "k0_katki.csv", index=False)

    # ---------- özet ----------
    satir = [f"# İP6 analiz — {arg.etiket}" + (f" (hariç: {arg.haric})" if arg.haric else ""), "",
             "| test | hipotez | n_etkin | p | p_holm | anlamlı | HL [%95 GA] | r_rb | işaret +/0/− |", "|---|---|---|---|---|---|---|---|---|"]
    for r in testler:
        satir.append(f"| {r['test']} | {r['hipotez']} | {r['n_etkin']} | {r['p']:.5f} | {r['p_holm']:.5f} | "
                     f"{'evet' if r['reddedildi'] else 'hayır'} | {r['HL_fark']:.2f} [{r['HL_ga_alt']:.2f}, {r['HL_ga_ust']:.2f}] | "
                     f"{r['rank_biserial']:.2f} | {r['isaret_+']}/{r['isaret_0']}/{r['isaret_-']} |")
    satir += ["", f"Modeller arası tutarlılık (4 testin 4'ü anlamlı): {tutarlilik}",
              f"K0 maskelerinin diğer seviyelere toplam katkısı: {int(K0.gecerli_kacis_sayisi.sum()) if len(K0) else 0} örnek "
              f"({len(K0)} anahtar)"]
    (out / "ozet.md").write_text("\n".join(satir), encoding="utf-8")
    print("\n".join(satir))
    print("\nβ ayrıştırması:\n", pd.DataFrame(beta).round(2).to_string(index=False))
    print("\nDoyum:\n", pd.DataFrame(doy).round(2).to_string(index=False))
    print("\nAktarım:\n", pd.DataFrame(akt).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
