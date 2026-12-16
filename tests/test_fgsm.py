"""FGSM (ncaudit.attacks.fgsm) birim testleri: PGD'nin tek adımlı özel durumu olduğunu ve ε-topunda kaldığını sınar."""
import numpy as np

from ncaudit.attacks.fgsm import fgsm
from ncaudit.attacks.pgd import pgd
from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle_metin
from ncaudit.models.mlp import mlp_egit
from ncaudit.models.preprocess import OnIsleyici

from test_pgd import YAML, _veri


def _kur():
    df, y = _veri()
    on = OnIsleyici.fit(df, ["dur", "spkts", "sbytes", "rate"], ["proto"])
    m = mlp_egit(on.donustur(df), y, seed=0, epoch=5)
    for q in m.parameters():
        q.requires_grad_(False)
    t = yukle_metin(YAML)
    return df, y, on, m, t


def test_fgsm_tek_adimli_pgd_ile_ayni():
    df, y, on, m, t = _kur()
    s = seviye_kur(t, "K0", list(df.columns), train=df)
    orig = df[y == 1].reset_index(drop=True)
    a = fgsm(m, on, s, orig, eps=0.1)
    b = pgd(m, on, s, orig, 0.1, adim=1, alfa=0.1, baslangic=1)
    assert np.array_equal(a.x_adv, b.x_adv)
    assert np.array_equal(a.kacti, b.kacti)


def test_fgsm_eps_topunda_kalir_ve_k2_onarimina_uyar():
    df, y, on, m, t = _kur()
    orig = df[y == 1].reset_index(drop=True)
    X = on.donustur(orig)
    s0 = seviye_kur(t, "K0", list(df.columns), train=df)
    o = fgsm(m, on, s0, orig, eps=0.1)
    assert np.abs(o.x_adv - X).max() <= 0.1 + 1e-6
    s2 = seviye_kur(t, "K2", list(df.columns), train=df)
    o2 = fgsm(m, on, s2, orig, eps=0.1, mod="turevli")
    assert np.isfinite(o2.x_adv).all()
    assert o2.gecerli[~o2.kirpildi].all()            # onarılmış ve kırpılmamış her çıktı K2 kurallarına uyar
    assert (o2.ham_adv["proto"] == orig["proto"]).all()
