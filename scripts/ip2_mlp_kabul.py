"""İP2 / kabul testinin ilk parçası: pilot yapılandırmasında MLP temiz metrikleri pilot çalışmanınkiyle
(docs/pilot_sonuclari.md) aynı mı?

Pilot: UNSW-NB15, birleştir + kopya sil + tabakalı %70/%30 (bölme tohumu 42), one-hot + MinMax (yalnız train),
MLP 195→128→64→2, Adam 0,001, 20 epoch, batch 64; model tohumları 42, 43, 44.
Hedef (docs/reference_results/pilot/temel_metrikler.csv): test F1 0,8833 / 0,8855 / 0,8798; TP 17.795 / 18.008 / 17.333.

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\ip2_mlp_kabul.py [--tohumlar 42 43 44]
Modeller results/ip2/models/ altına (git dışı), metrikler results/ip2/temel_metrikler.csv'ye yazılır.
"""
import argparse
import time
from pathlib import Path

import pandas as pd
import torch

from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.evaluation.metrics import temiz_metrikler
from ncaudit.models.mlp import mlp_egit, tahmin
from ncaudit.models.preprocess import OnIsleyici


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="configs/datasets/unsw_nb15.yaml")
    ap.add_argument("--tohumlar", type=int, nargs="+", default=[42, 43, 44])
    ap.add_argument("--referans", default="docs/reference_results/pilot/temel_metrikler.csv")
    ap.add_argument("--out", type=Path, default=Path("results/ip2"))
    arg = ap.parse_args()
    (arg.out / "models").mkdir(parents=True, exist_ok=True)

    v = veri_hazirla(yukle(arg.yaml))
    on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
    Xtr, Xte = on.donustur(v.train), on.donustur(v.test)
    ytr, yte = v.y("train"), v.y("test")
    print(f"train {Xtr.shape}, test {Xte.shape}")
    satirlar = []
    for s in arg.tohumlar:
        t0 = time.time()
        m = mlp_egit(Xtr, ytr, seed=s)
        sure = time.time() - t0
        torch.save(m.state_dict(), arg.out / "models" / f"mlp_unsw_seed{s}.pt")
        for kume, X, y in (("train", Xtr, ytr), ("test", Xte, yte)):
            satirlar.append({"seed": s, "kume": kume, **temiz_metrikler(y, tahmin(m, X)), "egitim_s": round(sure, 1)})
        print(f"tohum {s}: {sure:.0f} s")
    df = pd.DataFrame(satirlar)
    df.to_csv(arg.out / "temel_metrikler.csv", index=False)
    ref = pd.read_csv(arg.referans)
    k = df.merge(ref, on=["seed", "kume"], suffixes=("", "_ref"))
    k["f1_fark"] = k.f1 - k.f1_ref
    k["tp_fark"] = k.tp - k.tp_ref
    k["fp_fark"] = k.fp - k.fp_ref
    print(k[["seed", "kume", "f1", "f1_ref", "f1_fark", "tp", "tp_ref", "tp_fark", "fp_fark"]].round(4).to_string(index=False))
    k.to_csv(arg.out / "kabul_karsilastirma.csv", index=False)


if __name__ == "__main__":
    main()
