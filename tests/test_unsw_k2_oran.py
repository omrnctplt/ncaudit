"""Regresyon: UNSW-NB15 K2 denetleyicisi türetilmiş oran sütunlarını (sload, dload, sinpkt, dinpkt) temel sütunlara bağlar.

Hata (2026-11-30): bu sütunlar K2 onarımında türetiliyordu ama denetleyicide ilişkileri yoktu; temel sütunları değiştirip türetilmiş
sütunu eski hâlinde bırakan (ya da serbestçe değiştiren) çıktılar K2-geçerli sayılıyordu. Gerçek veri gerektirir; yoksa atlanır.
"""
from pathlib import Path

import numpy as np
import pytest

VERI = Path("data/raw")
pytestmark = pytest.mark.skipif(not any(VERI.glob("UNSW_NB15_*.csv")), reason="UNSW-NB15 ham verisi yok")

YENI = ["iliski:sload_oran", "iliski:dload_oran", "iliski:sinpkt_oran", "iliski:dinpkt_oran"]


@pytest.fixture(scope="module")
def ortam():
    from ncaudit.constraints.engine import seviye_kur
    from ncaudit.constraints.schema import yukle
    from ncaudit.data import veri_hazirla

    t = yukle("configs/datasets/unsw_nb15.yaml")
    v = veri_hazirla(t, seed=1)
    tr = v.train[v.ozellikler]
    te = v.test[v.ozellikler][v.y("test") == 1]
    S = te[(te.dur > 0) & (te.sbytes > 0) & (te.dbytes > 0) & (te.spkts > 1) & (te.dpkts > 1)]
    S = S.sample(500, random_state=0).reset_index(drop=True)
    lv = {k: seviye_kur(t, k, v.ozellikler, train=tr) for k in ["K2", "K_generic_onarimli"]}
    return S, lv


def _artir(S, rng):
    A = S.copy()
    for c in ["dur", "spkts", "sbytes", "sjit", "ackdat"]:
        A[c] = S[c] * (1 + rng.uniform(0.1, 0.8, len(S)))
    return A


def test_k2_onarim_ciktisi_yeni_iliskileri_saglar(ortam):
    from ncaudit.constraints.repair import onar

    S, lv = ortam
    R, _ = onar(lv["K2"], S, _artir(S, np.random.default_rng(0)))
    tb = lv["K2"].denetle(S, R).tablo
    for c in YENI:
        assert tb[c].mean() == 0, c


def test_temel_degisip_turetilmis_eski_kalirsa_reddedilir(ortam):
    S, lv = ortam
    B = S.copy()
    B["sbytes"] = np.floor(S.sbytes * 1.5)        # sload eski değerinde kalıyor
    assert lv["K2"].denetle(S, B).tablo["iliski:sload_oran"].mean() == 1
    B = S.copy()
    B["dur"] = S.dur * 1.5                        # sinpkt eski değerinde kalıyor
    assert lv["K2"].denetle(S, B).tablo["iliski:sinpkt_oran"].mean() == 1


def test_genel_onarim_ciktisi_k2_de_reddedilir(ortam):
    """K_generic onarımı oranları korumaz; eski boşlukta bu çıktılar K2'de geçerli sayılıyordu."""
    from ncaudit.constraints.repair import onar

    S, lv = ortam
    R, _ = onar(lv["K_generic_onarimli"], S, _artir(S, np.random.default_rng(1)))
    tb = lv["K2"].denetle(S, R).tablo
    assert tb[YENI].any(axis=1).mean() > 0.5
