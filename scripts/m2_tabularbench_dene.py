"""M2 — TabularBench'in ayrı ortamda çalıştığını ve CTU-13 kısıtlarını yerel dosyalarla sınar.

YALNIZCA ayrı ortamla çalıştırılır (ana .venv'e TabularBench kurulmaz):
    .\\.venv-tabularbench\\Scripts\\python.exe -I -X utf8 scripts\\m2_tabularbench_dene.py --ctu data\\raw\\ctu13 --out results\\m2

TabularBench'in koduna dokunulmaz. CTU-13 veri seti, TabularBench'in kendi sınıflarıyla (Dataset, CsvDataSource,
Ctu13Splitter, get_relation_constraints) ama Hugging Face yerine yerel CSV yollarıyla kurulur: kütüphanedeki
`create_dataset()` HF'de var olmayan bir yol (`ctu_13_neris/...`) istediği için (M2 denemesi).

Sınananlar:
  1. Sürümler (Python, torch, numpy, pandas, pymoo, tabularbench commit'i).
  2. Girdi sütun sayısı (belge 756 diyor), window_timestamp girdide mi.
  3. Bölme boyutları ve sınıf dağılımı.
  4. Kısıt sayısı (belge 360), değiştirilebilir sütun sayısı (belge 432), temiz verinin kısıtları sağlama oranı.
  5. "Sadece artırılabilir" (dyn_min) gerçekten uygulanıyor mu: değiştirilebilir sütunları AZALTAN bir örnek
     ConstraintChecker'dan geçiyor mu?
"""
import argparse
import json
import platform
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd


def goreli_yol(yol: Path) -> str:
    mutlak = yol.resolve()
    try:
        return mutlak.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return mutlak.name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ctu", type=Path, default=Path("data/raw/ctu13"))
    ap.add_argument("--out", type=Path, default=Path("results/m2"))
    ap.add_argument("--tb-src", type=Path, default=Path(".venv-tabularbench/src/tabularbench"))
    arg = ap.parse_args()
    arg.out.mkdir(parents=True, exist_ok=True)
    rapor = {}

    import pymoo
    import sklearn
    import torch
    import tabularbench
    from tabularbench.constraints.constraints_checker import ConstraintChecker
    from tabularbench.datasets.dataset import CsvDataSource, Dataset, DefaultIndexSorter, Task
    from tabularbench.datasets.samples.ctu_13_neris import Ctu13Splitter, get_relation_constraints

    commit = subprocess.run(["git", "-C", str(arg.tb_src), "log", "-1", "--format=%H %ad %s", "--date=short"],
                            capture_output=True, text=True).stdout.strip()
    rapor["surumler"] = {"python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
                         "pandas": pd.__version__, "sklearn": sklearn.__version__,
                         "pymoo": getattr(pymoo, "__version__", "?"), "tabularbench_commit": commit,
                         "tabularbench_yolu": goreli_yol(Path(tabularbench.__file__).parent)}

    veri = CsvDataSource(path=str(arg.ctu / "ctu_13_neris.csv"))
    meta = CsvDataSource(path=str(arg.ctu / "ctu_13_neris_metadata.csv"))
    ds = Dataset(name="ctu_13_neris", data_source=veri, metadata_source=meta,
                 tasks=[Task(name="is_botnet", task_type="classification", evaluation_metric="f1_score")],
                 sorter=DefaultIndexSorter(), splitter=Ctu13Splitter(),
                 relation_constraints=get_relation_constraints(meta))

    x, y = ds.get_x_y()
    md = ds.get_metadata()
    rapor["veri"] = {"satir": int(len(x)), "girdi_sutun": int(x.shape[1]), "metadata_satir": int(len(md)),
                     "window_timestamp_girdide": "window_timestamp" in x.columns,
                     "window_timestamp_metadata": md[md.feature == "window_timestamp"].to_dict("records"),
                     "etiket_dagilimi": {str(k): int(v) for k, v in zip(*np.unique(y, return_counts=True))},
                     "metadata_sutunlari": list(md.columns)}

    sp = ds.get_splits()
    rapor["bolme"] = {k: {"n": int(len(v)), "botnet": int(y[v].sum()), "botnet_%": round(100 * float(y[v].mean()), 3)}
                      for k, v in sp.items()}

    c = ds.get_constraints()
    mut = np.asarray(c.mutable_features).astype(bool)
    rapor["kisitlar"] = {"iliski_kisiti": len(c.relation_constraints), "degistirilebilir": int(mut.sum()),
                         "degistirilemez": int((~mut).sum()),
                         "min_icinde_dynamic": int((c.lower_bounds.astype(str) == "dynamic").sum()),
                         "max_icinde_dynamic": int((c.upper_bounds.astype(str) == "dynamic").sum()),
                         "tip_dagilimi": pd.Series(c.feature_types).value_counts().to_dict()}
    if "dyn_min" in md.columns:
        rapor["kisitlar"]["metadata_dyn_min_True"] = int(md["dyn_min"].astype(str).str.lower().eq("true").sum())

    xt = x.to_numpy()[sp["test"]].astype(float)
    ck = ConstraintChecker(c, tolerance=0.0)
    temiz = {"iliski": ck._check_relationship_constraints(xt).mean(),
             "sinir": ck._check_boundary_constraints(xt, xt).mean(),
             "tip": ck._check_type_constraints(xt).mean(),
             "hepsi": ck.check_constraints(xt, xt).mean()}
    rapor["temiz_test_kisit_saglama_orani"] = {k: round(float(v), 5) for k, v in temiz.items()}

    # 5) dyn_min deneyi: değiştirilebilir sütunlarda değeri > 0 olan bir hücreyi 1 azalt (tamsayı, alt sınırın üstünde
    #    kalacak şekilde). Saldırgan "azaltamaz" kuralı uygulanıyorsa sınır denetimi bu örneği REDDETMELİ.
    lb = pd.to_numeric(pd.Series(c.lower_bounds), errors="coerce").to_numpy()
    rng = np.random.default_rng(0)
    secilen, deneme = [], []
    for i in rng.permutation(len(xt))[:2000]:
        aday = np.where(mut & (xt[i] - 1 >= np.nan_to_num(lb, nan=-np.inf)) & (xt[i] >= 1))[0]
        if len(aday):
            j = aday[0]
            xa = xt[i].copy()
            xa[j] -= 1
            secilen.append(i)
            deneme.append((xa, c.feature_names[j]))
        if len(secilen) >= 200:
            break
    if secilen:
        X0 = xt[secilen]
        XA = np.stack([d[0] for d in deneme])
        rapor["dyn_min_deneyi"] = {
            "ornek": len(secilen),
            "azaltilan_sutun_ornekleri": sorted({d[1] for d in deneme})[:10],
            "sinir_denetiminden_gecen_%": round(100 * float(ck._check_boundary_constraints(X0, XA).mean()), 2),
            "degistirilebilirlik_denetiminden_gecen_%": round(100 * float(ck._check_mutable_constraints(X0, XA).mean()), 2),
            "yorum": "sinir_denetiminden_gecen_% yüksekse 'sadece artırılabilir' kuralı denetleyicide uygulanmıyor.",
        }

    (arg.out / "m2_tabularbench_rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2,
                                                                   default=str), encoding="utf-8")
    print(json.dumps(rapor, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
