"""Reproducibility helpers.

Every number the site shows must come out the same on every run, so every
script that produces data starts by asking this module for its randomness.

    from lessons.common.seeds import seed_everything

    rng = seed_everything(0)          # seeds random, NumPy and (if imported) PyTorch
    x = rng.normal(size=(100, 2))     # use the returned generator for NumPy work
"""

from __future__ import annotations

import os
import random
import sys

import numpy as np

DEFAULT_SEED = 0


def make_rng(seed: int = DEFAULT_SEED) -> np.random.Generator:
    """Return an independent NumPy generator. Prefer this over ``np.random.*`` globals."""
    return np.random.default_rng(seed)


def seed_everything(
    seed: int = DEFAULT_SEED, *, deterministic_torch: bool = True
) -> np.random.Generator:
    """Seed Python, NumPy and PyTorch, and return a NumPy generator for the caller.

    PyTorch is only touched when it is installed. It is imported lazily so that
    NumPy-only lessons do not pay its import time unless they already use it.
    """
    random.seed(seed)
    np.random.seed(seed)  # noqa: NPY002 - legacy global, seeded for third-party code that still uses it
    os.environ.setdefault("PYTHONHASHSEED", str(seed))

    torch = sys.modules.get("torch")
    if torch is None:
        try:
            import torch  # type: ignore[no-redef]
        except ImportError:  # pragma: no cover - torch is a core dependency
            torch = None
    if torch is not None:
        torch.manual_seed(seed)
        if deterministic_torch:
            # Same results on every CPU run. warn_only keeps ops without a
            # deterministic implementation usable instead of raising.
            torch.use_deterministic_algorithms(True, warn_only=True)
    return make_rng(seed)
