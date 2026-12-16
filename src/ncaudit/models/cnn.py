"""1D-CNN — Azizjon, Jumabek ve Kim (2020), "1D-CNN 3 layer" topolojisi (Tablo III), iki gerekçeli sapmayla
(karar, 2026-11-29):
  * Etkinleştirme ReLU (makalede sigmoid en iyiydi; ReLU MLP ile aynı ve doyan sigmoid gradyan maskelemesine yol açabilir).
  * Havuzlama stride 2 (makalenin metni "21*1*32" ile 42 → 21 küçülmeyi gerektiriyor; tablodaki "(2,1)" ile çelişiyor).
Eğitim düzeni MLP ile aynı (Adam 1e-3, 20 epoch, batch 64); doğrulama kümesi / erken durdurma yok (test hiçbir ayara girmez).

Girdi, MLP ile aynı ölçekli + one-hot vektördür (N, D); model onu 1 kanallı diziye çevirir. Çıkış 2 logit.
Kaynak: Azizjon, M., Jumabek, A., Kim, W. (2020). ICAIIC 2020, 218–224. DOI 10.1109/ICAIIC48513.2020.9064976.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from ..utils import tohum_sabitle

__all__ = ["CNN1D", "cnn_egit"]


class CNN1D(nn.Module):
    def __init__(self, d_girdi: int, k: int = 5, f: int = 32, gizli: int = 64, dropout: float = 0.5):
        super().__init__()
        self.ozellik = nn.Sequential(
            nn.Conv1d(1, f, k), nn.ReLU(),
            nn.Conv1d(f, f, k), nn.ReLU(), nn.MaxPool1d(2, stride=2),
            nn.Conv1d(f, f, k), nn.ReLU(), nn.MaxPool1d(2, stride=2),
            nn.BatchNorm1d(f), nn.Dropout(dropout), nn.Flatten())
        with torch.no_grad():
            n = self.ozellik(torch.zeros(2, 1, d_girdi)).shape[1]
        self.siniflandirici = nn.Sequential(nn.Linear(n, gizli), nn.ReLU(), nn.Linear(gizli, 2))

    def forward(self, x):
        return self.siniflandirici(self.ozellik(x.unsqueeze(1)))


def cnn_egit(X: np.ndarray, y: np.ndarray, seed: int = 42, epoch: int = 20, batch: int = 64, lr: float = 1e-3,
             ayrintili: bool = False) -> CNN1D:
    tohum_sabitle(seed)
    model = CNN1D(X.shape[1])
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
            if len(idx) < 2:          # BatchNorm tek örnekle eğitilemez
                continue
            opt.zero_grad()
            kayip = kayip_f(model(Xt[idx]), yt[idx])
            kayip.backward()
            opt.step()
            top += kayip.item() * len(idx)
        if ayrintili and (ep == 0 or (ep + 1) % 5 == 0):
            print(f"  epoch {ep + 1:2d}/{epoch}  eğitim kaybı {top / len(Xt):.4f}")
    model.eval()
    return model
