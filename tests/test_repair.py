"""Onarım (ncaudit.constraints.repair), fit sabitleri ve params üzerine yazma testleri."""
import textwrap

import numpy as np
import pandas as pd
import pytest
import torch

from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.expr import TorchArkaUc
from ncaudit.constraints.repair import onar, onar_sozluk
from ncaudit.constraints.schema import SemaHatasi, yukle_metin

YAML = textwrap.dedent("""
    schema_version: 1
    params: {beta: 2}
    fit:
      olcek: {median: "sload / (sbytes / dur)", where: "dur > 0 and sbytes > 0"}
    features:
      defaults: {type: auto}
    levels:
      K2:
        mutable: [dur, spkts, sbytes, smean, sload]
        perturb: [dur, spkts, sbytes]
        increase_only: [dur, spkts, sbytes]
        bounds: data
        enforce_types: true
        relations:
          - name: smean_tanimi
            expr: "smean == round_half_up(safe_div(sbytes, spkts, 0))"
          - foreach: {c: [dur, sbytes]}
            name: "butce_{c}"
            expr: "orig({c}) == 0 or {c} <= {beta} * orig({c})"
        derived:
          - foreach: {c: [sbytes]}
            target: "{c}"
            expr: "max(min({c}, floor({beta} * orig({c}))), orig({c}))"
          - target: dur
            expr: "max(min(dur, {beta} * orig(dur)), orig(dur))"
          - target: smean
            expr: "where(spkts > 0, round_half_up(safe_div(sbytes, spkts, 1)), 0)"
          - target: sload
            expr: "where(dur > 0, olcek * safe_div(sbytes, dur, 0), orig(sload))"
""")
TRAIN = pd.DataFrame({"proto": ["tcp", "udp", "tcp", "tcp"], "dur": [0.5, 1.0, 2.0, 10.0],
                      "spkts": [1, 2, 4, 100], "sbytes": [40, 100, 400, 100000],
                      "smean": [40, 50, 100, 1000], "sload": [640.0, 800.0, 1600.0, 80000.0], "sttl": [31, 62, 62, 254]})


def test_fit_yalniz_trainden_ve_dogru_toplayici():
    s = seviye_kur(yukle_metin(YAML), "K2", list(TRAIN.columns), train=TRAIN)
    # sload / (sbytes/dur) = 640/80, 800/100, 1600/200, 80000/10000 = 8, 8, 8, 8
    assert s.sabitler == {"olcek": pytest.approx(8.0)}


def test_onarim_kurallari_saglar_ve_degistirilemezleri_korur():
    s = seviye_kur(yukle_metin(YAML), "K2", list(TRAIN.columns), train=TRAIN)
    o = TRAIN.iloc[[1, 2]].reset_index(drop=True)
    a = o.copy()
    a["sbytes"] = [500.7, 300.0]        # 1. satır: bütçe (2*100) aşılır; 2. satır: azaltma denenir
    a["dur"] = [0.4, 9.0]               # 1. satır: azaltma; 2. satır: bütçe (2*2) aşılır
    a["sttl"] = [99, 99]                # değiştirilemez
    a["smean"] = [7, 7]                 # perturb değil: onarımla hesaplanır
    r, kirpildi = onar(s, o, a)
    assert r["sbytes"].tolist() == [200.0, 400.0]
    assert r["dur"].tolist() == [1.0, 4.0]
    assert r["sttl"].tolist() == [62, 62]
    assert r["smean"].tolist() == [100.0, 100.0]
    assert r["sload"].tolist() == pytest.approx([8 * 200 / 1.0, 8 * 400 / 4.0])
    assert s.denetle(o, r).gecerli.all()
    assert not kirpildi.any()


def test_son_kirpma_isaretlenir():
    s = seviye_kur(yukle_metin(YAML), "K2", list(TRAIN.columns), train=TRAIN)
    o = TRAIN.iloc[[3]].reset_index(drop=True)
    a = o.copy()
    a["sbytes"] = [180000.0]            # bütçe izin verir (2*100000) ama train üst sınırı 100000
    r, kirpildi = onar(s, o, a)
    assert r["sbytes"].tolist() == [100000.0] and not kirpildi.any()   # 3. adımda sınıra kırpıldı (doğrudan)
    a["dur"] = [10.0]
    a["sbytes"] = [100000.0]
    o2 = o.assign(dur=[10.0], sload=[80000.0])
    r2, k2 = onar(s, o2, a.assign(spkts=[100]))
    assert s.denetle(o2, r2).gecerli.all()


def test_numpy_torch_ayni_ve_duz_gecis_gradyani():
    s = seviye_kur(yukle_metin(YAML), "K2", list(TRAIN.columns), train=TRAIN)
    o = TRAIN.iloc[[1, 2]].reset_index(drop=True)
    a = o.assign(sbytes=[150.3, 410.0], dur=[1.5, 2.5], spkts=[2.6, 4.0])
    np_out, _ = onar(s, o, a)
    say = ["dur", "spkts", "sbytes", "smean", "sload", "sttl"]
    O = {c: torch.tensor(o[c].to_numpy(float), dtype=torch.float64) for c in say}
    X = {c: torch.tensor(a[c].to_numpy(float), dtype=torch.float64, requires_grad=True) for c in say}
    t_out, _ = onar_sozluk(s, X, O, TorchArkaUc(duz_gecis=True), {"proto": o["proto"].to_numpy()})
    for c in t_out:
        assert np.allclose(t_out[c].detach().numpy(), np_out[c].to_numpy()), c
    t_out["smean"].sum().backward()
    assert X["sbytes"].grad is not None and X["sbytes"].grad.abs().sum() > 0   # yuvarlamaya rağmen gradyan var
    # düz geçiş kapalıyken floor gradyanı keser
    X2 = {c: torch.tensor(a[c].to_numpy(float), dtype=torch.float64, requires_grad=True) for c in say}
    t2, _ = onar_sozluk(s, X2, O, TorchArkaUc(duz_gecis=False), {"proto": o["proto"].to_numpy()})
    t2["smean"].sum().backward()
    assert X2["sbytes"].grad is None or X2["sbytes"].grad.abs().sum() == 0


def test_params_uzerine_yazma():
    t = yukle_metin(YAML, params={"beta": 5})
    assert "5 * orig(dur)" in t.seviyeler["K2"].relations[1].ifade.kaynak
    with pytest.raises(SemaHatasi, match="tanımlı olmayan"):
        yukle_metin(YAML, params={"gama": 1})


@pytest.mark.parametrize("fit, mesaj", [
    ("fit: {a: {median: 'x', mean: 'x'}}", "tam olarak bir"),
    ("fit: {a: {sum: 'x'}}", "bilinmeyen anahtar"),
    ("fit: {a: {median: 'x <= 1'}}", "sayısal"),
    ("fit: {a: {median: 'orig(x)'}}", "orig"),
    ("fit: {a: {median: 'x', where: 'x + 1'}}", "karşılaştırma"),
    ("params: {a: 1}\nfit: {a: {median: 'x'}}", "params"),
])
def test_fit_sema_hatalari(fit, mesaj):
    with pytest.raises(SemaHatasi, match=mesaj):
        yukle_metin(f"schema_version: 1\n{fit}\nlevels: {{A: {{}}}}")


def test_fit_train_ister():
    with pytest.raises(SemaHatasi, match="train"):
        seviye_kur(yukle_metin(YAML.replace("bounds: data", "bounds: none").replace("type: auto", "type: real")),
                   "K2", list(TRAIN.columns))


def test_sonlu_olmayan_param_reddedilir():
    with pytest.raises(SemaHatasi, match="sonlu"):
        yukle_metin(YAML, params={"beta": float("inf")})
