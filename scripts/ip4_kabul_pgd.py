"""İP4 kabul testi (saldırı kısmı): pilot yapılandırmasında PGD geçerli kaçış oranları pilot çalışmayla
(docs/pilot_sonuclari.md) uyumlu mu?

Pilot: UNSW, bölme tohumu 42; MLP (results/ip2/models/mlp_unsw_seed{s}.pt); test saldırı örnekleri (20.513), payda =
temizken yakalananlar; PGD ε = 0,15, 50 adım, α = 2,5ε/50, 5 başlangıç; K1 (eski: K1 + β + TCP kuralı) = YAML K1_butce,
gradyan "duz"; K2 gradyan "turevli"; K0 referans.
Hedef (docs/reference_results/butce/sonuclar.csv, k0_referans.csv), β = 2:
  tohum 42: K1 %21,96 · K2 kaçış %5,72 / geçerli %5,54 · K0-PGD %99,75
  ortalama (42-44): K1 %21,4 ± 0,9 · K2 %4,6 ± 0,8 · K0 %96,7 ± 5,5

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\ip4_kabul_pgd.py [--tohumlar 42] [--beta 2]
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from ncaudit.attacks.pgd import pgd
from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.models.mlp import MLP, tahmin
from ncaudit.models.preprocess import OnIsleyici
from ncaudit.utils import tohum_sabitle

SENARYOLAR = [("K0", "duz"), ("K1_butce", "duz"), ("K2", "turevli")]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="configs/datasets/unsw_nb15.yaml")
    ap.add_argument("--tohumlar", type=int, nargs="+", default=[42])
    ap.add_argument("--beta", type=float, default=2.0)
    ap.add_argument("--eps", type=float, default=0.15)
    ap.add_argument("--modeller", type=Path, default=Path("results/ip2/models"))
    ap.add_argument("--out", type=Path, default=Path("results/ip4"))
    ap.add_argument("--senaryo", nargs="+", default=[s for s, _ in SENARYOLAR])
    arg = ap.parse_args()
    arg.out.mkdir(parents=True, exist_ok=True)

    tanim = yukle(arg.yaml, params={"beta": arg.beta})
    v = veri_hazirla(tanim)
    on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
    tr = v.train[v.ozellikler]
    saldiri = v.test[v.ozellikler][v.y("test") == 1].reset_index(drop=True)
    Xs = on.donustur(saldiri)
    sonuc = []
    for seed in arg.tohumlar:
        tohum_sabitle(seed)
        model = MLP(Xs.shape[1])
        model.load_state_dict(torch.load(arg.modeller / f"mlp_unsw_seed{seed}.pt"))
        model.eval()
        for q in model.parameters():
            q.requires_grad_(False)
        yakalanan = tahmin(model, Xs) == 1
        for sev, mod in SENARYOLAR:
            if sev not in arg.senaryo:
                continue
            s = seviye_kur(tanim, sev, v.ozellikler, train=tr)
            t0 = time.time()
            o = pgd(model, on, s, saldiri, arg.eps, adim=50, baslangic=5, mod=mod, seed=seed)
            n = int(yakalanan.sum())
            kac = yakalanan & o.kacti
            gec = kac & o.gecerli
            r = {"seed": seed, "beta": arg.beta, "seviye": sev, "mod": mod, "n_yakalanan": n,
                 "kacis_%": round(100 * kac.sum() / n, 3), "gecerli_kacis_%": round(100 * gec.sum() / n, 3),
                 "gecerli_%_yakalananlarda": round(100 * o.gecerli[yakalanan].mean(), 3),
                 "kirpilan_%": round(100 * o.kirpildi[yakalanan].mean(), 3), "sure_s": round(time.time() - t0, 1)}
            ihl = o.denetim[yakalanan & ~o.gecerli].sum()
            r["ihlaller"] = {k: int(x) for k, x in ihl.items() if x}
            print(json.dumps(r, ensure_ascii=False))
            sonuc.append(r)
    f = arg.out / f"kabul_pgd_beta{arg.beta:g}.json"
    eski = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    anahtar = {(r["seed"], r["seviye"]) for r in sonuc}
    eski = [r for r in eski if (r["seed"], r["seviye"]) not in anahtar]
    f.write_text(json.dumps(eski + sonuc, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
