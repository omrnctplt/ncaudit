"""Ön işleme, metrikler ve MLP birim testleri."""
import numpy as np
import pandas as pd

from ncaudit.evaluation.metrics import temiz_metrikler
from ncaudit.models.mlp import mlp_egit, tahmin
from ncaudit.models.preprocess import OnIsleyici

TR = pd.DataFrame({"a": [0.0, 5.0, 10.0], "b": [1.0, 1.0, 3.0], "proto": ["tcp", "udp", "tcp"]})
TE = pd.DataFrame({"a": [20.0, -5.0], "b": [2.0, 1.0], "proto": ["icmp", "udp"]})


def test_onisleyici_yalniz_train_ile_fit_ve_kirpma():
    o = OnIsleyici.fit(TR, ["a", "b"], ["proto"])
    assert o.girdi_adlari == ["a", "b", "proto_tcp", "proto_udp"]
    X = o.donustur(TE)
    assert X.dtype == np.float32
    assert X[:, 0].tolist() == [1.0, 0.0]                 # train aralığı dışı kırpıldı
    assert X[:, 1].tolist() == [0.5, 0.0]
    assert X[0, 2:].tolist() == [0.0, 0.0]                # bilinmeyen kategori: tümü 0
    assert o.onehot_gruplari["proto"].tolist() == [2, 3]
    assert o.aralik.tolist() == [10.0, 2.0] and o.minimum.tolist() == [0.0, 1.0]


def test_temiz_metrikler():
    m = temiz_metrikler([1, 1, 0, 0, 1], [1, 0, 0, 1, 1])
    assert (m["tp"], m["fn"], m["tn"], m["fp"]) == (2, 1, 1, 1)
    assert abs(m["precision"] - 2 / 3) < 1e-12 and abs(m["recall"] - 2 / 3) < 1e-12
    assert abs(m["fpr"] - 0.5) < 1e-12 and abs(m["f1"] - 2 / 3) < 1e-12


def test_mlp_tohumla_tekrarlanabilir():
    rng = np.random.default_rng(0)
    X = rng.random((200, 5)).astype(np.float32)
    y = (X[:, 0] > 0.5).astype(int)
    p1 = tahmin(mlp_egit(X, y, seed=3, epoch=3), X)
    p2 = tahmin(mlp_egit(X, y, seed=3, epoch=3), X)
    assert (p1 == p2).all()


def test_cnn_cikis_bicimi_ve_tekrarlanabilirlik():
    from ncaudit.models.cnn import CNN1D, cnn_egit
    rng = np.random.default_rng(0)
    X = rng.random((120, 30)).astype(np.float32)
    y = (X[:, 0] > 0.5).astype(int)
    import torch
    assert CNN1D(30)(torch.from_numpy(X[:4])).shape == (4, 2)
    p1 = tahmin(cnn_egit(X, y, seed=1, epoch=2), X)
    p2 = tahmin(cnn_egit(X, y, seed=1, epoch=2), X)
    assert (p1 == p2).all()


def test_pgd_cnn_ile_calisir():
    import textwrap
    from ncaudit.attacks.pgd import pgd
    from ncaudit.constraints.engine import seviye_kur
    from ncaudit.constraints.schema import yukle_metin
    from ncaudit.models.cnn import cnn_egit
    rng = np.random.default_rng(0)
    sayisal = ["a", "b"] + [f"x{i}" for i in range(38)]          # 3 evrişim katmanı (k=5) için yeterli uzunluk
    df = pd.DataFrame({c: rng.random(150) for c in sayisal})
    df["proto"] = rng.choice(["tcp", "udp"], 150)
    y = (df.a > 0.5).astype(int).to_numpy()
    on = OnIsleyici.fit(df, sayisal, ["proto"])
    m = cnn_egit(on.donustur(df), y, seed=0, epoch=2)
    for q in m.parameters():
        q.requires_grad_(False)
    t = yukle_metin(textwrap.dedent("""
        schema_version: 1
        levels:
          K1: {mutable: [a, b], increase_only: [a], bounds: data}
        features: {defaults: {type: auto}}
    """))
    s = seviye_kur(t, "K1", list(df.columns), train=df)
    o = pgd(m, on, s, df[y == 1].reset_index(drop=True), eps=0.2, adim=5, baslangic=1, seed=0)
    assert np.isfinite(o.x_adv).all() and o.gecerli.all()


def test_xgb_belirlenimci():
    from ncaudit.models.xgb import xgb_egit, xgb_tahmin
    rng = np.random.default_rng(0)
    X = rng.random((300, 6)).astype(np.float32)
    y = (X[:, 0] + X[:, 1] > 1).astype(int)
    a = xgb_egit(X, y, seed=3).predict_proba(X)
    b = xgb_egit(X, y, seed=3).predict_proba(X)
    assert np.array_equal(a, b)
    assert set(np.unique(xgb_tahmin(xgb_egit(X, y, seed=3), X))) <= {0, 1}


def test_metin_sutun_sayisal_tipte_ise_acik_hata():
    import pytest
    from ncaudit.constraints.engine import seviye_kur
    from ncaudit.constraints.schema import SemaHatasi, yukle_metin
    t = yukle_metin("schema_version: 1\nlevels: {K1: {mutable: [a], bounds: data}}")
    with pytest.raises(SemaHatasi, match="type: cat"):
        seviye_kur(t, "K1", list(TR.columns), train=TR)
