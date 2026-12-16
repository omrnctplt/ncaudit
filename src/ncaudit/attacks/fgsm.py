"""FGSM (Goodfellow vd., 2015): tek adımlı L∞ saldırısı, x' = x + ε·işaret(∇kayıp)·maske.

PGD motorunun özel durumu olarak gerçeklenir: 1 adım, α = ε, rastgele başlangıç yok. Böylece maske, onarım, geçerlilik
denetimi ve ölçüler PGD ile birebir aynı yoldan geçer. Tek adımda "adımdan sonra onarım" ile "saldırıdan sonra onarım" aynıdır;
FGSM onarımın etkisini önceden göremediği için kısıtlı seviyelerde tehdidi olduğundan düşük gösterebilir (pilot bulgusu).
Aracın amacı FGSM'i PGD ile karşılaştırarak saldırı gücünü sınamaktır; ana ölçü PGD'dir.
"""
from __future__ import annotations

import pandas as pd

from ..constraints.engine import CozulmusSeviye
from ..models.preprocess import OnIsleyici
from .pgd import PGDSonuc, pgd

__all__ = ["fgsm"]


def fgsm(model, on: OnIsleyici, s: CozulmusSeviye, orig: pd.DataFrame, eps: float, mod: str = "duz", seed: int = 42,
         batch: int = 4096, hedef_sinif: int = 1, ceza: float = 0.0) -> PGDSonuc:
    """orig: saldırılacak satırlar (orijinal birim). Dönüş: PGDSonuc (baslangic sütunu 0 ya da -1)."""
    return pgd(model, on, s, orig, eps, adim=1, alfa=eps, baslangic=1, mod=mod, seed=seed, batch=batch,
               hedef_sinif=hedef_sinif, ceza=ceza)
