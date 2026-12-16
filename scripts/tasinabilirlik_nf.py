"""Taşınabilirlik sınaması: NF-UNSW-NB15-v2, dondurulmuş motor + yalnız YAML (configs/datasets/nf_unsw_nb15_v2.yaml).

1. Motor kodunun dondurulduğu commit'ten (94844b6) beri src/ncaudit/constraints/ altında ne değişti? (git diff --stat)
2. Veri YAML'dan hazırlanır; ilişkilerin temiz train/test'te sağlanma oranı.
3. Tek tohumla MLP (pilotla aynı ayarlar), temiz metrikler.
4. PGD (ε = 0,15, 50 adım, 5 başlangıç) K0, K1, K1_iliskili — kaçış ve geçerli kaçış.
5. Çıktı: "gereken kod değişikliği" listesi + sonuçlar → results/tasinabilirlik/nf_unsw_nb15_v2.json

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\tasinabilirlik_nf.py
"""
import argparse
import json
import subprocess
import time
from pathlib import Path

import torch

from ncaudit.attacks.pgd import pgd
from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.evaluation.metrics import temiz_metrikler
from ncaudit.models.mlp import mlp_egit, tahmin
from ncaudit.models.preprocess import OnIsleyici

DONMA_COMMIT = "94844b6"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", default="configs/datasets/nf_unsw_nb15_v2.yaml")
    ap.add_argument("--out", type=Path, default=Path("results/tasinabilirlik"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n-saldiri", type=int, default=5000, help="PGD uygulanacak test saldırı örneği (sabit tohumla örneklem)")
    arg = ap.parse_args()
    arg.out.mkdir(parents=True, exist_ok=True)
    rapor = {}

    fark = subprocess.run(["git", "diff", "--stat", DONMA_COMMIT, "--", "src/ncaudit/constraints/"],
                          capture_output=True, text=True).stdout.strip()
    rapor["motor_degisikligi_donmadan_beri"] = fark or "yok"

    t0 = time.time()
    tanim = yukle(arg.yaml)
    v = veri_hazirla(tanim)
    rapor["veri"] = {k: v.istatistik[k] for k in ("kalan_satir", "train_satir", "test_satir", "saldiri_%")}
    rapor["ozellik_sayisi"] = len(v.ozellikler)
    tr = v.train[v.ozellikler]
    seviyeler = {s: seviye_kur(tanim, s, v.ozellikler, train=tr) for s in tanim.seviyeler}
    rapor["temiz_gecerlilik_%"] = {}
    for s, x in seviyeler.items():
        for bolum in ("train", "test"):
            d = getattr(v, bolum)[v.ozellikler].reset_index(drop=True)
            rapor["temiz_gecerlilik_%"][f"{s}/{bolum}"] = round(100 * float(x.denetle(d, d).gecerli.mean()), 4)
    rapor["hazirlik_s"] = round(time.time() - t0, 1)

    on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
    Xtr, Xte = on.donustur(v.train), on.donustur(v.test)
    t0 = time.time()
    m = mlp_egit(Xtr, v.y("train"), seed=arg.seed)
    rapor["mlp_egitim_s"] = round(time.time() - t0, 1)
    rapor["temiz_metrikler_test"] = {k: (round(x, 4) if isinstance(x, float) else x)
                                     for k, x in temiz_metrikler(v.y("test"), tahmin(m, Xte)).items()}
    for q in m.parameters():
        q.requires_grad_(False)

    saldiri = v.test[v.ozellikler][v.y("test") == 1].sample(n=min(arg.n_saldiri, int(v.y("test").sum())),
                                                            random_state=arg.seed).reset_index(drop=True)
    yakalanan = tahmin(m, on.donustur(saldiri)) == 1
    rapor["pgd"] = {"ornek": len(saldiri), "yakalanan": int(yakalanan.sum())}
    for s in ("K0", "K1", "K1_iliskili"):
        t0 = time.time()
        o = pgd(m, on, seviyeler[s], saldiri, eps=0.15, adim=50, baslangic=5, mod="duz", seed=arg.seed)
        n = int(yakalanan.sum())
        rapor["pgd"][s] = {"kacis_%": round(100 * float((o.kacti & yakalanan).sum()) / n, 3),
                           "gecerli_kacis_%": round(100 * float((o.kacti & o.gecerli & yakalanan).sum()) / n, 3),
                           "gecerli_%": round(100 * float(o.gecerli[yakalanan].mean()), 3),
                           "sure_s": round(time.time() - t0, 1)}
    rapor["gereken_kod_degisikligi"] = ("yok — yalnız YAML" if rapor["motor_degisikligi_donmadan_beri"] == "yok"
                                        else "motor dondurulduktan sonra değişiklik var; aşağıya bakın")
    (arg.out / "nf_unsw_nb15_v2.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(rapor, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
