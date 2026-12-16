"""YAML şeması (ncaudit.constraints.schema) birim testleri."""
import textwrap

import pytest

from ncaudit.constraints.schema import SemaHatasi, desenleri_coz, yukle_metin

TEMEL = textwrap.dedent("""
    schema_version: 1
    params: {beta: 2}
    features:
      defaults: {type: real}
      rules:
        - match: [spkts, sbytes]
          type: int
    levels:
      K1:
        mutable: [dur, spkts, sbytes, smean]
        increase_only: [dur, spkts, sbytes]
        bounds: data
        relations:
          - name: paket_boyutu
            expr: "sbytes <= 1504 * spkts"
          - foreach: {c: [dur, spkts]}
            name: "butce_{c}"
            expr: "{c} <= {beta} * orig({c})"
        derived:
          - target: smean
            expr: "round_half_up(safe_div(sbytes, spkts, 0))"
      K2:
        extends: K1
        mutable: [dur, spkts, sbytes]
        enforce_types: true
        add_relations:
          - name: alt_boyut
            expr: "sbytes >= 24 * spkts"
""")


def test_temel_yukleme_ve_foreach_acilimi():
    t = yukle_metin(TEMEL)
    k1 = t.seviyeler["K1"]
    assert [r.ad for r in k1.relations] == ["paket_boyutu", "butce_dur", "butce_spkts"]
    assert k1.relations[1].ifade.kaynak == "dur <= 2 * orig(dur)"
    assert k1.derived[0].hedef == "smean" and not k1.derived[0].ifade.mantiksal
    assert k1.bounds == "data" and k1.enforce_types is False


def test_extends_uzerine_yazar_ve_add_ekler():
    t = yukle_metin(TEMEL)
    k1, k2 = t.seviyeler["K1"], t.seviyeler["K2"]
    assert k2.mutable == ["dur", "spkts", "sbytes"]          # üzerine yazıldı
    assert k2.increase_only == k1.increase_only               # devralındı
    assert k2.enforce_types is True
    assert [r.ad for r in k2.relations] == ["paket_boyutu", "butce_dur", "butce_spkts", "alt_boyut"]
    assert [r.ad for r in k1.relations] == ["paket_boyutu", "butce_dur", "butce_spkts"]  # K1 etkilenmedi


def test_foreach_kartezyen_carpim():
    t = yukle_metin(textwrap.dedent("""
        schema_version: 1
        levels:
          G:
            relations:
              - foreach: {e: [s, d], port: [80, 443]}
                name: "minmax_{e}_{port}"
                expr: "bytes_out_min_{e}_{port} <= bytes_out_max_{e}_{port}"
    """))
    assert [r.ad for r in t.seviyeler["G"].relations] == ["minmax_s_80", "minmax_s_443", "minmax_d_80", "minmax_d_443"]


def test_desen_cozme():
    cols = ["bytes_out_sum_s_80", "bytes_out_sum_d_80", "dur"]
    assert desenleri_coz(["bytes_out_*_s_*", "dur"], cols, "x") == ["bytes_out_sum_s_80", "dur"]
    assert desenleri_coz(["*"], cols, "x") == cols
    with pytest.raises(SemaHatasi, match="hiçbir sütuna"):
        desenleri_coz(["yok"], cols, "levels.K1.mutable")


@pytest.mark.parametrize("ek, mesaj", [
    ("schema_version: 2\nlevels: {A: {}}", "sürüm 1"),
    ("schema_version: 1", "zorunlu anahtar eksik"),
    ("schema_version: 1\nlevels: {}", "en az bir seviye"),
    ("schema_version: 1\nlevel: {A: {}}\nlevels: {A: {}}", "bilinmeyen anahtar"),
    ("schema_version: 1\nlevels: {A: {mutabel: [x]}}", "bilinmeyen anahtar"),
    ("schema_version: 1\nlevels: {A: {bounds: train}}", "bounds"),
    ("schema_version: 1\nlevels: {A: {extends: B}}", "'B' adlı seviye yok"),
    ("schema_version: 1\nlevels: {A: {extends: B}, B: {extends: A}}", "döngüsel"),
    ("schema_version: 1\nlevels: {A: {add_relations: []}}", "extends"),
    ("schema_version: 1\nlevels: {A: {relations: [{name: r, expr: 'x + 1'}]}}", "karşılaştırma olmalı"),
    ("schema_version: 1\nlevels: {A: {derived: [{target: t, expr: 'x <= 1'}]}}", "sayısal bir ifade"),
    ("schema_version: 1\nlevels: {A: {relations: [{name: r, expr: \"__import__('os')\"}]}}", "Bilinmeyen fonksiyon"),
    ("schema_version: 1\nlevels: {A: {relations: [{name: 'r_{k}', expr: 'x <= 1'}]}}", "tanımsız şablon"),
    ("schema_version: 1\nlevels: {A: {relations: [{name: r, expr: 'x <= 1'}, {name: r, expr: 'y <= 1'}]}}", "aynı ad"),
    ("schema_version: 1\nlevels: {A: {relations: [{name: r, expr: 'x <= 1', atol: -1}]}}", "negatif olmayan"),
    ("schema_version: 1\nparams: {beta: iki}\nlevels: {A: {}}", "sayısal değer"),
    ("schema_version: 1\nfeatures: {rules: [{match: x, type: float}]}\nlevels: {A: {}}", "type"),
    ("schema_version: 1\nfeatures: {table: {path: m.csv}}\nlevels: {A: {}}", "zorunlu anahtar eksik"),
    ("schema_version: 1\nlevels: [A]", "sözlüğü olmalı"),
    ("schema_version: 1\nlevels: {A: {relations: [{name: r, expr: 'x <= 1', foreach: {k: []}}]}}", "boş olmayan"),
    (": : :", "YAML okunamadı"),
])
def test_hatali_dosyalar_yerini_soyleyen_hata_verir(ek, mesaj):
    with pytest.raises(SemaHatasi, match=mesaj):
        yukle_metin(ek)
