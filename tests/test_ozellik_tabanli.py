"""Özellik tabanlı (property-based) testler: kısıt motoru rastgele üretilmiş girdilerde kurallarını hiç bozmuyor mu?

hypothesis her testte yüzlerce rastgele (orijinal satır, saldırı sonrası değer) çifti üretir; bir özellik bozulursa en küçük
karşı örneği bulup raporlar. Sınanan özellikler (öneri metni, gereksinimler):
  1. K1 onarımının çıktısı %100 K1-geçerlidir (hangi değer gelirse gelsin).
  2. K2 onarımının kırpılmayan her çıktısı K2-geçerlidir.
  3. Değiştirilemez sütunlar değişmez; yalnız artırılabilir sütunlar azalmaz; tamsayı sütunlar tamsayı kalır.
  4. Onarım eşgüçlüdür (idempotent): onarılmış bir örneği yeniden onarmak onu değiştirmez.
  5. Bozulmamış (orijinal) örnek her seviyede geçerlidir.
"""
import textwrap

import numpy as np
import pandas as pd
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.repair import onar
from ncaudit.constraints.schema import yukle_metin

YAML = textwrap.dedent("""
    schema_version: 1
    params: {beta: 2}
    features:
      defaults: {type: auto}
    levels:
      K1:
        mutable: [dur, spkts, sbytes]
        increase_only: [dur, spkts, sbytes]
        bounds: data
      K2:
        mutable: [dur, spkts, sbytes, rate, smean]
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
            rtol: 1.0e-9
          - name: smean_tanimi
            expr: "smean == floor(sbytes / spkts)"
        derived:
          - foreach: {c: [dur, spkts, sbytes]}
            target: "{c}"
            expr: "max(min({c}, {beta} * orig({c})), orig({c}))"
          - target: rate
            expr: "where(dur > 0, safe_div(spkts - 1, dur, 0), orig(rate))"
          - target: smean
            expr: "floor(safe_div(sbytes, spkts, 0))"
""")

SUTUNLAR = ["dur", "spkts", "sbytes", "rate", "smean", "sttl"]


def _train(n=400, seed=0):
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.001, 5, n)
    spkts = rng.integers(2, 50, n).astype(float)
    sbytes = spkts * rng.integers(40, 1400, n)
    return pd.DataFrame({"dur": dur, "spkts": spkts, "sbytes": sbytes, "rate": (spkts - 1) / dur,
                         "smean": np.floor(sbytes / spkts), "sttl": rng.choice([31.0, 62.0, 254.0], n)})


TRAIN = _train()
TANIM = yukle_metin(YAML)
SEV = {k: seviye_kur(TANIM, k, SUTUNLAR, train=TRAIN) for k in ("K1", "K2")}

# satır seçimi + her sayısal sütun için rastgele çarpan ve kayma (negatif, sıfır, çok büyük değerler dahil)
deger = st.floats(min_value=-1e7, max_value=1e7, allow_nan=False, allow_infinity=False)
ornek = st.lists(st.tuples(st.integers(0, len(TRAIN) - 1), st.lists(deger, min_size=len(SUTUNLAR), max_size=len(SUTUNLAR))),
                 min_size=1, max_size=20)
AYAR = settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])


def _cift(veri):
    idx = [i for i, _ in veri]
    orig = TRAIN.iloc[idx].reset_index(drop=True)
    adv = pd.DataFrame([v for _, v in veri], columns=SUTUNLAR)
    yakin = orig * (1 + np.tanh(adv / 1e6))         # orijinale yakın (×0..×2); serbest: tamamen keyfi değer
    return orig, yakin, adv


@AYAR
@given(ornek)
def test_k1_onarimi_her_zaman_k1_gecerli(veri):
    orig, yakin, serbest = _cift(veri)
    for adv in (yakin, serbest):
        R, kirpildi = onar(SEV["K1"], orig, adv)
        assert SEV["K1"].denetle(orig, R).gecerli.all()


@AYAR
@given(ornek)
def test_k2_onarimi_kirpilmayan_her_ciktida_k2_gecerli(veri):
    orig, yakin, serbest = _cift(veri)
    for adv in (yakin, serbest):
        R, kirpildi = onar(SEV["K2"], orig, adv)
        g = SEV["K2"].denetle(orig, R).gecerli
        assert g[~kirpildi].all()


@AYAR
@given(ornek)
def test_degismezler_ve_yalniz_artirma_korunur(veri):
    orig, yakin, serbest = _cift(veri)
    for k, s in SEV.items():
        for adv in (yakin, serbest):
            R, _ = onar(s, orig, adv)
            assert (R["sttl"].to_numpy() == orig["sttl"].to_numpy()).all(), k              # hiçbir seviyede değişmez
            for c in ("dur", "spkts", "sbytes"):
                assert (R[c].to_numpy() >= orig[c].to_numpy()).all(), (k, c)
    R, _ = onar(SEV["K2"], orig, serbest)
    for c in ("spkts", "sbytes", "smean"):
        assert np.array_equal(R[c].to_numpy(), np.round(R[c].to_numpy())), c


@AYAR
@given(ornek)
def test_onarim_esguclu(veri):
    orig, yakin, serbest = _cift(veri)
    for s in SEV.values():
        for adv in (yakin, serbest):
            R1, _ = onar(s, orig, adv)
            R2, _ = onar(s, orig, R1)
            pd.testing.assert_frame_equal(R1, R2)


@AYAR
@given(st.lists(st.integers(0, len(TRAIN) - 1), min_size=1, max_size=30))
def test_orijinal_ornek_her_seviyede_gecerli(idx):
    orig = TRAIN.iloc[idx].reset_index(drop=True)
    for s in SEV.values():
        assert s.denetle(orig, orig.copy()).gecerli.all()
