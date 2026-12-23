"""M3.4 — UNSW-NB15 YAML'ının doğrulanması (yalnızca YAML + genel motor; UNSW'ye özgü kod yok).

1. Veri hazırlığı pilot çalışmadaki (docs/pilot_sonuclari.md) sayıları veriyor mu (birleşik 257.673, kopya 103.575, kalan 154.098, train 107.868 / test 46.230,
   saldırı %44,37)?
2. Temiz veride (orig = adv) her seviyenin ihlal oranı: TabularBench varsayımı "temiz veri kısıtları sağlar"; pilot çalışmada taban %0,17
   (eski K2 tutarlılık denetimi, train).
3. Paket boyutu sınırları (train'de sbytes/spkts min/max; tehdit modeli v1.1: 24 ve 1504).
4. Mutable sütunların çözülen tipleri.

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\m3_unsw_dogrula.py --out results\\m3
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="configs/datasets/unsw_nb15.yaml")
    ap.add_argument("--out", type=Path, default=Path("results/m3"))
    arg = ap.parse_args()
    arg.out.mkdir(parents=True, exist_ok=True)

    tanim = yukle(arg.yaml)
    v = veri_hazirla(tanim)
    rapor = {"veri": v.istatistik, "ozellik_sayisi": len(v.ozellikler)}
    hedef = {"birlesik_satir": 257673, "tekrar_silinen": 103575, "kalan_satir": 154098,
             "train_satir": 107868, "test_satir": 46230, "saldiri_%": 44.37}
    rapor["pilot_karsilastirma"] = {k: {"bulunan": v.istatistik.get(k), "pilot": h,
                                        "ayni": v.istatistik.get(k) == h} for k, h in hedef.items()}

    tr = v.train[v.ozellikler]
    with np.errstate(divide="ignore", invalid="ignore"):
        boy = (tr.sbytes / tr.spkts.where(tr.spkts > 0))
    rapor["paket_boyutu_train"] = {"min": float(boy.min()), "max": float(boy.max()),
                                   "spkts0_satir": int((tr.spkts == 0).sum())}

    ihlal = {}
    for sev in tanim.seviyeler:
        s = seviye_kur(tanim, sev, v.ozellikler, train=tr)
        if sev == "K2":
            rapor["K2_mutable_tipleri"] = {c: s.tipler[c] for c in s.degistirilebilir}
        for bolum in ("train", "test"):
            d = getattr(v, bolum)[v.ozellikler].reset_index(drop=True)
            oz = s.denetle(d, d).ozet()
            ihlal[f"{sev}/{bolum}"] = {k: int(x) for k, x in oz.items()}
            ihlal[f"{sev}/{bolum}"]["gecersiz_%"] = round(100 * oz["gecersiz_satir"] / oz["satir"], 3)
    rapor["temiz_veri_ihlalleri"] = ihlal

    (arg.out / "m3_unsw_dogrulama.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2, default=str),
                                                     encoding="utf-8")
    print(json.dumps(rapor, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
