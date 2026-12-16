"""İP5 tasarımı için süre ölçümü: CNN'e karşı PGD (UNSW ve CTU), sabit örneklemde; sonuç results/ip5/sure_olcumu.json.
Test seti yalnız SÜRE ölçümü için kullanılır (sonuçlar raporlanmaz, hiçbir seçime girmez).
"""
import json
import time
from pathlib import Path

import torch

from ncaudit.attacks.pgd import pgd
from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.models.cnn import CNN1D
from ncaudit.models.mlp import MLP
from ncaudit.models.preprocess import OnIsleyici

SONUC = {}
for veri, yaml_yol, seviyeler in [("unsw_nb15", "configs/datasets/unsw_nb15.yaml", ["K1", "K2"]),
                                  ("ctu13_neris", "configs/datasets/ctu13_neris.yaml", ["K1", "K2"])]:
    t = yukle(yaml_yol)
    v = veri_hazirla(t)
    on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
    orn = v.test[v.ozellikler][v.y("test") == 1].reset_index(drop=True).iloc[:400]
    for ad, sinif in (("mlp", MLP), ("cnn", CNN1D)):
        yol = Path("results/ip2/models") / (f"{ad}_{veri}_seed42.pt" if not (ad == "mlp" and veri == "unsw_nb15")
                                            else "mlp_unsw_seed42.pt")
        m = sinif(len(on.girdi_adlari))
        m.load_state_dict(torch.load(yol))
        m.eval()
        for q in m.parameters():
            q.requires_grad_(False)
        for lv in seviyeler:
            s = seviye_kur(t, lv, v.ozellikler, train=v.train[v.ozellikler])
            t0 = time.time()
            pgd(m, on, s, orn, 0.15, adim=50, baslangic=5, mod="turevli" if lv == "K2" else "duz", seed=0)
            SONUC[f"{veri}/{ad}/{lv}"] = {"ornek": len(orn), "sure_s": round(time.time() - t0, 1),
                                          "ornek_basina_ms": round(1000 * (time.time() - t0) / len(orn), 2)}
            print(f"{veri}/{ad}/{lv}", SONUC[f"{veri}/{ad}/{lv}"], flush=True)
Path("results/ip5").mkdir(parents=True, exist_ok=True)
Path("results/ip5/sure_olcumu.json").write_text(json.dumps(SONUC, ensure_ascii=False, indent=2), encoding="utf-8")
