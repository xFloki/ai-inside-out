"""Real vectors with a real label: lines of Shakespeare and who says them.

``embed`` uses all-MiniLM-L6-v2 (22 million parameters, 384 dimensions, Apache-2.0). It
downloads about 90 MB on first use and then runs offline. Results are cached under ``.cache/``,
so only the first run pays for the model (a few minutes for 10,200 lines on a laptop CPU).
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from lessons.common.data import cache_dir, tiny_shakespeare
from lessons.common.seeds import seed_everything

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


@dataclass(frozen=True)
class Line:
    text: str
    speaker: str


def shakespeare_lines(n: int, rng: np.random.Generator) -> list[Line]:
    """``n`` distinct lines with at least five words and who says them, in random order.

    A line that two characters say goes to the first one.
    """
    seen: dict[str, str] = {}
    speaker, starts = "", True
    for raw in tiny_shakespeare().splitlines():
        text = raw.strip()
        if starts and text.endswith(":"):  # "ROMEO:" opens a speech
            speaker, starts = text[:-1], False
            continue
        starts = not text
        if len(text.split()) >= 5 and not text.endswith(":"):
            seen.setdefault(text, speaker)
    lines = [Line(text, name) for text, name in seen.items()]
    return [lines[i] for i in rng.permutation(len(lines))[:n]]


def load_vectors(
    n: int = 10_000, n_queries: int = 200
) -> tuple[np.ndarray, np.ndarray, list[Line]]:
    """``n`` stored vectors, ``n_queries`` more to ask with, and the stored lines."""
    lines = shakespeare_lines(n + n_queries, seed_everything(0))
    vectors = embed([line.text for line in lines])  # (n + n_queries, 384)
    return vectors[:n], vectors[n:], lines[:n]
