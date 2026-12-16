"""CTU-13 K2 (geçici karar G3) — motorda doğrulama (yalnız YAML + genel motor).

1. Temiz train ve test verisinde K2 kurallarının sağlanma oranı (alan incelemesi: train %99,966, test botnet %100).
2. Test botnet örneklerine rastgele bozulma (yalnız K2 perturb sütunları; ε × train aralığı, artırma/azaltma karışık) → onar →
   K2 ve K_generic denetimi. CTU'da yan etki sütunu olmadığından her K2-geçerli örnek K_generic-geçerli olmalı.
3. NumPy ↔ torch (düz geçiş) onarımı ve süre.

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\m3_ctu_k2_dogrula.py
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from ncaudit.constraints.engine import ozellik_tablosu_oku, seviye_kur
from ncaudit.constraints.expr import TorchArkaUc
from ncaudit.constraints.repair import onar, onar_sozluk
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="configs/datasets/ctu13_neris.yaml")
    ap.add_argument("--out", type=Path, default=Path("results/m3"))
    ap.add_argument("--eps", type=float, nargs="+", default=[0.001, 0.01, 0.15])
    arg = ap.parse_args()
    tanim = yukle(arg.yaml)
    v = veri_hazirla(tanim)
    tablo = ozellik_tablosu_oku(tanim)
    cols = [c for c in v.train.columns if c != v.etiket]
    tr = v.train[cols]
    t0 = time.time()
    k2 = seviye_kur(tanim, "K2", cols, train=tr, tablo=tablo)
    kg = seviye_kur(tanim, "K_generic", cols, train=tr, tablo=tablo)
    rapor = {"kurulum_s": round(time.time() - t0, 1), "iliski": len(k2.relations), "onarim_adimi": len(k2.derived),
             "perturb": len(k2.dogrudan), "mutable": int(k2.mutable.sum())}

    for ad, d in (("train", tr.reset_index(drop=True)),
                  ("test_botnet", v.test[cols][v.y("test") == 1].reset_index(drop=True))):
        t0 = time.time()
        r = k2.denetle(d, d)
        oz = r.ozet()
        rapor[f"temiz_{ad}"] = {"gecerli_%": round(100 * float(r.gecerli.mean()), 4), "satir": int(oz["satir"]),
                                "denetim_s": round(time.time() - t0, 1),
                                "ihlal": {k: int(x) for k, x in oz.items() if x and k not in ("satir",)}}

    bot = v.test[cols][v.y("test") == 1].reset_index(drop=True)
    aralik = (tr.max() - tr.min()).astype(float)
    for eps in arg.eps:
        rng = np.random.default_rng(0)
        adv = bot.copy()
        for c in k2.dogrudan:
            adv[c] = bot[c].to_numpy(float) + rng.uniform(-0.5, 1.0, len(bot)) * eps * aralik[c]
        t0 = time.time()
        rep, kirp = onar(k2, bot, adv)
        rk2, rkg = k2.denetle(bot, rep), kg.denetle(bot, rep)
        degisen = (rep[k2.dogrudan] != bot[k2.dogrudan]).any(axis=1)
        rapor[f"onarim_eps={eps}"] = {
            "onarim_s": round(time.time() - t0, 1),
            "K2_gecerli_%": round(100 * float((rk2.gecerli & ~kirp).mean()), 2),
            "K_generic_gecerli_%": round(100 * float(rkg.gecerli.mean()), 2),
            "K2_gecerli_ama_K_generic_gecersiz": int((rk2.gecerli & ~kirp & ~rkg.gecerli).sum()),
            "kirpilan_%": round(100 * float(kirp.mean()), 2), "degisen_satir_%": round(100 * float(degisen.mean()), 2),
            "K2_ihlal": {k: int(x) for k, x in rk2.ozet().items() if x and k not in ("satir",)}}

    # NumPy ↔ torch
    rng = np.random.default_rng(1)
    adv = bot.copy()
    for c in k2.dogrudan:
        adv[c] = bot[c].to_numpy(float) + rng.uniform(0, 1.0, len(bot)) * 0.01 * aralik[c]
    np_out, _ = onar(k2, bot, adv)
    O = {c: torch.tensor(bot[c].to_numpy(float)) for c in cols}
    X = {c: torch.tensor(adv[c].to_numpy(float), requires_grad=c in k2.dogrudan) for c in cols}
    t_out, _ = onar_sozluk(k2, X, O, TorchArkaUc(duz_gecis=True), {})
    rapor["numpy_torch_en_buyuk_fark"] = float(max(np.nanmax(np.abs(t_out[c].detach().numpy() - np_out[c].to_numpy()))
                                                   for c in t_out))
    sum(t_out[c].sum() for c in t_out if c.startswith("tcp_sum")).backward()
    rapor["torch_gradyan_sonlu"] = bool(all(torch.isfinite(X[c].grad).all() for c in k2.dogrudan if X[c].grad is not None))

    (arg.out / "m3_ctu_k2_dogrulama.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rapor, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
