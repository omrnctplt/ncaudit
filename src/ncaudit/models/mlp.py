"""MLP (128 -> 64, ReLU, 2 çıkış). Önceki çalışmanın pilot modeliyle aynı (önceki çalışma; Heydari & Nyarko, 2025 mimarisi):
Adam, lr = 0,001, 20 epoch, batch 64, çapraz entropi. Doğrulama kümesi ya da erken durdurma yok: test verisi hiçbir ayara girmez.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from ..utils import tohum_sabitle

__all__ = ["MLP", "mlp_egit", "tahmin", "olasilik"]


class MLP(nn.Module):
    def __init__(self, d_girdi: int):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_girdi, 128), nn.ReLU(), nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 2))

    def forward(self, x):
        return self.net(x)          # logit


def mlp_egit(X: np.ndarray, y: np.ndarray, seed: int = 42, epoch: int = 20, batch: int = 64, lr: float = 1e-3,
             ayrintili: bool = False) -> MLP:
    tohum_sabitle(seed)
    model = MLP(X.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    kayip_f = nn.CrossEntropyLoss()
    Xt, yt = torch.from_numpy(X.astype(np.float32)), torch.from_numpy(y.astype(np.int64))
    g = torch.Generator().manual_seed(seed)
    for ep in range(epoch):
        model.train()
        perm = torch.randperm(len(Xt), generator=g)
        top = 0.0
        for i in range(0, len(Xt), batch):
            idx = perm[i:i + batch]
            opt.zero_grad()
            kayip = kayip_f(model(Xt[idx]), yt[idx])
            kayip.backward()
            opt.step()
            top += kayip.item() * len(idx)
        if ayrintili and (ep == 0 or (ep + 1) % 5 == 0):
            print(f"  epoch {ep + 1:2d}/{epoch}  eğitim kaybı {top / len(Xt):.4f}")
    model.eval()
    return model


@torch.no_grad()
def olasilik(model: nn.Module, X: np.ndarray, batch: int = 8192) -> np.ndarray:
    """Saldırı sınıfı (1) olasılığı."""
    out = [torch.softmax(model(torch.from_numpy(X[i:i + batch].astype(np.float32))), dim=1)[:, 1].numpy()
           for i in range(0, len(X), batch)]
    return np.concatenate(out) if out else np.zeros(0)


@torch.no_grad()
def tahmin(model: nn.Module, X: np.ndarray, batch: int = 8192) -> np.ndarray:
    out = [model(torch.from_numpy(X[i:i + batch].astype(np.float32))).argmax(1).numpy()
           for i in range(0, len(X), batch)]
    return np.concatenate(out) if out else np.zeros(0, dtype=np.int64)
