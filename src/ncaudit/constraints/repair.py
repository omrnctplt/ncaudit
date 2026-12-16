"""İzdüşüm ve onarım: saldırı adımından sonra örneği seviyenin kurallarına geri taşır (orijinal birimlerde).

Sıra (her seviye için aynı, YAML'dan bağımsız kod):
  1. Doğrudan değiştirilmeyen (perturb dışı) sütunlar orijinal değere döner.
  2. Yalnızca artırılabilir sütunlar orijinalin altına inemez:            x = max(x, orig)
  3. Sınırlar:                                                           x = clip(x, alt, üst)
  4. enforce_types ise doğrudan değiştirilen tamsayı sütunlar yarıya-yukarı yuvarlanır (ve 2. adım yinelenir).
  5. YAML'daki `derived` adımları SIRAYLA uygulanır (her adım bir sütuna atama; önceki adımların sonucunu görür).
     Türetilmiş sütunlar, bütçe tavanları, paket boyutu düzeltmeleri, protokol kuralları... hepsi burada, YAML'da yazılır.
  6. Değiştirilebilir sayısal sütunlar sınırlara son kez kırpılır (eski koddaki [0,1] kırpmasının karşılığı);
     kırpma gereken satırlar `kirpildi` olarak döner (kırpma bir ilişkiyi bozduysa denetleyici yakalar).

Aynı fonksiyon (`onar_sozluk`) NumPy ve PyTorch arka uçlarıyla çalışır; torch'ta `TorchArkaUc(duz_gecis=True)` ile
yuvarlamalar gradyanı kesmez (türevlenebilir onarım).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .engine import CozulmusSeviye
from .expr import NumpyArkaUc

__all__ = ["onar", "onar_sozluk"]


def onar_sozluk(s: CozulmusSeviye, X: dict, O: dict, au=None, kategorik: dict | None = None):
    """X: {sütun: dizi} saldırı sonrası (değiştirilebilir sayısal sütunlar yeterli), O: {sütun: dizi} orijinal (tüm
    sayısal sütunlar). kategorik: {sütun: ham dizi} (ör. proto) — yalnız `ad == 'metin'` koşulları için.
    Dönüş: (onarılmış sözlük — yalnız değiştirilebilir sütunlar, kırpılan satır maskesi)."""
    au = au or NumpyArkaUc()
    kategorik = kategorik or {}
    sayisal = s.sayisal_maske
    out = {}
    for j, c in enumerate(s.sutunlar):
        if not sayisal[j] or not s.mutable[j]:
            continue
        x = X[c] if s.perturb[j] else O[c]                      # 1
        o = O[c]
        if s.increase_only[j]:
            x = au.maximum(x, o)                                 # 2
        x = _kirp(x, s.alt[j], s.ust[j], au)                     # 3
        if s.enforce_types and s.perturb[j] and s.tipler[c] == "int":
            x = au.floor(x + au.sabit(0.5, x))                   # 4
            if s.increase_only[j]:
                x = au.maximum(x, o)
        out[c] = x

    def coz(ad):
        if ad in out:
            return out[ad]
        if ad in kategorik:
            return kategorik[ad]
        if ad in O:
            return O[ad]
        if ad in s.sabitler:
            return au.sabit(s.sabitler[ad], next(iter(O.values())))
        raise KeyError(f"Onarımda bilinmeyen ad: {ad}")

    def ocoz(ad):
        return kategorik[ad] if ad in kategorik else O[ad]

    for d in s.derived:                                          # 5
        out[d.hedef] = d.ifade.deger(coz, au, ocoz, s.sutunlar)

    kirpildi = None                                              # 6
    for j, c in enumerate(s.sutunlar):
        if c not in out:
            continue
        y = _kirp(out[c], s.alt[j], s.ust[j], au)
        fark = _fark(y, out[c])
        kirpildi = fark if kirpildi is None else (kirpildi | fark)
        out[c] = y
    return out, kirpildi


def onar(s: CozulmusSeviye, orig: pd.DataFrame, adv: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """DataFrame sarmalayıcısı (NumPy). Değiştirilemez sütunlar orig'den aynen kopyalanır."""
    sayisal = [c for c, m in zip(s.sutunlar, s.sayisal_maske) if m]
    O = {c: orig[c].to_numpy(dtype=float) for c in sayisal}
    X = {c: adv[c].to_numpy(dtype=float) for c in sayisal}
    kat = {c: orig[c].to_numpy() for c, m in zip(s.sutunlar, s.sayisal_maske) if not m}
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        yeni, kirpildi = onar_sozluk(s, X, O, NumpyArkaUc(), kat)
    sonuc = orig.copy()
    for c, v in yeni.items():
        sonuc[c] = np.broadcast_to(np.asarray(v, dtype=float), (len(orig),))
    if kirpildi is None:
        kirpildi = np.zeros(len(orig), dtype=bool)
    return sonuc, np.broadcast_to(np.asarray(kirpildi, dtype=bool), (len(orig),)).copy()


def _kirp(x, alt, ust, au):
    if not np.isnan(alt):
        x = au.maximum(x, au.sabit(alt, x))
    if not np.isnan(ust):
        x = au.minimum(x, au.sabit(ust, x))
    return x


def _fark(a, b):
    try:
        import torch
        if isinstance(a, torch.Tensor):
            return (a != b).detach()
    except ImportError:  # pragma: no cover
        pass
    return np.asarray(a) != np.asarray(b)
