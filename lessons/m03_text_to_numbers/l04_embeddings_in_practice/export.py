"""Write the data the embeddings-in-practice page shows.

    uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.export

Writes to ``web/public/data/m03_text_to_numbers/l04_embeddings_in_practice/``:

* ``tradeoff``    recall and storage for every model, dimension and precision
* ``examples``    a few questions followed through every setting
* ``multimodal``  CLIP similarities between captions and 16 drawn shapes

Needs the vectors cached by ``benchmark.py`` (it computes them if missing: about 6
minutes and 620 MB of model downloads) and CLIP (605 MB). With everything cached it
takes about a minute.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.benchmark import (
    MAX_TOKENS,
    MODELS,
    NUM_QUESTIONS,
    PRECISIONS,
    embed_questions_without_prompt,
    embed_squad,
    load_squad,
    recall_at,
    recall_by_collection_size,
    retrieve,
    storage_bytes,
)
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.compress import int8_ranges, to_int8
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.multimodal import (
    CLIP,
    COLORS,
    SHAPES,
    draw,
    embed_images_and_texts,
    shape_points,
)

LESSON = "m03_text_to_numbers/l04_embeddings_in_practice"
SEED = 0
NUM_EXAMPLES = 8

FREE_CAPTIONS = [
    "the sun", "a tomato", "grass", "the sky", "a lemon", "a stop sign",
    "a slice of pizza", "a Christmas tree", "a wheel", "a sheriff's badge",
]  # fmt: skip


def export_tradeoff() -> dict:
    """Recall for every setting, and which example questions each setting gets right."""
    paragraphs, questions, relevant, titles = load_squad(seed_everything(SEED))
    rng = np.random.default_rng(SEED)
    examples = np.sort(rng.choice(len(questions), size=NUM_EXAMPLES, replace=False))

    models = []
    example_ranks: dict[str, list] = {}
    for key, spec in MODELS.items():
        vectors = embed_squad(key)
        settings = []
        for dim in spec["dims"]:
            for precision in PRECISIONS:
                results = retrieve(vectors["queries"], vectors["corpus"], dim, precision)
                settings.append(
                    {
                        "dim": dim,
                        "precision": precision,
                        "bytes": storage_bytes(dim, precision),
                        "recall_at_1": recall_at(results, relevant, 1),
                        "recall_at_5": recall_at(results, relevant, 5),
                        "recall_at_10": recall_at(results, relevant, 10),
                    }
                )
                # Where the right paragraph landed for each example question (0 = not in the top 10).
                hits = results[examples] == relevant[examples, None]
                ranks = np.where(hits.any(axis=1), hits.argmax(axis=1) + 1, 0)
                example_ranks[f"{key}/{dim}/{precision}"] = ranks.tolist()
        without_prompt = None
        if spec["query_prompt"]:
            bare = embed_questions_without_prompt(key)
            results = retrieve(bare, vectors["corpus"], spec["dims"][0], "float32")
            without_prompt = {
                "recall_at_1": recall_at(results, relevant, 1),
                "recall_at_10": recall_at(results, relevant, 10),
            }
        models.append(
            {
                "without_query_prompt": without_prompt,
                "id": key,
                "name": spec["name"],
                "label": spec["label"],
                "year": spec["year"],
                "matryoshka": spec["matryoshka"],
                "full_dim": spec["dims"][0],
                "parameters": int(vectors["parameters"]),
                "paragraphs_per_second": round(float(vectors["paragraphs_per_second"])),
                "settings": settings,
            }
        )

    # What int8 does to one real vector, for the step-by-step figure.
    corpus = embed_squad("mxbai_xsmall")["corpus"]
    low, high = int8_ranges(corpus)
    sample = {
        "float32": corpus[0, :8],
        "low": low[:8],
        "high": high[:8],
        "int8": to_int8(corpus, low, high)[0, :8],
        "binary": (corpus[0, :8] > 0).astype(int),
    }

    minilm = embed_squad("minilm")
    payload = {
        "task": {
            "dataset": "SQuAD v1.1, development set",
            "paragraphs": len(paragraphs),
            "questions": NUM_QUESTIONS,
            "max_tokens": MAX_TOKENS,
            "paragraph_words_mean": round(float(np.mean([len(p.split()) for p in paragraphs]))),
        },
        "precisions": PRECISIONS,
        "models": models,
        "sample_vector": sample,
        "minilm_recall_by_collection_size": recall_by_collection_size(
            minilm["queries"], minilm["corpus"], relevant, [200, 500, 1000, len(paragraphs)]
        ),
    }
    write_json(LESSON, "tradeoff", payload, seed=SEED, digits=4)

    write_json(
        LESSON,
        "examples",
        {
            "questions": [
                {
                    "question": questions[i],
                    "article": titles[relevant[i]],
                    "paragraph_start": paragraphs[relevant[i]][:160],
                }
                for i in examples
            ],
            "ranks": example_ranks,
        },
        seed=SEED,
    )
    return payload


def export_multimodal() -> None:
    specs = [(shape, color) for shape in SHAPES for color in COLORS]
    images = [draw(shape, color) for shape, color in specs]
    exact = [f"a {color} {shape}" for shape, color in specs]
    captions = exact + FREE_CAPTIONS
    image_vectors, text_vectors = embed_images_and_texts(images, captions)
    similarity = text_vectors @ image_vectors.T  # (captions, images)
    # CLIP sharpens similarities with a learned factor of 100 before the softmax.
    logits = 100 * similarity
    probabilities = np.exp(logits - logits.max(axis=1, keepdims=True))
    probabilities /= probabilities.sum(axis=1, keepdims=True)
    correct = int((similarity[: len(exact)].argmax(axis=1) == np.arange(len(exact))).sum())
    payload = {
        "model": CLIP,
        "dim": int(image_vectors.shape[1]),
        "images": [
            {"shape": shape, "color": color, "rgb": COLORS[color]} for shape, color in specs
        ],
        "shape_points": {shape: shape_points(shape) for shape in SHAPES if shape != "circle"},
        "captions": captions,
        "exact_captions": len(exact),
        "exact_correct": correct,
        "similarity": similarity,
        "probability": probabilities,
    }
    write_json(LESSON, "multimodal", payload, seed=SEED, digits=3)


def main() -> None:
    seed_everything(SEED)
    export_tradeoff()
    export_multimodal()
    print(f"Wrote data for {LESSON}")


if __name__ == "__main__":
    main()
