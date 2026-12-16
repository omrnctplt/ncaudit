"""İP9: bitirme raporunun Ek B tablolarını sonuç CSV'lerinden üretir (elle sayı aktarımı yok).

Girdiler : results/ip5_{unsw,ctu}_ana/{temiz.csv,ozet.csv}, results/ip6_analiz/{birincil,eski_durdurma,eski_k2_birincil,
           duyarlilik_val,kesifsel_test}/, results/ip7_analiz/farklar.csv
Çıktı    : docs/report_appendix_b.md (İngilizce, rapora ek)
Kullanım : .\\.venv\\Scripts\\python.exe -X utf8 scripts\\ip9_rapor_tablolari.py
"""
import json
from pathlib import Path

import pandas as pd

R = Path("results")
A = R / "ip6_analiz"
VERI = {"UNSW": "UNSW-NB15", "CTU": "CTU-13"}
MODEL = {"mlp": "MLP", "cnn": "1D-CNN", "xgb": "XGBoost"}
SEV = ["K0", "K1", "K_generic", "K2"]


def tablo(basliklar, satirlar):
    s = ["| " + " | ".join(basliklar) + " |", "|" + "---|" * len(basliklar)]
    s += ["| " + " | ".join(str(x) for x in r) + " |" for r in satirlar]
    return "\n".join(s)


def test_ad(t):
    t = t.replace("UNSW", "UNSW-NB15").replace("CTU", "CTU-13").replace("CNN", "1D-CNN")
    return t.replace("(", " (").replace(",", ", ")


out = ["# Appendix B. Detailed Results", "",
       "All tables in this appendix are generated directly from the result files of the experiments. "
       "Rates are valid evasion rates in percent; differences are in percentage points.", ""]

# B1 temiz metrikler
out += ["## B.1 Clean test performance", "",
        "Mean ± standard deviation over 10 data-split seeds.", ""]
sat = []
for v, klasor in [("UNSW", "ip5_unsw_ana"), ("CTU", "ip5_ctu_ana")]:
    t = pd.read_csv(R / klasor / "temiz.csv")
    for m in ["mlp", "cnn", "xgb"]:
        d = t[t.model == m]
        f = lambda c: f"{d[c].mean():.3f} ± {d[c].std(ddof=1):.3f}"  # noqa: E731
        sat.append([VERI[v], MODEL[m], f("precision"), f("recall"), f("f1"), f("fpr")])
out += [tablo(["Dataset", "Model", "Precision", "Recall", "F1", "FPR"], sat), ""]

# B2 tohum başına
b = pd.read_csv(A / "birincil" / "betimsel.csv")
out += ["## B.2 Valid evasion rate per seed (white-box models)", ""]
sat = []
for _, r in b.iterrows():
    tb = json.loads(r.tohum_basina)
    sat.append([VERI[r.veri], MODEL[r.model], r.seviye] + [f"{tb[str(i)]:.1f}" for i in range(1, 11)]
               + [f"{r.ort:.1f}", f"{r.medyan:.1f}"])
out += [tablo(["Dataset", "Model", "Level"] + [f"s{i}" for i in range(1, 11)] + ["Mean", "Median"], sat), ""]

# B3 aktarım
k = pd.read_csv(A / "birincil" / "aktarim.csv")
out += ["## B.3 Transfer attacks from the MLP", "",
        "Mean over 10 seeds. The last column counts the seeds in which K1 > K_generic > K2 holds.", ""]
sat = [[VERI[r.veri], MODEL[r.hedef]] + [f"{r[f'ort_{s}']:.1f}" for s in SEV] + [f"{r['sira_K1>Kg>K2_tohum']}/10"]
       for _, r in k.iterrows()]
out += [tablo(["Dataset", "Target", "K0", "K1", "K_generic", "K2", "Ordering holds"], sat), ""]

# B4 sapma boyutları
out += ["## B.4 Size of the perturbation (white-box PGD)", "",
        "Means over 10 seeds, computed on the scaled feature space over all model inputs (one-hot columns included). "
        "L0 is the number of changed inputs. L∞ can exceed ε = 0.15 because features recomputed by repair "
        "(for example rate and mean packet size) are not limited by the ε-ball.", ""]
sat = []
for v, klasor in [("UNSW", "ip5_unsw_ana"), ("CTU", "ip5_ctu_ana")]:
    o = pd.read_csv(R / klasor / "ozet.csv")
    o = o[o.saldiri == "pgd"]
    for m in ["mlp", "cnn"]:
        for s in SEV:
            r = o[(o.model == m) & (o.seviye == s)]
            if r.empty:
                continue
            r = r.iloc[0]
            sat.append([VERI[v], MODEL[m], s, f"{r.L0_ort:.1f}", f"{r.L2_ort:.3f}", f"{r.Linf_ort:.3f}"])
out += [tablo(["Dataset", "Model", "Level", "L0", "L2", "L∞"], sat), ""]

# B5 testler: üç sürüm + duyarlılık
out += ["## B.5 The eight pre-registered tests in each version", "",
        "Hodges–Lehmann estimate of the paired difference with 95% confidence interval; Holm-adjusted p-value. "
        "Version 1: original stopping rule (search stopped at the first evasion, valid or not). "
        "Version 2: corrected stopping rule, before the UNSW-NB15 K2 validator fix. "
        "Version 3: final (primary) results. See Appendix A for the deviations.", ""]
sur = {"Version 1": "eski_durdurma", "Version 2": "eski_k2_birincil", "Version 3 (primary)": "birincil"}
d = {ad: pd.read_csv(A / k / "testler.csv").set_index("test") for ad, k in sur.items()}
sat = []
for t in d["Version 3 (primary)"].index:
    hucre = []
    for ad in sur:
        r = d[ad].loc[t]
        hucre.append(f"{r.HL_fark:.2f} [{r.HL_ga_alt:.2f}, {r.HL_ga_ust:.2f}], p={r.p_holm:.4f}")
    sat.append([test_ad(t)] + hucre)
out += [tablo(["Test"] + list(sur), sat), ""]

out += ["## B.6 Sensitivity analyses of the eight tests", "",
        "Pre-registered: seeds flagged by the validation rule excluded (only CTU-13 1D-CNN seed 10). "
        "Exploratory: CTU-13 1D-CNN seeds 3 and 10 excluded (selection based on a test metric). "
        "On UNSW-NB15 the rule flagged all seeds (Appendix A, deviation 3); no seed was excluded, so the UNSW-NB15 rows "
        "repeat the primary analysis.", ""]
sur2 = {"Primary": "birincil", "Pre-registered sensitivity": "duyarlilik_val", "Exploratory": "kesifsel_test"}
d2 = {ad: pd.read_csv(A / k / "testler.csv").set_index("test") for ad, k in sur2.items()}
sat = []
for t in d2["Primary"].index:
    hucre = []
    for ad in sur2:
        r = d2[ad].loc[t]
        hucre.append(f"{r.HL_fark:.2f} (n={int(r.n)}, p={r.p_holm:.4f}, {'sig.' if r.reddedildi else 'n.s.'})")
    sat.append([test_ad(t)] + hucre)
out += [tablo(["Test"] + list(sur2), sat), ""]

# B7 2x2
f2 = pd.read_csv(R / "ip7_analiz" / "farklar.csv")
cev = {"kural | bütçe yok": "Rules, without budget", "kural | β = 2": "Rules, with β = 2",
       "bütçe | genel kurallar": "Budget, with generic rules", "bütçe | NIDS kuralları": "Budget, with NIDS rules",
       "etkileşim": "Interaction", "toplam": "Total (K_generic − K2)"}
out += ["## B.7 Rule set × budget (exploratory, MLP)", "",
        "Hodges–Lehmann estimate [95% CI] and seed signs (+/0/−). No p-values were computed.", ""]
sat = []
for _, r in f2.iterrows():
    ad = r.fark.split(" (")[0]
    sat.append([VERI[r.veri], cev.get(ad, ad), f"{r.HL:.2f} [{r.GA_alt:.2f}, {r.GA_ust:.2f}]",
                f"{r['isaret_+']}/{r.isaret_0}/{r['isaret_-']}"])
out += [tablo(["Dataset", "Effect", "HL [95% CI]", "Signs"], sat), ""]

# B8 doyum
dy = pd.read_csv(A / "birincil" / "doyum.csv")
out += ["## B.8 Saturation test (MLP, one seed)", ""]
sat = [[VERI[r.veri], r.seviye, f"{r.taban_50x5:.1f}", f"{r.doyum_200x10:.1f}", f"{r.artis:+.1f}",
        "yes" if r["doymus(<1 puan)"] else "no"] for _, r in dy.iterrows()]
out += [tablo(["Dataset", "Level", "50 steps × 5", "200 steps × 10", "Change", "Saturated"], sat), ""]

# B9 tek sıralı ayrıştırma (Ek A'daki söz)
ba = pd.read_csv(A / "birincil" / "beta_ayristirma.csv")
out += ["## B.9 Single-order decomposition (supplement)", "",
        "Rule part = K_generic − K2 at unlimited β; budget part = K2 at unlimited β − K2 at β = 2 (MLP, means over 10 seeds). "
        "The two terms come from different sets of attack outputs and the result depends on the order; "
        "Section 6.5 of the report uses the 2×2 design instead.", ""]
sat = [[VERI[r.veri], f"{r['kural_kismi(Kg-K2inf)']:.2f}", f"{r['butce_kismi(K2inf-K2ana)']:.2f}",
        f"{r.kural_HL:.2f} {r.kural_HL_ga}"] for _, r in ba.iterrows()]
out += [tablo(["Dataset", "Rule part", "Budget part", "Rule part, HL [95% CI]"], sat), ""]

Path("docs/report_appendix_b.md").write_text("\n".join(out), encoding="utf-8")
print("docs/report_appendix_b.md yazıldı")
