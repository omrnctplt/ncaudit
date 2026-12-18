"""Model girdisi: sayısal sütunlar MinMax, kategorik sütunlar one-hot. İkisi de yalnız train'e fit edilir (sızıntı yok).

Sütun sırası: önce sayısal sütunlar (veri dosyasındaki sırayla), sonra her kategorik sütunun one-hot grupları.
Ölçekli uzay ↔ orijinal birim dönüşümü saldırı/onarım için buradan yapılır (float64; orig + delta*aralık).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder

__all__ = ["OnIsleyici"]


@dataclass
class OnIsleyici:
    sayisal: list[str]
    kategorik: list[str]
    olcekleyici: MinMaxScaler | None = None
    kodlayici: OneHotEncoder | None = None

    @classmethod
    def fit(cls, train: pd.DataFrame, sayisal: list[str], kategorik: list[str]) -> "OnIsleyici":
        o = cls(list(sayisal), list(kategorik))
        o.olcekleyici = MinMaxScaler().fit(train[o.sayisal].to_numpy(np.float64))
        if o.kategorik:
            o.kodlayici = OneHotEncoder(handle_unknown="ignore", sparse_output=False, dtype=np.float32)
            o.kodlayici.fit(train[o.kategorik])
        return o

    # ------------------------------------------------------------------------------------------ dönüşümler
    def donustur(self, d: pd.DataFrame, kirp: bool = True) -> np.ndarray:
        """Orijinal birim → model girdisi (float32). Train aralığı dışındaki test değerleri [0,1]'e kırpılır."""
        num = self.olcekleyici.transform(d[self.sayisal].to_numpy(np.float64))
        if kirp:
            num = np.clip(num, 0.0, 1.0)
        parcalar = [num]
        if self.kodlayici is not None:
            parcalar.append(self.kodlayici.transform(d[self.kategorik]))
        return np.hstack(parcalar).astype(np.float32)

    @property
    def aralik(self) -> np.ndarray:
        return self.olcekleyici.data_range_

    @property
    def minimum(self) -> np.ndarray:
        return self.olcekleyici.data_min_

    @property
    def n_sayisal(self) -> int:
        return len(self.sayisal)

    @property
    def girdi_adlari(self) -> list[str]:
        adlar = list(self.sayisal)
        if self.kodlayici is not None:
            adlar += list(self.kodlayici.get_feature_names_out(self.kategorik))
        return adlar

    @property
    def onehot_gruplari(self) -> dict[str, np.ndarray]:
        out, bas = {}, self.n_sayisal
        if self.kodlayici is not None:
            for c, kat in zip(self.kategorik, self.kodlayici.categories_):
                out[c] = np.arange(bas, bas + len(kat))
                bas += len(kat)
        return out
