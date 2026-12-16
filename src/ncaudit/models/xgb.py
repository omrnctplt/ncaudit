"""XGBoost — ayar araması yok; resmî varsayılanlar AÇIKÇA yazılır (karar, 2026-11-29).
Girdi MLP ile aynı ölçekli + one-hot vektör (MLP'den aktarım saldırısı aynı uzayda üretilir). Sınıf ağırlığı yok (MLP gibi).
Kaynaklar: Chen & Guestrin (2016), KDD '16, DOI 10.1145/2939672.2939785; https://xgboost.readthedocs.io/en/stable/parameter.html
Gradyanı olmadığı için doğrudan PGD uygulanmaz; değerlendirme aktarımla (MLP → XGBoost), sonuç alt sınır olarak okunur.
"""
from __future__ import annotations

import numpy as np

__all__ = ["XGB_PARAMETRELERI", "xgb_egit", "xgb_tahmin"]

XGB_PARAMETRELERI = dict(n_estimators=100, max_depth=6, learning_rate=0.3, min_child_weight=1, subsample=1.0,
                         colsample_bytree=1.0, reg_lambda=1.0, reg_alpha=0.0, gamma=0.0, tree_method="hist",
                         max_bin=256, objective="binary:logistic", eval_metric="logloss")


def xgb_egit(X: np.ndarray, y: np.ndarray, seed: int = 42, n_jobs: int = 8):
    from xgboost import XGBClassifier
    m = XGBClassifier(**XGB_PARAMETRELERI, random_state=seed, n_jobs=n_jobs)
    m.fit(X, y)
    return m


def xgb_tahmin(model, X: np.ndarray) -> np.ndarray:
    return model.predict(X).astype(np.int64)
