"""Ortak yardımcılar."""
import random

import numpy as np
import torch


def tohum_sabitle(seed: int) -> None:
    """Rastgelelik kaynaklarını sabitler: random, numpy, torch."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)
