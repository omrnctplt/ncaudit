"""İstatistik yardımcıları testleri."""
import numpy as np
import pytest

from ncaudit.stats import bootstrap_ga, eslestirilmis_etki, holm, wilcoxon_tek_yonlu


def test_wilcoxon_tek_yonlu_kesin_en_kucuk_p():
    a = np.arange(10) + 10.0
    b = np.arange(10) + 0.0
    r = wilcoxon_tek_yonlu(a, b, "greater")
    assert r["p"] == pytest.approx(1 / 2 ** 10)          # 10 tekrar, hepsi aynı yönde: kesin en küçük p
    assert wilcoxon_tek_yonlu(a, b, "less")["p"] > 0.99
    assert wilcoxon_tek_yonlu(a, a)["p"] == 1.0


def test_holm_bilinen_ornek():
    r = holm({"H1": 0.01, "H2": 0.04, "H3": 0.03})
    # sıralı: 0.01 ≤ .05/3 → red; 0.03 > .05/2 = 0.025 → red değil ve sonrakiler de durur
    assert r["H1"]["reddedildi"] and not r["H3"]["reddedildi"] and not r["H2"]["reddedildi"]
    assert r["H1"]["p_holm"] == pytest.approx(0.03)
    assert r["H3"]["p_holm"] == pytest.approx(0.06)
    assert r["H2"]["p_holm"] == pytest.approx(0.06)          # monoton
    r2 = holm({"a": 0.02, "b": 0.03})
    assert r2["a"]["reddedildi"] and r2["b"]["reddedildi"]           # 0.02 ≤ 0.025, sonra 0.03 ≤ 0.05
    r3 = holm({"a": 0.03, "b": 0.04})
    assert not r3["a"]["reddedildi"] and not r3["b"]["reddedildi"]   # 0.03 > 0.025: durur


def test_bootstrap_ve_etki():
    lo, hi = bootstrap_ga(np.r_[np.ones(50), np.zeros(50)], seed=1)
    assert 0.35 < lo < 0.5 < hi < 0.65
    e = eslestirilmis_etki([3, 4, 5], [1, 1, 1])
    assert e["ort_fark"] == pytest.approx(3.0) and e["rank_biserial"] == pytest.approx(1.0)


def test_hodges_lehmann():
    from ncaudit.stats import hodges_lehmann
    a = np.array([5.0, 6, 7, 8, 9, 10, 11, 12, 13, 14])
    b = np.zeros(10)
    r = hodges_lehmann(a, b)
    assert r["hl"] == pytest.approx(9.5)                       # simetrik farklarda medyan
    assert r["ga_alt"] <= r["hl"] <= r["ga_ust"]
    assert 0.94 <= r["gercek_guven"] <= 0.97                   # n = 10 için kesin güven ≈ %95,1
