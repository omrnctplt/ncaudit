"""İP2: Üç modeli (MLP, 1D-CNN, XGBoost) bir veri seti YAML'ıyla eğitir ve temiz metrikleri yazar.

Veri ve ön işleme yalnız YAML'dan (dataset bölümü); ölçekleyici/kodlayıcı yalnız train'e fit edilir. Değerlendirme test kümesinde
(test hiçbir ayara girmez). Modeller results/ip2/models/ altına (git dışı), metrikler results/ip2/temiz_<veri>.csv'ye.

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\ip2_modeller.py --yaml configs\\datasets\\unsw_nb15.yaml --modeller cnn xgb --tohumlar 42 43 44
"""
import argparse
import pickle
import time
from pathlib import Path

import pandas as pd
import torch

from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.evaluation.metrics import temiz_metrikler
from ncaudit.models.cnn import cnn_egit
from ncaudit.models.mlp import mlp_egit, tahmin
from ncaudit.models.preprocess import OnIsleyici
from ncaudit.models.xgb import xgb_egit, xgb_tahmin


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", required=True)
    ap.add_argument("--modeller", nargs="+", default=["mlp", "cnn", "xgb"])
    ap.add_argument("--tohumlar", type=int, nargs="+", default=[42])
    ap.add_argument("--out", type=Path, default=Path("results/ip2"))
    arg = ap.parse_args()
    (arg.out / "models").mkdir(parents=True, exist_ok=True)

    tanim = yukle(arg.yaml)
    ad = tanim.dataset.get("name", Path(arg.yaml).stem)
    v = veri_hazirla(tanim)
    on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
    Xtr, Xte = on.donustur(v.train), on.donustur(v.test)
    ytr, yte = v.y("train"), v.y("test")
    print(f"{ad}: train {Xtr.shape}, test {Xte.shape}, test saldırı %{100 * yte.mean():.2f}")
    f = arg.out / f"temiz_{ad}.csv"
    eski = pd.read_csv(f) if f.exists() else pd.DataFrame()
    satirlar = []
    for model_ad in arg.modeller:
        for s in arg.tohumlar:
            t0 = time.time()
            if model_ad == "mlp":
                m = mlp_egit(Xtr, ytr, seed=s)
                yhat = tahmin(m, Xte)
                torch.save(m.state_dict(), arg.out / "models" / f"mlp_{ad}_seed{s}.pt")
            elif model_ad == "cnn":
                m = cnn_egit(Xtr, ytr, seed=s)
                yhat = tahmin(m, Xte)
                torch.save(m.state_dict(), arg.out / "models" / f"cnn_{ad}_seed{s}.pt")
            elif model_ad == "xgb":
                m = xgb_egit(Xtr, ytr, seed=s)
                yhat = xgb_tahmin(m, Xte)
                with open(arg.out / "models" / f"xgb_{ad}_seed{s}.pkl", "wb") as fh:
                    pickle.dump(m, fh)
            else:
                raise SystemExit(f"bilinmeyen model: {model_ad}")
            r = {"veri": ad, "model": model_ad, "seed": s, **temiz_metrikler(yte, yhat),
                 "egitim_s": round(time.time() - t0, 1)}
            print({k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items()}, flush=True)
            satirlar.append(r)
            yeni = pd.DataFrame(satirlar)
            if len(eski):
                eski2 = eski.merge(yeni[["model", "seed"]], on=["model", "seed"], how="left", indicator=True)
                eski2 = eski2[eski2._merge == "left_only"].drop(columns="_merge")
            else:
                eski2 = eski
            pd.concat([eski2, yeni]).to_csv(f, index=False)


if __name__ == "__main__":
    main()
