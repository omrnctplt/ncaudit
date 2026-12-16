"""İP6: eğitim kalite kuralı için VAL metrikleri (analiz planı değişiklik kaydı 2026-11-28, kural commit 756c381'den SONRA).

Deneyde modeller diske kaydedilmediği için her (tohum, model) aynı yapılandırmayla yeniden eğitilir (model tohumu sabit, eğitim
deterministik). Doğruluk kontrolü: yeniden üretilen TEST metrikleri deneyin temiz.csv'siyle birebir aynı olmalı (karışıklık matrisi);
değilse satır 'test_eslesti = False' ile işaretlenir ve bu model val kuralında kullanılamaz.
Val kümesi eğitimde hiç kullanılmadı (erken durdurma yok); kural yalnız val'e bakar.

Kullanım: .\\.venv\\Scripts\\python.exe -X utf8 scripts\\ip6_val_metrikleri.py --deney configs\\experiments\\ip5_ctu_ana.yaml --tohumlar 1 2 3
"""
import argparse
import time
from pathlib import Path

import pandas as pd
import torch

from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.deney import _egit, _tahminci, deney_yukle
from ncaudit.evaluation.metrics import temiz_metrikler
from ncaudit.models.preprocess import OnIsleyici


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deney", required=True)
    ap.add_argument("--tohumlar", type=int, nargs="+", required=True)
    ap.add_argument("--out", type=Path, default=Path("results/ip6_val"))
    arg = ap.parse_args()
    cfg = deney_yukle(arg.deney)
    (arg.out / "models").mkdir(parents=True, exist_ok=True)
    eski = Path("results/ip5_eski_durdurma") / cfg["name"] / "temiz.csv"     # ilk sürüm sonuçları taşındıysa (2026-11-29)
    temiz = pd.read_csv(eski if eski.exists() else Path("results") / cfg["name"] / "temiz.csv")
    tanim = yukle(cfg["dataset"])
    f = arg.out / f"val_{cfg['name']}_t{arg.tohumlar[0]}.csv"   # paralel süreçler ayrı dosyaya yazar
    for seed in arg.tohumlar:
        v = veri_hazirla(tanim, seed=seed, split=cfg.get("split"))
        on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
        Xtr, Xva, Xte = on.donustur(v.train), on.donustur(v.val), on.donustur(v.test)
        for ad in cfg["models"]:
            t0 = time.time()
            m = _egit(ad, Xtr, v.y("train"), cfg["model_seed"])
            tah = _tahminci(ad, m)
            va, te = temiz_metrikler(v.y("val"), tah(Xva)), temiz_metrikler(v.y("test"), tah(Xte))
            eski = temiz[(temiz.split_seed == seed) & (temiz.model == ad)].iloc[0]
            eslesti = all(int(eski[k]) == te[k] for k in ("tp", "fp", "tn", "fn"))
            r = {"deney": cfg["name"], "split_seed": seed, "model": ad, "n_val": len(v.val),
                 **{f"val_{k}": x for k, x in va.items()}, "test_f1": te["f1"], "test_eslesti": eslesti,
                 "sure_s": round(time.time() - t0, 1)}
            if ad == "xgb":
                m.save_model(str(arg.out / "models" / f"{cfg['name']}_{ad}_s{seed}.json"))
            else:
                torch.save(m.state_dict(), arg.out / "models" / f"{cfg['name']}_{ad}_s{seed}.pt")
            pd.DataFrame([r]).to_csv(f, mode="a", header=not f.exists(), index=False)
            print(f"[{cfg['name']} t{seed}] {ad}: val F1 {va['f1']:.4f} FPR {va['fpr']:.5f} | test F1 {te['f1']:.4f} "
                  f"eşleşti={eslesti} ({r['sure_s']} s)", flush=True)


if __name__ == "__main__":
    main()
