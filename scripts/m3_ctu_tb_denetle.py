"""M3.4 çapraz doğrulama — TabularBench tarafı. YALNIZCA ayrı ortamla çalışır (.venv-tabularbench).

Girdi: --orig ve --adv CSV'leri (aynı sütunlar, 757 özellik). Çıktı: --out CSV, satır başına TabularBench
ConstraintChecker'ın dört bileşeni (True = kural sağlanıyor) ve toplam sonuç. TabularBench'in koduna dokunulmaz;
veri seti m2_tabularbench_dene.py'deki gibi yerel dosya yollarıyla kurulur.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from tabularbench.constraints.constraints_checker import ConstraintChecker
from tabularbench.datasets.dataset import CsvDataSource, Dataset, DefaultIndexSorter, Task
from tabularbench.datasets.samples.ctu_13_neris import Ctu13Splitter, get_relation_constraints


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ctu", type=Path, default=Path("data/raw/ctu13"))
    ap.add_argument("--orig", type=Path, required=True)
    ap.add_argument("--adv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    arg = ap.parse_args()

    meta = CsvDataSource(path=str(arg.ctu / "ctu_13_neris_metadata.csv"))
    ds = Dataset(name="ctu_13_neris", data_source=CsvDataSource(path=str(arg.ctu / "ctu_13_neris.csv")),
                 metadata_source=meta,
                 tasks=[Task(name="is_botnet", task_type="classification", evaluation_metric="f1_score")],
                 sorter=DefaultIndexSorter(), splitter=Ctu13Splitter(),
                 relation_constraints=get_relation_constraints(meta))
    c = ds.get_constraints()
    sutunlar = list(c.feature_names)
    o = pd.read_csv(arg.orig)[sutunlar].to_numpy(dtype=float)
    a = pd.read_csv(arg.adv)[sutunlar].to_numpy(dtype=float)
    ck = ConstraintChecker(c, tolerance=0.0)
    out = pd.DataFrame({
        "tb_iliski": ck._check_relationship_constraints(a),
        "tb_sinir": ck._check_boundary_constraints(o, a),
        "tb_tip": ck._check_type_constraints(a),
        "tb_degistirilemez": ck._check_mutable_constraints(o, a),
    })
    out["tb_gecerli"] = ck.check_constraints(o, a).astype(bool)
    out.to_csv(arg.out, index=False)
    print(f"TabularBench denetimi: {len(out)} satır, geçerli {int(out.tb_gecerli.sum())}; "
          f"sütun sırası {len(sutunlar)} özellik")


if __name__ == "__main__":
    main()
