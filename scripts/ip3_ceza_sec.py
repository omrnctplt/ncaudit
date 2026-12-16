"""İP3: K_generic saldırısı için ihlal cezası katsayısının (λ) ve gradyan modunun seçimi — YALNIZ TRAIN saldırı örnekleriyle.

İlke: K_generic'e karşı en güçlü GEÇERLİ saldırı kullanılmalı (proje kuralı: "K2'yi kazandırmak için zayıf kurulmamalı").
Ölçüt: geçerli kaçış oranı (train'den sabit tohumla örneklenen, model tarafından yakalanan saldırı örneklerinde).
Test kümesi bu seçime GİRMEZ. Sonuç results/ip3/ceza_secimi_<veri>.json.

Kullanım: .\\.venv\\Scripts\\python.exe -I -X utf8 scripts\\ip3_ceza_sec.py --yaml configs\\datasets\\unsw_nb15.yaml --model results\\ip2\\models\\mlp_unsw_seed42.pt
"""
import argparse
import json
import time
from pathlib import Path

import torch

from ncaudit.attacks.pgd import pgd
from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.models.mlp import MLP, tahmin
from ncaudit.models.preprocess import OnIsleyici


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yaml", required=True)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--seviye", default="K_generic")
    ap.add_argument("--lambdalar", type=float, nargs="+", default=[0.0, 0.1, 1.0, 10.0, 100.0])
    ap.add_argument("--modlar", nargs="+", default=["duz", "turevli"])
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--eps", type=float, default=0.15)
    ap.add_argument("--out", type=Path, default=Path("results/ip3"))
    ap.add_argument("--guvenli-tohumlar", type=int, nargs="*", default=None,
                    help="deneyin bölme tohumları: seçim havuzu bu tohumların HEPSİNDE train'de kalan satırlarla sınırlanır")
    ap.add_argument("--deney-val", type=float, default=0.0, help="deneyin val_size değeri (bölmeyi aynen kurmak için)")
    arg = ap.parse_args()
    arg.out.mkdir(parents=True, exist_ok=True)

    tanim = yukle(arg.yaml)
    ad = tanim.dataset.get("name")
    v = veri_hazirla(tanim)
    on = OnIsleyici.fit(v.train, v.sayisal, v.kategorik)
    s = seviye_kur(tanim, arg.seviye, v.ozellikler, train=v.train[v.ozellikler])
    m = MLP(len(on.girdi_adlari))
    m.load_state_dict(torch.load(arg.model))
    m.eval()
    for q in m.parameters():
        q.requires_grad_(False)
    havuz = v.train[v.ozellikler][v.y("train") == 1]
    if arg.guvenli_tohumlar:
        # iç denetim (2026-11-29): seçim örnekleri deneyin hiçbir tohumunda test (ya da val) kümesine düşmemeli
        sp = dict(tanim.dataset["split"])
        guvenli = set(v.train.index)                       # modelin kendi train'i (YAML bölmesi)
        for s_ in arg.guvenli_tohumlar:
            vs = veri_hazirla(tanim, seed=s_, split={**sp, "val_size": arg.deney_val})
            guvenli &= set(vs.train.index)
        havuz = havuz[havuz.index.isin(guvenli)]
        print(f"güvenli havuz: {len(havuz)} saldırı örneği (tohumlar {arg.guvenli_tohumlar} hepsinde train)", flush=True)
    orn = havuz.sample(n=min(arg.n, len(havuz)), random_state=0).reset_index(drop=True)
    yak = tahmin(m, on.donustur(orn)) == 1
    orn = orn[yak].reset_index(drop=True)
    sonuc = {"veri": ad, "seviye": arg.seviye, "ornek_train_yakalanan": len(orn), "eps": arg.eps, "denemeler": [],
             "guvenli_tohumlar": arg.guvenli_tohumlar, "deney_val": arg.deney_val}
    for mod in arg.modlar:
        for lam in arg.lambdalar:
            t0 = time.time()
            o = pgd(m, on, s, orn, arg.eps, adim=50, baslangic=5, mod=mod, seed=42, ceza=lam)
            r = {"mod": mod, "lambda": lam, "kacis_%": round(100 * float(o.kacti.mean()), 3),
                 "gecerli_kacis_%": round(100 * float((o.kacti & o.gecerli).mean()), 3),
                 "gecerli_%": round(100 * float(o.gecerli.mean()), 3), "sure_s": round(time.time() - t0, 1)}
            print(r, flush=True)
            sonuc["denemeler"].append(r)
    en_iyi = max(sonuc["denemeler"], key=lambda r: (r["gecerli_kacis_%"], -r["lambda"]))
    sonuc["secilen"] = {"mod": en_iyi["mod"], "lambda": en_iyi["lambda"]}
    (arg.out / f"ceza_secimi_{ad}.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SEÇİLEN:", sonuc["secilen"])


if __name__ == "__main__":
    main()
