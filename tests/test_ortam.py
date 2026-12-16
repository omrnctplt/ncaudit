"""Ortam duman testi: temel kütüphaneler yükleniyor mu, torch CPU'da çalışıyor mu."""
import importlib

import pytest

MODULLER = ["torch", "numpy", "pandas", "sklearn", "scipy", "art", "matplotlib", "yaml", "ncaudit"]


@pytest.mark.parametrize("ad", MODULLER)
def test_import(ad):
    importlib.import_module(ad)


def test_torch_cpu():
    import torch

    x = torch.ones(3, 3)
    assert (x @ x).sum().item() == 27.0
    assert x.device.type == "cpu"


def test_yaml_okuma():
    import yaml

    assert yaml.safe_load("a: 1\nb: [x, y]") == {"a": 1, "b": ["x", "y"]}
