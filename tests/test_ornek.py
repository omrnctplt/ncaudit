"""examples/ altındaki sentetik örneğin güvenceleri (model eğitimi yok, hızlı)."""
import importlib.util
from pathlib import Path

import pytest

from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import yukle
from ncaudit.data import veri_hazirla
from ncaudit.deney import deney_yukle

KOK = Path(__file__).resolve().parents[1]
ORNEK = KOK / "examples"
VERI_YAML = ORNEK / "ornek_veri.yaml"
DENEY_YAML = ORNEK / "ornek_deney.yaml"
SEVIYELER = ["K0", "K1", "K_generic", "K2"]


def _uretici():
    spec = importlib.util.spec_from_file_location("ornek_veri_uret", ORNEK / "ornek_veri_uret.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_ornek_yaml_yuklenir_ve_seviyeler_tanimli():
    tanim = yukle(VERI_YAML)
    assert list(tanim.seviyeler) == SEVIYELER
    assert tanim.seviyeler["K2"].perturb == ["sure", "paket", "bayt"]
    deney = deney_yukle(DENEY_YAML)
    assert set(deney["levels"]) <= set(tanim.seviyeler)
    assert deney["transfer"] == {"source": "mlp", "targets": ["xgb"]}


def test_commitli_csv_uretici_ciktisiyla_ayni():
    uretici = _uretici()
    beklenen = uretici.csv_metni(uretici.uret())
    mevcut = (ORNEK / "ornek_akislar.csv").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert mevcut == beklenen, "examples/ornek_akislar.csv eski: python examples/ornek_veri_uret.py ile yeniden üretin"


@pytest.mark.parametrize("tohum", [None, 1, 2, 3])
def test_temiz_veri_her_seviyede_tam_gecerli(tohum):
    tanim = yukle(VERI_YAML)
    split = deney_yukle(DENEY_YAML).get("split") if tohum is not None else None
    v = veri_hazirla(tanim, kok=ORNEK, seed=tohum, split=split)
    tr = v.train[v.ozellikler]
    te = v.test[v.ozellikler].reset_index(drop=True)
    for ad in SEVIYELER:
        s = seviye_kur(tanim, ad, v.ozellikler, train=tr)
        r = s.denetle(te, te)
        assert r.gecerli.all(), f"{ad}: temiz test verisinin %{100 * (1 - r.gecerli.mean()):.2f}'i geçersiz"
