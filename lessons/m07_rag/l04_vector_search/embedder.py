"""Real vectors for the benchmark: lines of Shakespeare embedded with a sentence model.

``embed`` uses all-MiniLM-L6-v2 (22 million parameters, 384 dimensions, Apache-2.0). It
downloads about 90 MB on first use and then runs offline. Results are cached under ``.cache/``,
so only the first run pays for the model (a few minutes for 10,200 lines on a laptop CPU).
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence

import numpy as np

from lessons.common.data import cache_dir, tiny_shakespeare

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
DIM = 384

_model = None


def embed(texts: Sequence[str]) -> np.ndarray:
    """Embed ``texts`` with MiniLM. Returns unit-length rows, shape (len(texts), 384), float32."""
    texts = list(texts)
    key = hashlib.sha256("\x1e".join([MODEL_NAME, *texts]).encode("utf-8")).hexdigest()[:24]
    path = cache_dir() / "m07_rag" / "embeddings" / f"{key}.npy"
    if path.exists():
        return np.load(path)

    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # slow import, so do it lazily

        _model = SentenceTransformer(MODEL_NAME, device="cpu")
    vectors = _model.encode(texts, batch_size=64, normalize_embeddings=True)  # (n, 384)
    vectors = np.asarray(vectors, dtype=np.float32)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, vectors)
    return vectors


def shakespeare_lines(n: int, rng: np.random.Generator) -> list[str]:
    """``n`` distinct lines of Tiny Shakespeare with at least five words, in random order."""
    seen: dict[str, None] = {}
    for line in tiny_shakespeare().splitlines():
        line = line.strip()
        if len(line.split()) >= 5 and not line.endswith(":"):
            seen.setdefault(line)
    lines = list(seen)
    return [lines[i] for i in rng.permutation(len(lines))[:n]]
