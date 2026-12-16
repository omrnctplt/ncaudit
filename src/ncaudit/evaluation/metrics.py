"""Temiz sınıflandırma metrikleri (yalnız accuracy değil)."""
from __future__ import annotations

import numpy as np

__all__ = ["temiz_metrikler"]


def temiz_metrikler(y: np.ndarray, yhat: np.ndarray) -> dict:
    y, yhat = np.asarray(y).astype(int), np.asarray(yhat).astype(int)
    tp = int(((y == 1) & (yhat == 1)).sum())
    tn = int(((y == 0) & (yhat == 0)).sum())
    fp = int(((y == 0) & (yhat == 1)).sum())
    fn = int(((y == 1) & (yhat == 0)).sum())
    bol = lambda a, b: a / b if b else 0.0  # noqa: E731
    p, r = bol(tp, tp + fp), bol(tp, tp + fn)
    return {"accuracy": bol(tp + tn, len(y)), "precision": p, "recall": r,
            "f1": bol(2 * p * r, p + r), "fpr": bol(fp, fp + tn), "tn": tn, "fp": fp, "fn": fn, "tp": tp}
