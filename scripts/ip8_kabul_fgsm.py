"""Kabul testi ek: aracın FGSM'i pilotun K0-FGSM sonucunu (ART FastGradientMethod) yeniden üretiyor mu?

Yalnız K0 karşılaştırılır: pilotun kısıtlı FGSM senaryoları eski tehdit modeli sürümüyle (v1.0/v1.1) koşulduğu için kısıtlı
seviyeler birebir karşılaştırılamaz. Pilot: UNSW, bölme tohumu 42, MLP tohum 42/43/44 (results/ip2/models), ε = 0,15,
payda = temizken yakalanan test saldırı örnekleri. Hedef (docs/reference_results/butce/k0_referans.csv):
  42: %54,015 · 43: %20,441 · 44: %44,107  (ortalama %39,5 ± 17,3)
Tolerans: kabul testindeki geçerli kaçış toleransı (|Δ| ≤ 0,5 puan, docs/kabul_testi.md).

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\ip8_kabul_fgsm.py
"""
import json
from pathlib import Path

import pandas as pd
import torch

from ncaudit.attacks.fgsm import fgsm
from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.models.mlp import MLP, tahmin
from ncaudit.models.preprocess import OnIsleyici
from ncaudit.utils import tohum_sabitle

OUT = Path("results/ip8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ref = pd.read_csv("docs/reference_results/butce/k0_referans.csv")
    ref = ref[ref.saldiri == "FGSM"].set_index("seed").kacis * 100
    tanim = yukle("configs/datasets/unsw_nb15.yaml", params={"beta": 2.0})
    v = veri_hazirla(tanim)
    on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
    saldiri = v.test[v.ozellikler][v.y("test") == 1].reset_index(drop=True)
    Xs = on.donustur(saldiri)
    s = seviye_kur(tanim, "K0", v.ozellikler, train=v.train[v.ozellikler])
    satir = []
    for seed in (42, 43, 44):
        tohum_sabitle(seed)
        m = MLP(Xs.shape[1])
        m.load_state_dict(torch.load(Path("results/ip2/models") / f"mlp_unsw_seed{seed}.pt"))
        m.eval()
        for q in m.parameters():
            q.requires_grad_(False)
        yak = tahmin(m, Xs) == 1
        o = fgsm(m, on, s, saldiri, 0.15, seed=seed)
        k = 100 * (o.kacti & yak).sum() / yak.sum()
        satir.append({"seed": seed, "n_yakalanan": int(yak.sum()), "arac_kacis_%": round(float(k), 3),
                      "pilot_kacis_%": round(float(ref[seed]), 3), "fark_puan": round(float(k - ref[seed]), 3)})
        print(json.dumps(satir[-1]))
    df = pd.DataFrame(satir)
    df.to_csv(OUT / "kabul_fgsm_k0.csv", index=False)
    print("en büyük |fark|:", df.fark_puan.abs().max(), "→", "GEÇTİ" if df.fark_puan.abs().max() <= 0.5 else "KALDI")


if __name__ == "__main__":
    main()
