"""M3.4 — CTU-13 YAML'ının TabularBench denetleyicisiyle satır satır çapraz doğrulanması.

1. ncaudit: configs/datasets/ctu13_neris.yaml yüklenir (CTU'ya özgü kod yok), veri hazırlanır.
2. Test satırlarından bilinçli olarak bozulmuş örnek kümesi üretilir (her bozulma türünden eşit sayıda):
   temiz, artir (değiştirilebilir sütunlara tamsayı ekleme), azalt, kesirli (tamsayı sütuna 0,5), degistirilemez,
   sinir (tablo üst sınırının üstü), iliski (max > sum yapacak biçimde yalnız max artırılır).
3. Aynı örnekler TabularBench'in ConstraintChecker'ına ayrı ortamda verilir (scripts/m3_ctu_tb_denetle.py).
4. Karşılaştırma: ncaudit K_generic_kod (TabularBench kodunun uyguladığı biçim) ↔ TabularBench; bileşen bileşen.
   K_generic (belgeye göre, dyn_min dahil) yalnız "azalma" bileşeninde farklı olmalı.

Kullanım (proje kökünden): .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\m3_ctu_capraz.py
Ara dosyalar data/processed/m3/ altına (git dışı), özet results/m3/m3_ctu_capraz.json'a yazılır.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from ncaudit.constraints.engine import ozellik_tablosu_oku, seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla

TURLER = ["temiz", "artir", "azalt", "kesirli", "degistirilemez", "sinir", "iliski",
          # denetim sonrası eklenen sınır durumları (iç denetim, 2026-11-28):
          "paket_1500", "paket_1501", "alt_sinir", "kucuk_kesir", "pkts0_bayt"]
PORTLAR = [1, 3, 8, 10, 21, 22, 25, 53, 80, 110, 123, 135, 138, 161, 443, 445, 993]


def bozulmus_kume(test: pd.DataFrame, sutunlar, mut, tipler, tablo, n_tur: int, seed: int):
    rng = np.random.default_rng(seed)
    secim = rng.choice(len(test), size=n_tur * len(TURLER), replace=False)
    orig = test.iloc[secim][sutunlar].reset_index(drop=True).astype(float)
    adv = orig.copy()
    tur = np.repeat(TURLER, n_tur)
    mut_adlar = [c for c, m in zip(sutunlar, mut) if m]
    int_mut = [c for c in mut_adlar if tipler[c] == "int"]
    imm = [c for c, m in zip(sutunlar, mut) if not m]
    max_adlar = [c for c in mut_adlar if "_max_" in c]
    for i, t in enumerate(tur):
        if t == "artir":
            for c in rng.choice(mut_adlar, size=5, replace=False):
                adv.at[i, c] = adv.at[i, c] + int(rng.integers(1, 100))
        elif t == "azalt":
            pozitif = [c for c in mut_adlar if adv.at[i, c] >= 1]
            for c in (rng.choice(pozitif, size=min(3, len(pozitif)), replace=False) if pozitif else []):
                adv.at[i, c] = adv.at[i, c] - 1
        elif t == "kesirli":
            c = rng.choice(int_mut)
            adv.at[i, c] = adv.at[i, c] + 0.5
        elif t == "degistirilemez":
            c = rng.choice(imm)
            adv.at[i, c] = adv.at[i, c] + 1
        elif t == "sinir":
            c = rng.choice(mut_adlar)
            adv.at[i, c] = float(tablo.at[c, "max"]) + 1
        elif t == "iliski":
            c = rng.choice(max_adlar)
            adv.at[i, c] = adv.at[i, c.replace("_max_", "_sum_")] + 1   # max > sum
        elif t in ("paket_1500", "paket_1501"):
            # giden ortalama paket boyunu tam sınıra / sınırın 1 bayt üstüne getir (pkts >= 1)
            e, port = rng.choice(["s", "d"]), rng.choice(PORTLAR)
            pk, by = f"pkts_out_sum_{e}_{port}", f"bytes_out_sum_{e}_{port}"
            adv.at[i, pk] = max(adv.at[i, pk], 1.0)
            adv.at[i, by] = (1500 if t == "paket_1500" else 1501) * adv.at[i, pk]
        elif t == "alt_sinir":
            c = rng.choice(mut_adlar)
            adv.at[i, c] = float(tablo.at[c, "min"]) - 1
        elif t == "kucuk_kesir":
            c = rng.choice(int_mut)
            adv.at[i, c] = adv.at[i, c] + 1e-6
        elif t == "pkts0_bayt":
            e, port = rng.choice(["s", "d"]), rng.choice(PORTLAR)
            adv.at[i, f"pkts_out_sum_{e}_{port}"] = 0.0
            adv.at[i, f"bytes_out_sum_{e}_{port}"] = adv.at[i, f"bytes_out_sum_{e}_{port}"] + 100
    return orig, adv, tur


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="configs/datasets/ctu13_neris.yaml")
    ap.add_argument("--tb-python", default=".venv-tabularbench/Scripts/python.exe")
    ap.add_argument("--ara", type=Path, default=Path("data/processed/m3"))
    ap.add_argument("--out", type=Path, default=Path("results/m3"))
    ap.add_argument("--n-tur", type=int, default=300)
    ap.add_argument("--seed", type=int, default=0)
    arg = ap.parse_args()
    arg.ara.mkdir(parents=True, exist_ok=True)
    arg.out.mkdir(parents=True, exist_ok=True)

    tanim = yukle(arg.yaml)
    v = veri_hazirla(tanim)
    tablo = ozellik_tablosu_oku(tanim)
    sutunlar = [c for c in v.train.columns if c != v.etiket]        # 757: window_timestamp dahil (TabularBench ile aynı)
    rapor = {"veri": v.istatistik, "girdi_ozellik": len(v.ozellikler), "denetlenen_sutun": len(sutunlar)}

    seviyeler = {s: seviye_kur(tanim, s, sutunlar, train=v.train[sutunlar], tablo=tablo) for s in tanim.seviyeler}
    rapor["iliski_kisiti_sayisi"] = {s: len(x.relations) for s, x in seviyeler.items()}
    rapor["degistirilebilir"] = {s: int(x.mutable.sum()) for s, x in seviyeler.items()}
    rapor["yalnizca_artirilabilir"] = {s: int(x.increase_only.sum()) for s, x in seviyeler.items()}

    temiz = {}
    for s, x in seviyeler.items():
        d = v.test[sutunlar].reset_index(drop=True)
        oz = x.denetle(d, d).ozet()
        temiz[s] = {k: int(val) for k, val in oz.items() if not k.startswith("iliski:")}
    rapor["temiz_test_ihlalleri"] = temiz

    kg = seviyeler["K_generic"]
    orig, adv, tur = bozulmus_kume(v.test, sutunlar, kg.mutable, kg.tipler, tablo, arg.n_tur, arg.seed)
    # temiz test verisinde zaten ilişki ihlal eden satırlar (orig = adv) — iki denetleyici bunlarda da aynı mı?
    d = v.test[sutunlar].reset_index(drop=True).astype(float)
    ihl = ~kg.denetle(d, d).gecerli
    if ihl.any():
        orig = pd.concat([orig, d[ihl]], ignore_index=True)
        adv = pd.concat([adv, d[ihl]], ignore_index=True)
        tur = np.concatenate([tur, np.repeat("temiz_ihlalli", int(ihl.sum()))])
    fo, fa, ft = arg.ara / "ctu_orig.csv", arg.ara / "ctu_adv.csv", arg.ara / "ctu_tb_sonuc.csv"
    orig.to_csv(fo, index=False)
    adv.to_csv(fa, index=False)
    p = subprocess.run([str(Path(arg.tb_python).resolve()), "-I", "-X", "utf8", "scripts/m3_ctu_tb_denetle.py",
                        "--orig", str(fo), "--adv", str(fa), "--out", str(ft)], capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"TabularBench tarafı hata verdi:\n{p.stderr[-3000:]}")
    print(p.stdout.strip())
    tb = pd.read_csv(ft)

    def bilesenler(seviye):
        t = seviyeler[seviye].denetle(orig, adv).tablo
        il = [c for c in t.columns if c.startswith("iliski:")]
        return pd.DataFrame({"iliski": ~t[il].any(axis=1), "sinir": ~t["sinir_disi"], "tip": ~t["tip_ihlali"],
                             "degistirilemez": ~t["izinsiz_degisim"], "azalma_yok": ~t["azalma"],
                             "gecerli": ~t.any(axis=1)})

    kod, belge = bilesenler("K_generic_kod"), bilesenler("K_generic")
    karsi = {}
    for b in ["iliski", "sinir", "tip", "degistirilemez"]:
        esit = (kod[b].to_numpy() == tb[f"tb_{b}"].to_numpy())
        karsi[b] = {"ayni_satir": int(esit.sum()), "farkli_satir": int((~esit).sum()),
                    "farkli_turler": pd.Series(tur[~esit]).value_counts().to_dict()}
    esit = kod["gecerli"].to_numpy() == tb["tb_gecerli"].to_numpy()
    karsi["toplam_gecerlilik"] = {"ayni_satir": int(esit.sum()), "farkli_satir": int((~esit).sum()),
                                  "farkli_turler": pd.Series(tur[~esit]).value_counts().to_dict()}
    rapor["K_generic_kod_vs_TabularBench"] = karsi
    rapor["TabularBench_bilesen_dagilimi"] = {b: {"True": int(tb[f"tb_{b}"].sum()), "False": int((~tb[f"tb_{b}"]).sum())}
                                              for b in ["iliski", "sinir", "tip", "degistirilemez", "gecerli"]}
    rapor["ihlal_edilen_iliski_sayisi"] = {
        "toplam_iliski": len(seviyeler["K_generic"].relations),
        "en_az_bir_kez_ihlal_edilen": int(sum(bool(x.any()) for c, x in
                                              seviyeler["K_generic_kod"].denetle(orig, adv).tablo.items()
                                              if c.startswith("iliski:")))}
    fark = kod["gecerli"].to_numpy() != belge["gecerli"].to_numpy()
    rapor["K_generic_vs_K_generic_kod"] = {
        "farkli_satir": int(fark.sum()), "farkli_turler": pd.Series(tur[fark]).value_counts().to_dict(),
        "farkin_tamami_azalmadan": bool(np.all(~belge["azalma_yok"].to_numpy()[fark]))}
    rapor["tur_bazinda_gecerli_orani"] = {
        t: {"TabularBench": round(float(tb.tb_gecerli[tur == t].mean()), 4),
            "K_generic_kod": round(float(kod.gecerli[tur == t].mean()), 4),
            "K_generic": round(float(belge.gecerli[tur == t].mean()), 4)}
        for t in list(TURLER) + (["temiz_ihlalli"] if "temiz_ihlalli" in set(tur) else [])}

    (arg.out / "m3_ctu_capraz.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2, default=str),
                                                 encoding="utf-8")
    print(json.dumps(rapor, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
