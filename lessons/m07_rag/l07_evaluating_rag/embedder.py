"""Turn text into vectors.

``embed`` uses a real sentence-embedding model, all-MiniLM-L6-v2 (22 million parameters,
384 dimensions, Apache-2.0). It downloads about 90 MB on first use and then runs offline.
Results are cached under ``.cache/`` so embedding the same texts twice is instant.

``toy_embed`` needs no model: it counts words into a fixed number of buckets. It knows
nothing about meaning, only about shared words, but it has the same interface, so the
tests can run the whole evaluation with it, and the page uses it
as a deliberately weak retriever to compare against.
"""

from __future__ import annotations

import hashlib
import re
import zlib
from collections.abc import Sequence

import numpy as np

from lessons.common.data import cache_dir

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


def toy_embed(texts: Sequence[str], dim: int = 256) -> np.ndarray:
    """Bag-of-words vectors: each word adds 1 to the bucket its hash falls in. Unit length."""
    vectors = np.zeros((len(texts), dim), dtype=np.float32)
    for row, text in enumerate(texts):
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vectors[row, zlib.crc32(word.encode()) % dim] += 1.0
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.maximum(norms, 1e-9)
