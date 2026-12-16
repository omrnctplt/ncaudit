"""Deney yürütücüsü ve CLI için küçük uçtan uca test (sentetik veri, geçici klasör)."""
import textwrap

import numpy as np
import pandas as pd

from ncaudit.cli import main
from ncaudit.deney import deney_calistir


def test_deney_uctan_uca_ve_devam(tmp_path):
    rng = np.random.default_rng(0)
    n = 400
    df = pd.DataFrame({f"x{i}": rng.random(n) for i in range(30)})
    df["proto"] = rng.choice(["tcp", "udp"], n)
    df["label"] = (df.x0 + df.x1 > 1).astype(int)
    veri = tmp_path / "v.csv"
    df.to_csv(veri, index=False)
    vy = tmp_path / "v.yaml"
    vy.write_text(textwrap.dedent(f"""
        schema_version: 1
        dataset:
          name: sentetik
          files: ['{veri.as_posix()}']
          label: label
          categorical: [proto]
          split: {{method: stratified, test_size: 0.3, seed: 1}}
        params: {{beta: 2}}
        features: {{defaults: {{type: auto}}}}
        levels:
          K0: {{mutable: ['*'], bounds: data}}
          K1:
            mutable: [x0, x1]
            increase_only: [x0]
            bounds: data
            relations:
              - {{name: butce, expr: "x0 <= {{beta}} * orig(x0)"}}
            derived:
              - {{target: x0, expr: "min(x0, {{beta}} * orig(x0))"}}
    """), encoding="utf-8")
    dy = tmp_path / "d.yaml"
    dy.write_text(textwrap.dedent(f"""
        dataset: '{vy.as_posix()}'
        split_seeds: [1, 2]
        models: [mlp, xgb]
        attack: {{eps: 0.2, steps: 5, restarts: 1}}
        levels: {{K0: {{mode: duz}}, K1: {{mode: duz, penalty: 1.0}}}}
        params_grid: {{beta: [1.5, 3]}}
        transfer: {{source: mlp, targets: [xgb]}}
    """), encoding="utf-8")
    out = deney_calistir(dy, tmp_path / "sonuc", ayrintili=False)
    k = pd.read_csv(out / "kosular.csv")
    # 2 tohum × 2 seviye × 2 β × (pgd + aktarım) = 16 satır + birleşik (2 tohum × 2 β × 2 seviye × (mlp + xgb aktarım)) = 16
    assert len(k) == 32
    assert set(k.saldiri) == {"pgd", "aktarim_mlp", "birlesik", "birlesik_aktarim_mlp"}
    # birleşik ≥ tek saldırı (aynı seviye): birleşim tanımı gereği
    pg = k[k.saldiri == "pgd"].set_index(["split_seed", "seviye", "parametreler"])["gecerli_kacis_%"]
    bl = k[(k.saldiri == "birlesik") & (k.model == "mlp")].set_index(["split_seed", "seviye", "parametreler"])["gecerli_kacis_%"]
    assert (bl.loc[pg.index] >= pg - 1e-9).all()
    # iç içe seviyeler: K1 ⊆ K0 (K1-geçerli her örnek K0-geçerli) → birleşik K0 ≥ birleşik K1
    b0 = bl.xs("K0", level="seviye"); b1 = bl.xs("K1", level="seviye")
    assert (b0 >= b1 - 1e-9).all()
    tek = k[~k.saldiri.str.startswith("birlesik")]
    assert (tek["gecerli_kacis_%"] <= tek["kacis_%"] + 1e-9).all()
    assert len(pd.read_csv(out / "temiz.csv")) == 4
    deney_calistir(dy, tmp_path / "sonuc", ayrintili=False)          # devam: yeni satır eklenmemeli
    assert len(pd.read_csv(out / "kosular.csv")) == 32
    main(["denetle", str(vy)])
    from ncaudit.report import rapor_uret
    r = rapor_uret(out, ["K0", "K1"])
    icerik = r.read_text(encoding="utf-8")
    assert "özellik uzayında" in icerik and "gerçek ağ paketi üretmez" in icerik
    assert (out / "ozet.csv").exists() and (out / "temiz_ozet.csv").exists()
    assert any(out.glob("gecerli_kacis*.png"))


def test_girdi_izinli_maske_kategorik_onehot():
    import textwrap
    from ncaudit.constraints.engine import seviye_kur
    from ncaudit.constraints.schema import yukle_metin
    from ncaudit.deney import _girdi_izinli
    from ncaudit.models.preprocess import OnIsleyici
    df = pd.DataFrame({"a": [0.0, 1.0, 2.0], "b": [1.0, 2.0, 3.0], "proto": ["tcp", "udp", "tcp"]})
    on = OnIsleyici.fit(df, ["a", "b"], ["proto"])
    t = yukle_metin(textwrap.dedent("""
        schema_version: 1
        features: {defaults: {type: auto}}
        levels:
          K0: {mutable: ['*'], bounds: data}
          K1: {mutable: [a], bounds: data}
    """))
    assert _girdi_izinli(seviye_kur(t, "K0", list(df.columns), train=df), on).tolist() == [True, True, True, True]
    # K1'de one-hot (proto) ve b değiştirilemez: K0 çıktısı bunları değiştirdiyse K1'de geçersiz sayılır
    assert _girdi_izinli(seviye_kur(t, "K1", list(df.columns), train=df), on).tolist() == [True, False, False, False]
