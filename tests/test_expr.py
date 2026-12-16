"""Kısıt ifade dili (ncaudit.constraints.expr) birim testleri."""
import numpy as np
import pytest
import torch

from ncaudit.constraints.expr import IfadeHatasi, NumpyArkaUc, TorchArkaUc, derle

VERI = {
    "sbytes": np.array([100.0, 250.0, 0.0, 7.0]),
    "spkts": np.array([2.0, 2.0, 0.0, 2.0]),
    "smean": np.array([50.0, 125.0, 0.0, 4.0]),   # 4. satır: 7/2 = 3.5 -> half-up 4 (bankacı: 4), tutarlı
    "dur": np.array([1.0, 0.5, 0.0, 2.0]),
}
ORIG = {"sbytes": np.array([100.0, 100.0, 0.0, 7.0])}
coz = VERI.__getitem__
ocoz = ORIG.__getitem__


def test_aritmetik_ve_fonksiyonlar():
    assert np.allclose(derle("sbytes / spkts + 1").deger(coz)[:2], [51.0, 126.0])
    assert np.allclose(derle("max(sbytes, 120, dur)").deger(coz), [120, 250, 120, 120])
    assert np.allclose(derle("min(sbytes, 120)").deger(coz), [100, 120, 0, 7])
    assert np.allclose(derle("-abs(0 - dur) ** 2").deger(coz), [-1, -0.25, 0, -4])
    assert np.allclose(derle("ceil(dur / 2)").deger(coz), [1, 1, 0, 1])


def test_round_half_up_bankaci_yuvarlamasindan_farkli():
    v = {"x": np.array([0.5, 1.5, 2.5, -0.5])}
    assert np.allclose(derle("round_half_up(x)").deger(v.__getitem__), [1, 2, 3, 0])
    assert np.allclose(np.round(v["x"]), [0, 2, 2, -0])     # NumPy: bankacı yuvarlaması


def test_safe_div_sifira_bolmede_varsayilan():
    out = derle("safe_div(sbytes, spkts, -1)").deger(coz)
    assert np.allclose(out, [50, 125, -1, 3.5])
    assert np.all(np.isfinite(out))


def test_sifira_duz_bolme_kisiti_saglamaz():
    # 3. satırda spkts = 0: düz bölme NaN verir -> kısıt sağlanmamış sayılır (safe_div ile sağlanır)
    assert derle("smean == round_half_up(sbytes / spkts)").sagla(coz).tolist() == [True, True, False, True]
    assert derle("smean == round_half_up(safe_div(sbytes, spkts, 0))").sagla(coz).tolist() == [True] * 4


def test_kisit_saglama_ve_tolerans():
    k = derle("smean == round_half_up(safe_div(sbytes, spkts, 0))")
    assert k.mantiksal
    assert k.sagla(coz).tolist() == [True, True, True, True]
    k2 = derle("sbytes == 101")
    assert k2.sagla(coz).tolist() == [False, False, False, False]
    assert k2.sagla(coz, atol=1.0).tolist() == [True, False, False, False]
    assert k2.sagla(coz, rtol=0.01).tolist() == [True, False, False, False]   # |100-101| <= 0.01*101


def test_and_or_not_ve_where():
    k = derle("spkts > 0 and dur > 0.75 or sbytes == 0")
    assert k.sagla(coz).tolist() == [True, False, True, True]
    assert derle("not sbytes > 0").sagla(coz).tolist() == [False, False, True, False]
    assert np.allclose(derle("where(spkts > 0, sbytes, -1)").deger(coz), [100, 250, -1, 7])


def test_ihlal_miktari():
    assert np.allclose(derle("sbytes <= 120").ihlal(coz), [0, 130, 0, 0])
    assert np.allclose(derle("sbytes >= 120").ihlal(coz), [20, 0, 120, 113])
    assert np.allclose(derle("sbytes == 100").ihlal(coz), [0, 150, 100, 93])
    # and: toplam, or: minimum
    assert np.allclose(derle("sbytes <= 120 and dur <= 0.5").ihlal(coz), [0.5, 130, 0, 1.5])
    assert np.allclose(derle("sbytes <= 120 or dur <= 0.5").ihlal(coz), [0, 0, 0, 0])


def test_orig_goreli_butce():
    k = derle("sbytes <= 2 * orig(sbytes)")
    assert k.orig_degiskenler == {"sbytes"}
    assert k.sagla(coz, orig_cozucu=ocoz).tolist() == [True, False, True, True]
    with pytest.raises(IfadeHatasi, match="orijinal"):
        k.sagla(coz)


def test_sum_deseni():
    cols = ["bytes_out_sum_s_80", "bytes_out_sum_s_443", "bytes_in_sum_s_80"]
    v = {"bytes_out_sum_s_80": np.array([1.0, 2.0]), "bytes_out_sum_s_443": np.array([10.0, 20.0]),
         "bytes_in_sum_s_80": np.array([5.0, 5.0])}
    e = derle("sum('bytes_out_sum_s_*') + sum('bytes_in_*')")
    assert e.desenler == {"bytes_out_sum_s_*", "bytes_in_*"}
    assert np.allclose(e.deger(v.__getitem__, sutunlar=cols), [16, 27])
    with pytest.raises(IfadeHatasi, match="hiçbir sütuna"):
        derle("sum('yok_*')").deger(v.__getitem__, sutunlar=cols)


def test_degiskenler_toplanir():
    e = derle("smean == round_half_up(safe_div(sbytes, spkts, 0))")
    assert e.degiskenler == {"smean", "sbytes", "spkts"}


@pytest.mark.parametrize("kotu, mesaj", [
    ("__import__('os').system('dir')", "Bilinmeyen fonksiyon"),
    ("sbytes.real", "İzin verilmeyen yapı"),
    ("sbytes[0]", "İzin verilmeyen yapı"),
    ("(lambda: 1)()", "Bilinmeyen fonksiyon"),
    ("open('x')", "Bilinmeyen fonksiyon"),
    ("eval('1')", "Bilinmeyen fonksiyon"),
    ("0 <= sbytes <= 10", "Zincirli"),
    ("sbytes <= 'a'", "yalnızca == ve !="),
    ("'a' == 'b'", "sayısal sabit"),
    ("'a' + 1 <= 2", "sayısal sabit"),
    ("max(sbytes, b=2)", "adlı argüman"),
    ("floor(sbytes, 2)", "argüman sayısı"),
    ("sbytes % 2", "İzin verilmeyen işlem"),
    ("sbytes and spkts", "karşılaştırmaları"),
    ("(sbytes > 1) + 1", "Aritmetik"),
    ("sum(sbytes)", "desen"),
    ("orig(sbytes + 1)", "sütun adı"),
    ("sbytes ==", "Sözdizimi"),
    ("", "boş"),
    ("True", "sayısal sabit"),
    ("[sbytes]", "İzin verilmeyen yapı"),
])
def test_guvenlik_ve_hatali_ifadeler_reddedilir(kotu, mesaj):
    with pytest.raises(IfadeHatasi, match=mesaj):
        derle(kotu)


def test_torch_numpy_ile_ayni_sonuc_ve_gradyan():
    e = derle("max(safe_div(sbytes, spkts, 0), 1) * dur + round_half_up(sbytes / 3)")
    np_out = e.deger(coz)
    tv = {k: torch.tensor(v, dtype=torch.float64, requires_grad=True) for k, v in VERI.items()}
    t_out = e.deger(tv.__getitem__, arka_uc=TorchArkaUc())
    assert np.allclose(t_out.detach().numpy(), np_out)
    t_out.sum().backward()
    assert tv["dur"].grad is not None and torch.all(torch.isfinite(tv["dur"].grad))
    # ihlal de iki arka uçta aynı
    k = derle("sbytes <= 2 * orig(sbytes) and smean == round_half_up(safe_div(sbytes, spkts, 0))")
    to = {k2: torch.tensor(v) for k2, v in ORIG.items()}
    assert np.allclose(k.ihlal(tv.__getitem__, TorchArkaUc(), to.__getitem__).detach().numpy(),
                       k.ihlal(coz, NumpyArkaUc(), ocoz))
    assert k.sagla(tv.__getitem__, TorchArkaUc(), to.__getitem__).tolist() == \
        k.sagla(coz, NumpyArkaUc(), ocoz).tolist()


def test_kategorik_karsilastirma_numpy_ve_torch():
    v = {"proto": np.array(["tcp", "udp", "tcp"], dtype=object), "ackdat": np.array([0.5, 0.0, 0.2])}
    o = {"ackdat": np.array([0.5, 0.3, 0.1])}
    k = derle("proto == 'tcp' or ackdat == orig(ackdat)")
    assert k.kategorik_degiskenler == {"proto"} and "proto" not in k.degiskenler
    assert k.sagla(v.__getitem__, orig_cozucu=o.__getitem__).tolist() == [True, False, True]
    assert np.allclose(k.ihlal(v.__getitem__, orig_cozucu=o.__getitem__), [0, 0.3, 0])
    assert derle("'udp' != proto").sagla(v.__getitem__).tolist() == [True, False, True]
    tv = {"proto": v["proto"], "ackdat": torch.tensor(v["ackdat"], requires_grad=True)}
    to = {"ackdat": torch.tensor(o["ackdat"])}
    out = k.ihlal(tv.__getitem__, TorchArkaUc(), to.__getitem__)
    assert np.allclose(out.detach().numpy(), [0, 0.3, 0])
    out.sum().backward()
    assert tv["ackdat"].grad is not None
