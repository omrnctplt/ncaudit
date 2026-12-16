"""Aktarım (transfer) saldırısı: bir vekil modele (ör. MLP) karşı üretilen örneklerin başka bir hedef modele verilmesi.

Onaylı karar (docs/karar_ikinci_veri_seti_ve_xgboost.md, Karar 2): XGBoost'un gradyanı olmadığından değerlendirme MLP'den
aktarımla yapılır; sonuç gerçek bir saldırganın başarısı için ALT SINIRDIR. Geçerlilik örneğin kendi özelliğidir (hangi modele karşı
üretildiğinden bağımsız), bu yüzden PGD'nin `gecerli` bayrağı aynen kullanılır.
Payda: HEDEF modelin temizken yakaladığı saldırı örnekleri.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

from .pgd import PGDSonuc

__all__ = ["aktarim_degerlendir"]


def aktarim_degerlendir(sonuc: PGDSonuc, X_temiz: np.ndarray, hedef_tahmin: Callable[[np.ndarray], np.ndarray],
                        saldiri_sinifi: int = 1) -> dict:
    """sonuc: vekil modele karşı PGD çıktısı; X_temiz: aynı satırların temiz ölçekli girdisi;
    hedef_tahmin: X -> sınıf (0/1) fonksiyonu. Dönüş: yakalanan, kaçış ve geçerli kaçış oranları (hedef model için)."""
    yakalanan = np.asarray(hedef_tahmin(X_temiz)) == saldiri_sinifi
    sonlu = np.isfinite(sonuc.x_adv).all(axis=1)
    kacti = (np.asarray(hedef_tahmin(np.nan_to_num(sonuc.x_adv))) != saldiri_sinifi) & sonlu
    n = int(yakalanan.sum())
    return {"n_yakalanan": n,
            "kacis_%": 100.0 * float((kacti & yakalanan).sum()) / n if n else float("nan"),
            "gecerli_kacis_%": 100.0 * float((kacti & sonuc.gecerli & yakalanan).sum()) / n if n else float("nan"),
            "kacti": kacti & yakalanan, "gecerli_kacti": kacti & sonuc.gecerli & yakalanan}
