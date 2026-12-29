"""Write what the page shows: vectors of photos and sentences, and the evaluation.

    uv run python -m lessons.m13_capstones.c04_semantic_image_search.export

Files written to web/public/data/m13_capstones/c04_semantic_image_search/ (the photos themselves
come from ``make_photos.py``):

* vectors.bin + vectors.tensors.json: one row of 512 numbers per photo and per sentence.
* index.json: names, sentences, the usual score of every photo, and the first results in Python.
* evaluation.json: the output of ``evaluate.py``, and how far apart photos and sentences lie.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import export_dir, write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m13_capstones.c04_semantic_image_search.contrastive import clip_loss
from lessons.m13_capstones.c04_semantic_image_search.encoder import ClipEncoder
from lessons.m13_capstones.c04_semantic_image_search.evaluate import SEARCHES, evaluate, stems
from lessons.m13_capstones.c04_semantic_image_search.search import (
    LESSON,
    build_index,
    search_names,
)

SEED = 0

# Sentences without a single right answer: meanings, moods, other languages, and known failures.
MORE = [
    "a church",
    "sunflowers",
    "somewhere cozy and warm",
    "a spooky place",
    "a place to exercise",
    "a quiet place to read",
    "a forest in winter",
    "ein Wald im Winter",
    "a forest without snow",
    "a forest with snow",
    "a street with no cars",
    "one car",
    "a cat",
    "my grandmother's birthday",
]
# One small batch of the training game: photo i belongs with caption i.
BATCH = [
    ("misty_pines", "trees in fog"),
    ("indoor_pool", "somewhere to swim indoors"),
    ("venice_sunset", "the sun setting over the sea"),
    ("hamburg_hbf", "a red train"),
    ("theater_01", "a stage with a red curtain"),
    ("snowy_cemetery", "gravestones"),
]


def mean_off_diagonal(table: np.ndarray) -> float:
    return float(table[~np.eye(len(table), dtype=bool)].mean())


def main() -> None:
    seed_everything(SEED)
    encoder = ClipEncoder()
    index = build_index(export_dir(LESSON) / "photos", encoder)
    names, sentences = stems(index), [*SEARCHES, *MORE]
    texts = encoder.texts(sentences)
    write_tensors(LESSON, "vectors", {"photos": index.vectors, "texts": texts}, seed=SEED)

    def first(corrected: bool) -> list[list[str]]:
        return [
            [name.rsplit(".", 1)[0] for name, _ in index.search(q, 3, corrected=corrected)]
            for q in texts
        ]

    batch_photos = index.vectors[[names.index(name) for name, _ in BATCH]]
    batch_texts = texts[[sentences.index(caption) for _, caption in BATCH]]
    write_json(
        LESSON,
        "index",
        {
            "photos": names,
            "usual": index.usual,
            "sentences": sentences,
            "answers": SEARCHES,
            "by_name": {q: [names[i] for i in search_names(names, q)] for q in sentences},
            "reference": {"clip": first(False), "corrected": first(True)},
            "batch": [{"photo": name, "caption": caption} for name, caption in BATCH],
            "batch_loss": {
                str(scale): clip_loss(batch_photos, batch_texts, scale) for scale in (1, 10, 100)
            },
        },
        seed=SEED,
        digits=6,
    )
    cross = index.vectors @ texts.T
    write_json(
        LESSON,
        "evaluation",
        {
            "searches": len(SEARCHES),
            "rows": evaluate(index, encoder),
            "similarity": {
                "photo_photo": mean_off_diagonal(index.vectors @ index.vectors.T),
                "text_text": mean_off_diagonal(texts @ texts.T),
                "photo_text": float(cross.mean()),
                "photo_text_max": float(cross.max()),
            },
        },
        seed=SEED,
    )
    print(f"Wrote vectors, index and evaluation for {LESSON}")


if __name__ == "__main__":
    main()
