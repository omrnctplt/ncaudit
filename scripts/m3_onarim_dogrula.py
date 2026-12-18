"""M3.5 — Onarımın (repair) doğrulanması: UNSW-NB15, yalnız YAML + genel motor.

1. fit sabitleri train'den: pilot çalışmanın ölçekleriyle (docs/pilot_sonuclari.md, tutarlilik_iliskiler.csv) karşılaştır.
2. Gerçek test saldırı örneklerine PGD benzeri rastgele bozulma (ε = 0,15; train aralığının kesri; artırma ve azaltma
   karışık) → onar() → denetle(). Pilot çalışmada "onarılan örneklerin K2-geçerli oranı %99,3–99,5" idi (docs/pilot_sonuclari.md, H2).
   β ∈ {1,1; 1,5; 2; 5} için K1_butce, K_generic, K2.
3. NumPy ve torch (düz geçiş) onarımı aynı sonucu veriyor mu; torch'ta gradyan akıyor mu?

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\m3_onarim_dogrula.py
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.expr import TorchArkaUc
from ncaudit.constraints.repair import onar, onar_sozluk
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla

ESKI_OLCEK = {"sload_olcek": 0.9007537445550629 * 8, "dload_olcek": 0.90010655033433 * 8,
              "sinpkt_olcek": 999.6286583079836, "dinpkt_olcek": 932.9855498713607}


def bozulma(s, orig: pd.DataFrame, train: pd.DataFrame, eps: float, rng) -> pd.DataFrame:
    adv = orig.copy()
    for c in s.dogrudan:
        aralik = float(train[c].max() - train[c].min())
        adv[c] = orig[c].to_numpy(float) + rng.uniform(-0.5, 1.0, len(orig)) * eps * aralik
    return adv


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="configs/datasets/unsw_nb15.yaml")
    ap.add_argument("--out", type=Path, default=Path("results/m3"))
    ap.add_argument("--eps", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=0)
    arg = ap.parse_args()
    arg.out.mkdir(parents=True, exist_ok=True)

    v = veri_hazirla(yukle(arg.yaml))
    tr = v.train[v.ozellikler]
    te = v.test[v.ozellikler][v.y("test") == 1].reset_index(drop=True)     # saldırı örnekleri
    rapor = {"ornek": len(te), "eps": arg.eps}

    s2 = seviye_kur(yukle(arg.yaml), "K2", v.ozellikler, train=tr)
    rapor["fit_sabitleri"] = {k: {"bulunan": round(x, 4), "eski_calisma": round(ESKI_OLCEK[k], 4)}
                              for k, x in s2.sabitler.items()}

    sonuc = {}
    for beta in (1.1, 1.5, 2, 5):
        tanim = yukle(arg.yaml, params={"beta": beta})
        for sev in ("K1_butce", "K_generic", "K2"):
            if sev == "K_generic" and beta != 2:
                continue                                    # K_generic β içermez
            s = seviye_kur(tanim, sev, v.ozellikler, train=tr)
            rng = np.random.default_rng(arg.seed)
            adv = bozulma(s, te, tr, arg.eps, rng)
            onarilmis, kirpildi = onar(s, te, adv)
            r = s.denetle(te, onarilmis)
            oz = r.ozet()
            sonuc[f"{sev}/beta={beta}"] = {
                "gecerli_%": round(100 * float(r.gecerli.mean()), 3),
                "kirpilan_%": round(100 * float(kirpildi.mean()), 3),
                "ihlaller": {k: int(x) for k, x in oz.items() if x and k not in ("satir",)},
                "degisen_satir_%": round(100 * float((onarilmis[s.dogrudan] != te[s.dogrudan]).any(axis=1).mean()), 2)}
    rapor["onarim_sonrasi_gecerlilik"] = sonuc

    # NumPy ↔ torch (düz geçiş) eşdeğerliği ve gradyan
    s = s2
    rng = np.random.default_rng(1)
    o = te.iloc[:2000].reset_index(drop=True)
    a = bozulma(s, o, tr, arg.eps, rng)
    np_out, _ = onar(s, o, a)
    say = [c for c, m in zip(s.sutunlar, s.sayisal_maske) if m]
    O = {c: torch.tensor(o[c].to_numpy(float), dtype=torch.float64) for c in say}
    X = {c: torch.tensor(a[c].to_numpy(float), dtype=torch.float64, requires_grad=c in s.dogrudan) for c in say}
    kat = {c: o[c].to_numpy() for c, m in zip(s.sutunlar, s.sayisal_maske) if not m}
    t_out, _ = onar_sozluk(s, X, O, TorchArkaUc(duz_gecis=True), kat)
    farklar = {c: float(np.nanmax(np.abs(t_out[c].detach().numpy() - np_out[c].to_numpy()) /
                                   np.maximum(np.abs(np_out[c].to_numpy()), 1.0))) for c in t_out}
    (t_out["smean"].sum() + t_out["sload"].sum() + t_out["rate"].sum()).backward()
    rapor["numpy_torch"] = {"en_buyuk_goreli_fark": max(farklar.values()),
                            "gradyan_sonlu_ve_sifirdan_farkli": {c: bool(torch.isfinite(X[c].grad).all() and
                                                                       X[c].grad.abs().sum() > 0)
                                                                for c in s.dogrudan if X[c].grad is not None}}

    (arg.out / "m3_onarim_dogrulama.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rapor, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
