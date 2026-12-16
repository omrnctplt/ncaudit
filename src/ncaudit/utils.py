"""Ortak yardımcılar."""
import os
import random

import numpy as np


def tohum_sabitle(seed: int) -> None:
    """Tüm rastgelelik kaynaklarını sabitler: random, numpy, torch, PYTHONHASHSEED."""
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import torch
        torch.manual_seed(seed)
        torch.use_deterministic_algorithms(True, warn_only=True)
    except ImportError:  # pragma: no cover
        pass
