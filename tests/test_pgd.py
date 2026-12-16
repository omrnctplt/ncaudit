"""PGD (ncaudit.attacks.pgd) birim testleri: sentetik veri, küçük MLP."""
import textwrap

import numpy as np
import pandas as pd
import torch

from ncaudit.attacks.pgd import pgd
from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle_metin
from ncaudit.models.mlp import mlp_egit
from ncaudit.models.preprocess import OnIsleyici

YAML = textwrap.dedent("""
    schema_version: 1
    params: {beta: 2}
    features:
      defaults: {type: auto}
    levels:
      K0:
        mutable: ['*']
        bounds: data
      K2:
        mutable: [dur, spkts, sbytes, rate]
        perturb: [dur, spkts, sbytes]
        increase_only: [dur, spkts, sbytes]
        bounds: data
        enforce_types: true
        relations:
          - foreach: {c: [dur, spkts, sbytes]}
            name: "butce_{c}"
            expr: "{c} <= {beta} * orig({c})"
            atol: 1.0e-9
          - name: rate_tanimi
            expr: "dur == 0 or rate == (spkts - 1) / dur"
            rtol: 0.01
        derived:
          - foreach: {c: [dur, spkts, sbytes]}
            target: "{c}"
            expr: "max(min({c}, {beta} * orig({c})), orig({c}))"
          - target: rate
            expr: "where(dur > 0, safe_div(spkts - 1, dur, 0), orig(rate))"
""")


def _veri(n=600, seed=0):
    rng = np.random.default_rng(seed)
    dur = np.where(rng.random(n) < 0.3, rng.uniform(1e-7, 1e-5, n), rng.uniform(0.01, 5, n))
    spkts = rng.integers(2, 50, n).astype(float)
    sbytes = spkts * rng.integers(40, 1400, n)
    y = (sbytes / spkts > 600).astype(int)
    df = pd.DataFrame({"dur": dur, "spkts": spkts, "sbytes": sbytes, "rate": (spkts - 1) / dur,
                       "proto": np.where(rng.random(n) < 0.5, "tcp", "udp")})
    return df, y


def test_turevli_pgd_kucuk_surede_nan_uretmez_ve_kurallara_uyar():
    df, y = _veri()
    on = OnIsleyici.fit(df, ["dur", "spkts", "sbytes", "rate"], ["proto"])
    m = mlp_egit(on.donustur(df), y, seed=0, epoch=5)
    for q in m.parameters():
        q.requires_grad_(False)
    s = seviye_kur(yukle_metin(YAML), "K2", list(df.columns), train=df)
    hedef = df[y == 1].reset_index(drop=True)
    o = pgd(m, on, s, hedef, eps=0.3, adim=10, baslangic=2, mod="turevli", seed=0)
    assert np.isfinite(o.x_adv).all()
    assert np.isfinite(o.ham_adv[["dur", "spkts", "sbytes", "rate"]].to_numpy(float)).all()
    # kırpılmamış satırlarda bütçe ve tanım kuralları sağlanmalı
    t = o.denetim[~o.kirpildi]
    assert not t["iliski:butce_dur"].any() and not t["iliski:butce_sbytes"].any()
    assert (o.ham_adv.dur >= hedef.dur - 1e-15).all()       # yalnızca artırılabilir
    # kaçan ve geçerli sayılan her satır gerçekten kurallara uyuyor
    assert not o.denetim[o.kacti & o.gecerli].any(axis=None)


def test_k0_ham_degerler_kirpilmis_girdiyle_tutarli():
    df, y = _veri(200, 1)
    on = OnIsleyici.fit(df, ["dur", "spkts", "sbytes", "rate"], ["proto"])
    m = mlp_egit(on.donustur(df), y, seed=0, epoch=3)
    for q in m.parameters():
        q.requires_grad_(False)
    s = seviye_kur(yukle_metin(YAML), "K0", list(df.columns), train=df)
    o = pgd(m, on, s, df[y == 1].reset_index(drop=True), eps=0.5, adim=5, baslangic=1, seed=0)
    assert not o.denetim["sinir_disi"].any()


YAML_CEZA = textwrap.dedent("""
    schema_version: 1
    features:
      defaults: {type: auto}
    levels:
      G:
        mutable: [sbytes, spkts]
        increase_only: [sbytes, spkts]
        bounds: data
        relations:
          - name: paket_boyu
            expr: "sbytes <= 1500 * spkts"
""")


def test_ihlal_cezasi_ihlali_azaltir_ve_aktarim_calisir():
    from ncaudit.attacks.aktarim import aktarim_degerlendir
    from ncaudit.models.mlp import tahmin
    df, y = _veri(800, 2)
    on = OnIsleyici.fit(df, ["dur", "spkts", "sbytes", "rate"], ["proto"])
    m = mlp_egit(on.donustur(df), y, seed=0, epoch=5)
    for q in m.parameters():
        q.requires_grad_(False)
    s = seviye_kur(yukle_metin(YAML_CEZA), "G", list(df.columns), train=df)
    hedef = df[y == 0].reset_index(drop=True)          # 0 sınıfını 1'e iten saldırı: sbytes'ı artırmak ister
    o0 = pgd(m, on, s, hedef, eps=0.5, adim=20, baslangic=1, seed=0, hedef_sinif=0)
    o1 = pgd(m, on, s, hedef, eps=0.5, adim=20, baslangic=1, seed=0, hedef_sinif=0, ceza=10.0)
    ihl0 = o0.denetim["iliski:paket_boyu"].mean()
    ihl1 = o1.denetim["iliski:paket_boyu"].mean()
    assert ihl1 < ihl0 or ihl0 == 0
    r = aktarim_degerlendir(o1, on.donustur(hedef), lambda X: tahmin(m, X), saldiri_sinifi=0)
    assert 0 <= r["gecerli_kacis_%"] <= r["kacis_%"] <= 100


def test_durdurma_olcutu_gecerli_kacis_ve_monotonluk():
    """2026-11-29 düzeltmesi: arama yalnız GEÇERLİ kaçışta durur. (1) bulunan (baslangic >= 0) her örnek kaçmış ve geçerlidir;
    (2) α sabitken adım sayısı artınca geçerli kaçış kümesi küçülmez (eski kural ilk ham kaçışta durduğu için bunu bozabiliyordu)."""
    df, y = _veri(800, 2)
    on = OnIsleyici.fit(df, ["dur", "spkts", "sbytes", "rate"], ["proto"])
    m = mlp_egit(on.donustur(df), y, seed=0, epoch=5)
    for q in m.parameters():
        q.requires_grad_(False)
    s = seviye_kur(yukle_metin(YAML_CEZA), "G", list(df.columns), train=df)
    hedef = df[y == 0].reset_index(drop=True)
    kisa = pgd(m, on, s, hedef, eps=0.5, adim=10, alfa=0.05, baslangic=2, seed=0, hedef_sinif=0)
    uzun = pgd(m, on, s, hedef, eps=0.5, adim=40, alfa=0.05, baslangic=2, seed=0, hedef_sinif=0)
    for o in (kisa, uzun):
        b = o.baslangic >= 0
        assert (o.kacti[b] & o.gecerli[b]).all()
        assert ((o.kacti & o.gecerli) <= b).all()          # geçerli kaçış ancak bulunanlarda
    assert ((kisa.kacti & kisa.gecerli) <= (uzun.kacti & uzun.gecerli)).all()
