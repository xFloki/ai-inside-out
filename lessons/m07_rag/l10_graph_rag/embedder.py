"""Turn text into vectors.

``embed`` uses a real sentence-embedding model, all-MiniLM-L6-v2 (22 million parameters,
384 dimensions, Apache-2.0). It downloads about 90 MB on first use and then runs offline.
Results are cached under ``.cache/`` so that scripts which embed the same text twice are instant.

``toy_embed`` needs no model at all: it counts words into a fixed number of buckets. It knows
nothing about meaning, only about shared words, but it has the same interface, so the tests
and the offline demo can run the whole pipeline with it.
"""

from __future__ import annotations

import hashlib
import re
import zlib
from collections.abc import Sequence

import numpy as np

from lessons.common.data import cache_dir

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_NAME = "cross-encoder/ms-marco-MiniLM-L6-v2"
DIM = 384

_model = None
_reader = None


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


def cross_encoder_scores(query: str, chunks: Sequence[str]) -> np.ndarray:
    """Relevance logit of each chunk for ``query``. Shape (len(chunks),), float32."""
    chunks = list(chunks)
    key = hashlib.sha256("\x1e".join([RERANKER_NAME, query, *chunks]).encode()).hexdigest()[:24]
    path = cache_dir() / "m07_rag" / "rerank" / f"{key}.npy"
    if path.exists():
        return np.load(path)

    global _reader
    if _reader is None:
        from sentence_transformers import CrossEncoder  # slow import, so do it lazily

        _reader = CrossEncoder(RERANKER_NAME, device="cpu")
    scores = _reader.predict([(query, chunk) for chunk in chunks])  # (n,)
    scores = np.asarray(scores, dtype=np.float32)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, scores)
    return scores


def toy_embed(texts: Sequence[str], dim: int = 256) -> np.ndarray:
    """Bag-of-words vectors: each word adds 1 to the bucket its hash falls in. Unit length."""
    vectors = np.zeros((len(texts), dim), dtype=np.float32)
    for row, text in enumerate(texts):
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vectors[row, zlib.crc32(word.encode()) % dim] += 1.0
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.maximum(norms, 1e-9)


def toy_scores(query: str, texts: Sequence[str]) -> np.ndarray:
    """How many words each text shares with the query. Stands in for the reranker in the tests."""
    return np.array([len(_words(query) & _words(text)) for text in texts], dtype=float)


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))
