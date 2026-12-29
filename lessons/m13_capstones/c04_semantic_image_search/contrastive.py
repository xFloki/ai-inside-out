"""How CLIP learns: every photo must recognize its own caption, and every caption its photo.

    uv run python -m lessons.m13_capstones.c04_semantic_image_search.contrastive

A batch of N pairs gives an N by N table of similarities. The right answers are on the diagonal.
Each row and each column is one multiple-choice question with N options.
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m13_capstones.c04_semantic_image_search.encoder import normalize


def log_softmax(x: np.ndarray, axis: int) -> np.ndarray:
    x = x - x.max(axis=axis, keepdims=True)
    return x - np.log(np.exp(x).sum(axis=axis, keepdims=True))


# region: loss
def clip_loss(photos: np.ndarray, texts: np.ndarray, scale: float = 100.0) -> float:
    """Row ``i`` of ``photos`` belongs to row ``i`` of ``texts``. Both: (N, d), unit rows."""
    table = scale * photos @ texts.T  # (N, N)
    pick_caption = -np.diag(log_softmax(table, axis=1)).mean()  # one question per photo
    pick_photo = -np.diag(log_softmax(table, axis=0)).mean()  # one question per caption
    return float((pick_caption + pick_photo) / 2)


# endregion


def main() -> None:
    rng = seed_everything(0)
    photos = normalize(rng.normal(size=(8, 32)))
    print("captions that match nothing:", round(clip_loss(photos, rng.permutation(photos), 1), 3))
    print("a blind guess among 8:      ", round(float(np.log(8)), 3))
    print("every caption at its photo: ", round(abs(clip_loss(photos, photos)), 3))


if __name__ == "__main__":
    main()
