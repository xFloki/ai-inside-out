"""Measure how strongly each clue word is tied to each word on the table.

    uv run python -m lessons.m13_capstones.c05_secret_word.associations

Embeds every candidate and every clue of every pack with a small sentence-embedding
model (``sentence-transformers/all-MiniLM-L6-v2``, 22 M parameters, Apache-2.0, a 90 MB
download on first use) and stores the cosine similarities in ``associations.json``.
That file is committed, so the bots, the tests and ``export.py`` never need the model.
Rerun this script only after editing ``words.py``.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from lessons.m13_capstones.c05_secret_word.words import PACKS, Pack

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
PATH = Path(__file__).parent / "associations.json"


# region: strengths
def strengths(pack: Pack, embed) -> np.ndarray:
    """Cosine similarity between every clue and every candidate, clipped at zero.

    ``embed`` maps a list of words to unit vectors, one row each. With unit vectors
    the cosine similarity is the dot product.
    """
    clues = embed(list(pack.clues))  # (n_clues, d)
    candidates = embed(list(pack.candidates))  # (n_candidates, d)
    return np.clip(clues @ candidates.T, 0.0, 1.0)  # (n_clues, n_candidates)


# endregion


def load() -> dict[str, np.ndarray]:
    """Topic -> strength matrix ``(n_clues, n_candidates)``, read from the committed file."""
    stored = json.loads(PATH.read_text(encoding="utf-8"))
    return {topic: np.array(rows, dtype=np.float64) for topic, rows in stored["strength"].items()}


def main() -> None:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL, device="cpu")

    def embed(words: list[str]) -> np.ndarray:
        return model.encode(words, normalize_embeddings=True)

    strength = {
        pack.topic: [[round(float(v), 3) for v in row] for row in strengths(pack, embed)]
        for pack in PACKS
    }
    PATH.write_text(
        json.dumps({"model": MODEL, "strength": strength}, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {PATH} ({PATH.stat().st_size:,} bytes)")
    for pack in PACKS[:2]:
        matrix = np.array(strength[pack.topic])
        for j, candidate in enumerate(pack.candidates):
            best = [pack.clues[i] for i in np.argsort(-matrix[:, j])[:6]]
            print(f"  {candidate:>10}: {', '.join(best)}")


if __name__ == "__main__":
    main()
