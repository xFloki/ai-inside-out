"""Turn text into vectors, and remember every vector ever computed.

``embed`` uses a real sentence-embedding model, all-MiniLM-L6-v2 (384 dimensions,
Apache-2.0, about 90 MB on first use). The model reads at most ``max_tokens`` tokens of each
text, 256 by default, and silently ignores the rest. This lesson measures what that costs.

The chunking sweep scores about 23,500 chunks, and many configurations produce the same
chunk, so the cache works per text: one vector per distinct (model, max_tokens, text).

``toy_embed`` needs no model: it counts words into buckets. The tests use it.
"""

from __future__ import annotations

import hashlib
import json
import re
import zlib
from collections.abc import Sequence

import numpy as np

from lessons.common.data import cache_dir

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
DIM = 384
MAX_TOKENS = 256  # the limit the model ships with (its position table has room for 512)

_model = None
_cache: dict[str, np.ndarray] | None = None


def _cache_files():
    folder = cache_dir() / "m07_rag" / "l07_text_from_files"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "embedding_keys.json", folder / "embedding_vectors.npy"


def _load_cache() -> dict[str, np.ndarray]:
    global _cache
    if _cache is None:
        keys_file, vectors_file = _cache_files()
        _cache = {}
        if keys_file.exists() and vectors_file.exists():
            keys = json.loads(keys_file.read_text())
            _cache = dict(zip(keys, np.load(vectors_file)))
    return _cache


def _save_cache(cache: dict[str, np.ndarray]) -> None:
    keys_file, vectors_file = _cache_files()
    np.save(vectors_file, np.stack(list(cache.values())))
    keys_file.write_text(json.dumps(list(cache.keys())))


def _key(text: str, max_tokens: int) -> str:
    return hashlib.sha256(f"{MODEL_NAME}\x1e{max_tokens}\x1e{text}".encode()).hexdigest()[:24]


def embed(texts: Sequence[str], max_tokens: int = MAX_TOKENS) -> np.ndarray:
    """Embed ``texts`` with MiniLM. Returns unit-length rows, shape (len(texts), 384), float32."""
    texts = list(texts)
    cache = _load_cache()
    keys = [_key(text, max_tokens) for text in texts]
    missing = sorted({text for text, key in zip(texts, keys) if key not in cache})
    if missing:
        global _model
        if _model is None:
            from sentence_transformers import SentenceTransformer  # slow import, so do it lazily

            _model = SentenceTransformer(MODEL_NAME, device="cpu")
        _model.max_seq_length = max_tokens
        vectors = _model.encode(missing, batch_size=64, normalize_embeddings=True)
        for text, vector in zip(missing, np.asarray(vectors, dtype=np.float32)):
            cache[_key(text, max_tokens)] = vector
        _save_cache(cache)
    if not texts:
        return np.zeros((0, DIM), dtype=np.float32)
    return np.stack([cache[key] for key in keys])  # (n, 384)


def toy_embed(texts: Sequence[str], dim: int = 256) -> np.ndarray:
    """Bag-of-words vectors: each word adds 1 to the bucket its hash falls in. Unit length."""
    vectors = np.zeros((len(texts), dim), dtype=np.float32)
    for row, text in enumerate(texts):
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vectors[row, zlib.crc32(word.encode()) % dim] += 1.0
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.maximum(norms, 1e-9)
