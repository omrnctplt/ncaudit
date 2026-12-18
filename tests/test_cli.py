"""Komut satırı arayüzü: sürüm, hata mesajları ve rapor alt komutu (ham veri gerektirmez)."""
import subprocess
import sys

import pandas as pd
import pytest

import ncaudit
from ncaudit.cli import main


def _calistir(*arg):
    return subprocess.run([sys.executable, "-m", "ncaudit.cli", *arg], capture_output=True, text=True,
                          encoding="utf-8", timeout=300)


def test_surum(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
    assert capsys.readouterr().out.strip() == f"ncaudit {ncaudit.__version__}"


def test_yardim_yonlendirilmis_ciktida_turkce_karakter():
    r = _calistir("--help")
    assert r.returncode == 0
    assert "için" in r.stdout


def test_olmayan_yaml_tek_satir_hata(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        main(["denetle", str(tmp_path / "yok.yaml")])
    assert e.value.code == 2
    hata = capsys.readouterr().err
    assert hata.startswith("ncaudit: hata: ")
    assert hata.count("\n") == 1


def test_sema_hatali_yaml(tmp_path, capsys):
    yol = tmp_path / "bozuk.yaml"
    yol.write_text("schema_version: 1\nbilinmeyen_anahtar: 3\n", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        main(["denetle", str(yol)])
    assert e.value.code == 2
    hata = capsys.readouterr().err
    assert hata.startswith("ncaudit: hata: ")
    assert hata.count("\n") == 1


def test_bozuk_yaml_sozdizimi(tmp_path, capsys):
    yol = tmp_path / "bozuk.yaml"
    yol.write_text("a: [1, 2\n", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        main(["denetle", str(yol)])
    assert e.value.code == 2
    assert capsys.readouterr().err.startswith("ncaudit: hata: ")


def test_deney_olmayan_dosya_traceback_basmaz(tmp_path):
    r = _calistir("deney", str(tmp_path / "yok.yaml"), "--out", str(tmp_path / "sonuc"))
    assert r.returncode == 2
    assert r.stderr.startswith("ncaudit: hata: ")
    assert "Traceback" not in r.stderr


def test_rapor_sahte_kosulardan_html_uretir(tmp_path, capsys):
    klasor = tmp_path / "sahte_deney"
    klasor.mkdir()
    satirlar = [{"saldiri": "birlesik", "model": "mlp", "seviye": sv, "parametreler": "{}", "split_seed": t,
                 "kacis_%": 50.0 + t, "gecerli_kacis_%": 30.0 + t + (5 if sv == "K0" else 0), "gecerli_%": 80.0,
                 "L0": 3.0, "L2": 0.5, "Linf": 0.15}
                for sv in ("K0", "K1") for t in (0, 1, 2)]
    pd.DataFrame(satirlar).to_csv(klasor / "kosular.csv", index=False)
    main(["rapor", str(klasor)])
    assert "Rapor:" in capsys.readouterr().out
    html = (klasor / "rapor.html").read_text(encoding="utf-8")
    assert "sahte_deney" in html
    assert (klasor / "ozet.csv").exists()
    assert (klasor / "gecerli_kacis.png").exists()
