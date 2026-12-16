"""Kısıt motoru / denetleyici (ncaudit.constraints.engine) birim testleri."""
import textwrap

import numpy as np
import pandas as pd
import pytest

from ncaudit.constraints.engine import seviye_kur
from ncaudit.constraints.schema import SemaHatasi, yukle_metin

YAML = textwrap.dedent("""
    schema_version: 1
    params: {beta: 2}
    features:
      defaults: {type: real}
      rules:
        - match: [spkts, sbytes, smean]
          type: int
        - match: proto
          type: cat
    levels:
      K0:
        mutable: ['*']
        bounds: data
      K1:
        mutable: [dur, spkts, sbytes, smean]
        increase_only: [dur, spkts, sbytes]
        bounds: data
      K2:
        extends: K1
        enforce_types: true
        relations:
          - name: smean_tanimi
            expr: "smean == round_half_up(safe_div(sbytes, spkts, 0))"
          - name: paket_boyutu
            expr: "spkts == 0 or sbytes <= 1504 * spkts"
          - foreach: {c: [dur, sbytes]}
            name: "butce_{c}"
            expr: "{c} <= {beta} * orig({c})"
""")

TRAIN = pd.DataFrame({"proto": ["tcp", "udp", "tcp"], "dur": [0.0, 1.0, 10.0], "spkts": [1, 2, 100],
                      "sbytes": [40, 100, 10000], "smean": [40, 50, 100], "sttl": [31, 62, 254]})


def kur(seviye, tablo=None):
    return seviye_kur(yukle_metin(YAML), seviye, list(TRAIN.columns), train=TRAIN, tablo=tablo)


def satir(**kw):
    base = {"proto": "tcp", "dur": 1.0, "spkts": 2, "sbytes": 100, "smean": 50, "sttl": 62}
    base.update(kw)
    return base


def denetle(seviye, orig_rows, adv_rows):
    s = kur(seviye)
    return s.denetle(pd.DataFrame(orig_rows), pd.DataFrame(adv_rows))


def test_cozum_maskeler_tipler_sinirlar():
    s = kur("K1")
    assert s.degistirilebilir == ["dur", "spkts", "sbytes", "smean"]
    assert s.increase_only.tolist() == [False, True, True, True, False, False]
    assert s.tipler["proto"] == "cat" and s.tipler["spkts"] == "int" and s.tipler["dur"] == "real"
    i = s.sutun("sbytes")
    assert (s.alt[i], s.ust[i]) == (40.0, 10000.0)
    assert np.isnan(s.alt[s.sutun("proto")])


def test_temiz_ornek_her_seviyede_gecerli():
    for sev in ("K0", "K1", "K2"):
        r = denetle(sev, [satir()], [satir()])
        assert r.gecerli.tolist() == [True], sev


def test_izinsiz_degisim_sayisal_ve_kategorik():
    r = denetle("K1", [satir(), satir()], [satir(sttl=63), satir(proto="udp")])
    assert r.tablo["izinsiz_degisim"].tolist() == [True, True]
    # K0'da her şey değişebilir
    assert denetle("K0", [satir()], [satir(sttl=63)]).gecerli.tolist() == [True]


def test_kucuk_kayan_nokta_kirintisi_degisim_sayilmaz():
    r = denetle("K1", [satir(sttl=62.0)], [satir(sttl=62.0 + 1e-12)])
    assert r.gecerli.tolist() == [True]


def test_buyuk_degerlerde_kucuk_degisim_yakalanir():
    # M3.4 çapraz doğrulamada bulunan hata: göreli tolerans 1e-9 iken 1,3e9 değerindeki +1 değişim görünmüyordu
    r = denetle("K1", [satir(sttl=1.3e9)], [satir(sttl=1.3e9 + 1)])
    assert r.tablo["izinsiz_degisim"].tolist() == [True]
    s = kur("K1")
    i = s.sutun("sbytes")
    s.ust[i] = 3.0e9
    o, a = pd.DataFrame([satir(sbytes=3.0e9)]), pd.DataFrame([satir(sbytes=3.0e9 + 1)])
    assert s.denetle(o, a).tablo["sinir_disi"].tolist() == [True]


def test_azalma_yalnizca_artirilabilirlerde():
    r = denetle("K1", [satir(), satir()], [satir(sbytes=90), satir(smean=40)])
    assert r.tablo["azalma"].tolist() == [True, False]


def test_sinir_disi():
    r = denetle("K1", [satir(), satir()], [satir(sbytes=10001), satir(dur=10.0)])
    assert r.tablo["sinir_disi"].tolist() == [True, False]


def test_tip_ihlali_yalnizca_enforce_types_ile():
    assert denetle("K1", [satir()], [satir(sbytes=100.5, smean=50)]).gecerli.tolist() == [True]
    r = denetle("K2", [satir()], [satir(sbytes=100.5)])
    assert r.tablo["tip_ihlali"].tolist() == [True]


def test_iliski_kisitlari_ve_orig():
    o = [satir(), satir(), satir(), satir()]
    a = [satir(sbytes=120, smean=60),              # tutarlı, bütçe içinde
         satir(sbytes=120, smean=50),              # smean tutarsız
         satir(sbytes=201, smean=101),             # bütçe aşıldı (> 2*100)
         satir(spkts=2, sbytes=3100, smean=1550)]  # paket boyutu > 1504 ve bütçe aşıldı
    r = denetle("K2", o, a)
    t = r.tablo
    assert r.gecerli.tolist() == [True, False, False, False]
    assert t["iliski:smean_tanimi"].tolist() == [False, True, False, False]
    assert t["iliski:butce_sbytes"].tolist() == [False, False, True, True]
    assert t["iliski:paket_boyutu"].tolist() == [False, False, False, True]
    oz = r.ozet()
    assert oz["iliski_herhangi"] == 3 and oz["gecersiz_satir"] == 3 and oz["satir"] == 4


def test_ozellik_tablosu_ve_table_isareti(tmp_path):
    tablo = pd.DataFrame({"feature": list(TRAIN.columns),
                          "type": ["cat", "real", "int", "int", "int", "int"],
                          "mutable": [False, True, True, True, False, False],
                          "dyn_min": [False, False, True, True, False, False],
                          "min": [0, 0, 0, 0, 0, 0], "max": [0, 100, 1000, 100000, 1500, 255]})
    yol = tmp_path / "meta.csv"
    tablo.to_csv(yol, index=False)
    t = yukle_metin(textwrap.dedent(f"""
        schema_version: 1
        features:
          table: {{path: '{yol.as_posix()}', columns: {{name: feature, type: type, mutable: mutable,
                  increase_only: dyn_min, min: min, max: max}}}}
        levels:
          G:
            mutable: ['@table']
            increase_only: ['@table']
            bounds: table
            enforce_types: true
          G_kod:
            extends: G
            increase_only: []
    """))
    s = seviye_kur(t, "G", list(TRAIN.columns))
    assert s.degistirilebilir == ["dur", "spkts", "sbytes"]
    assert s.increase_only.tolist() == [False, False, True, True, False, False]
    assert s.ust[s.sutun("sbytes")] == 100000 and s.tipler["sttl"] == "int"
    o, a = pd.DataFrame([satir()]), pd.DataFrame([satir(sbytes=90)])
    assert s.denetle(o, a).tablo["azalma"].tolist() == [True]
    assert seviye_kur(t, "G_kod", list(TRAIN.columns)).denetle(o, a).gecerli.tolist() == [True]


@pytest.mark.parametrize("ekle, mesaj", [
    ("  bad: {mutable: [yok]}\n", "hiçbir sütuna"),
    ("  bad: {mutable: [dur], increase_only: [spkts]}\n", "değiştirilebilir olmayan"),
    ("  bad: {relations: [{name: r, expr: 'yok <= 1'}]}\n", "veride olmayan"),
    ("  bad: {relations: [{name: r, expr: \"sum('yok_*') <= 1\"}]}\n", "hiçbir sütuna"),
    ("  bad: {derived: [{target: yok, expr: 'dur + 1'}]}\n", "hedef sütun"),
    ("  bad: {derived: [{target: proto, expr: 'dur + 1'}]}\n", "kategorik"),
    ("  bad: {mutable: ['@table']}\n", "@table"),
])
def test_baglama_hatalari(ekle, mesaj):
    t = yukle_metin(YAML + ekle)
    with pytest.raises(SemaHatasi, match=mesaj):
        seviye_kur(t, "bad", list(TRAIN.columns), train=TRAIN)


def test_data_sinirlari_train_ister():
    with pytest.raises(SemaHatasi, match="train"):
        seviye_kur(yukle_metin(YAML), "K1", list(TRAIN.columns))


def test_perturb_ayrimi_kategorik_kural_ve_auto_tip():
    t = yukle_metin(textwrap.dedent("""
        schema_version: 1
        features:
          defaults: {type: auto}
        levels:
          K2:
            mutable: [dur, spkts, sbytes, smean]
            perturb: [dur, spkts, sbytes]
            increase_only: [dur, spkts, sbytes]
            bounds: data
            enforce_types: true
            relations:
              - name: tcp_disi_sabit
                expr: "proto == 'tcp' or dur == orig(dur)"
    """))
    assert seviye_kur(t, "K2", list(TRAIN.columns), train=TRAIN).tipler["dur"] == "int"   # 0, 1, 10: tamsayı
    s = seviye_kur(t, "K2", list(TRAIN.columns), train=TRAIN.assign(dur=[0.0, 1.5, 10.0]))
    assert s.dogrudan == ["dur", "spkts", "sbytes"] and "smean" in s.degistirilebilir
    assert s.tipler == {"proto": "cat", "dur": "real", "spkts": "int", "sbytes": "int", "smean": "int", "sttl": "int"}
    o = pd.DataFrame([satir(), satir(proto="udp"), satir(proto="udp")])
    a = pd.DataFrame([satir(dur=2.0), satir(proto="udp", dur=2.0), satir(proto="udp", sbytes=120, smean=60)])
    r = s.denetle(o, a)
    assert r.tablo["iliski:tcp_disi_sabit"].tolist() == [False, True, False]
    assert r.tablo["izinsiz_degisim"].tolist() == [False, False, False]   # smean mutable (perturb değil ama izinli)


@pytest.mark.parametrize("seviye, mesaj", [
    ("{mutable: [dur], perturb: [dur, spkts]}", "perturb"),
    ("{relations: [{name: r, expr: \"dur == 'tcp'\"}]}", "kategorik değil"),
    ("{relations: [{name: r, expr: 'proto <= 1'}]}", "aritmetikte"),
    ("{relations: [{name: r, expr: \"yok == 'tcp'\"}]}", "veride olmayan"),
])
def test_perturb_ve_kategorik_baglama_hatalari(seviye, mesaj):
    t = yukle_metin(YAML + f"  bad: {seviye}\n")
    with pytest.raises(SemaHatasi, match=mesaj):
        seviye_kur(t, "bad", list(TRAIN.columns), train=TRAIN)
