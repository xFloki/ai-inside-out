"""Measure retrieval quality as embeddings are cut down, on a real question-answering set.

The task: given a question from SQuAD, find the Wikipedia paragraph that answers it among
all 2,067 paragraphs of the SQuAD development set. Recall@10 is the share of questions
whose paragraph is among the 10 nearest. The same questions and paragraphs are embedded
with three models, then each set of vectors is truncated and quantized in every way
``compress.py`` knows.

    uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.benchmark

The first run downloads SQuAD v1.1 dev (4.9 MB, CC BY-SA 4.0) and three models (91 MB,
91 MB and 436 MB), and embeds everything: about 6 minutes on 4 CPU cores. The vectors
are cached under ``.cache/``, so later runs take seconds.
"""

from __future__ import annotations

import json
import time

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from lessons.common.data import cache_dir, fetch
from lessons.common.seeds import seed_everything
from lessons.m03_text_to_numbers.l04_embeddings_in_practice.compress import (
    bytes_per_vector,
    int8_ranges,
    search_binary,
    search_binary_rescored,
    search_float,
    search_int8,
    to_binary,
    to_int8,
    truncate,
)

SQUAD_URL = (
    "https://raw.githubusercontent.com/rajpurkar/SQuAD-explorer/master/dataset/dev-v1.1.json"
)
SQUAD_SHA256 = "95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9"
NUM_QUESTIONS = 2000
MAX_TOKENS = 256  # every model reads at most this many tokens of a paragraph
SEED = 0

MODELS = {
    "minilm": {
        "name": "sentence-transformers/all-MiniLM-L6-v2",
        "label": "all-MiniLM-L6-v2",
        "year": 2021,
        "matryoshka": False,
        "query_prompt": None,
        "dims": [384, 256, 192, 128, 96, 64, 48, 32, 16],
    },
    "mxbai_xsmall": {
        "name": "mixedbread-ai/mxbai-embed-xsmall-v1",
        "label": "mxbai-embed-xsmall-v1",
        "year": 2024,
        "matryoshka": True,
        "query_prompt": None,
        "dims": [384, 256, 192, 128, 96, 64, 48, 32, 16],
    },
    "arctic_m": {
        "name": "Snowflake/snowflake-arctic-embed-m-v1.5",
        "label": "snowflake-arctic-embed-m-v1.5",
        "year": 2024,
        "matryoshka": True,
        "query_prompt": "Represent this sentence for searching relevant passages: ",
        "dims": [768, 512, 384, 256, 192, 128, 96, 64, 48, 32, 16],
    },
}
PRECISIONS = ["float32", "int8", "binary", "binary_rescored"]


# region: data
def load_squad(rng: np.random.Generator) -> tuple[list[str], list[str], np.ndarray, list[str]]:
    """Paragraphs, a random sample of questions, each question's paragraph, article titles."""
    path = fetch(SQUAD_URL, "squad_dev_v1.1.json", sha256=SQUAD_SHA256)
    articles = json.loads(path.read_text(encoding="utf-8"))["data"]
    paragraphs, titles, questions, answers = [], [], [], []
    for article in articles:
        for paragraph in article["paragraphs"]:
            for qa in paragraph["qas"]:
                questions.append(qa["question"].strip())
                answers.append(len(paragraphs))  # the row of the paragraph that answers it
            paragraphs.append(paragraph["context"])
            titles.append(article["title"].replace("_", " "))
    chosen = np.sort(rng.choice(len(questions), size=NUM_QUESTIONS, replace=False))
    return paragraphs, [questions[i] for i in chosen], np.array(answers)[chosen], titles


# endregion


def embed_squad(key: str) -> dict:
    """Unit vectors of every paragraph and question from one model. Cached on disk."""
    path = cache_dir() / f"m03_l04_{key}.npz"
    if not path.exists():
        spec = MODELS[key]
        paragraphs, questions, _, _ = load_squad(seed_everything(SEED))
        # float32 on purpose: one of the models ships in float16, which is slow on a CPU.
        model = SentenceTransformer(
            spec["name"], device="cpu", model_kwargs={"dtype": torch.float32}
        )
        model.max_seq_length = MAX_TOKENS
        started = time.perf_counter()
        corpus = model.encode(paragraphs, batch_size=32, normalize_embeddings=True)
        seconds = time.perf_counter() - started
        queries = model.encode(
            questions, batch_size=64, normalize_embeddings=True, prompt=spec["query_prompt"]
        )
        np.savez(
            path,
            corpus=corpus.astype(np.float32),
            queries=queries.astype(np.float32),
            paragraphs_per_second=len(paragraphs) / seconds,
            parameters=sum(p.numel() for p in model.parameters()),
        )
    with np.load(path) as saved:
        return {name: saved[name] for name in saved.files}


def embed_questions_without_prompt(key: str) -> np.ndarray:
    """The questions again, without the prefix the model expects. Cached on disk."""
    path = cache_dir() / f"m03_l04_{key}_no_prompt.npy"
    if not path.exists():
        _, questions, _, _ = load_squad(seed_everything(SEED))
        model = SentenceTransformer(
            MODELS[key]["name"], device="cpu", model_kwargs={"dtype": torch.float32}
        )
        model.max_seq_length = MAX_TOKENS
        vectors = model.encode(questions, batch_size=64, normalize_embeddings=True, prompt="")
        np.save(path, vectors.astype(np.float32))
    return np.load(path)


# region: evaluate
def retrieve(queries: np.ndarray, corpus: np.ndarray, dim: int, precision: str, k: int = 10):
    """The top ``k`` paragraphs for every query, after cutting to ``dim`` and ``precision``."""
    corpus, queries = truncate(corpus, dim), truncate(queries, dim)
    if precision == "float32":
        return np.array([search_float(q, corpus, k) for q in queries])
    if precision == "int8":
        low, high = int8_ranges(corpus)
        stored = to_int8(corpus, low, high)
        return np.array([search_int8(q, stored, low, high, k) for q in queries])
    stored = to_binary(corpus)
    if precision == "binary":
        return np.array([search_binary(q, stored, k) for q in queries])
    return np.array([search_binary_rescored(q, stored, k) for q in queries])


def recall_at(results: np.ndarray, relevant: np.ndarray, k: int) -> float:
    """Share of queries whose relevant paragraph is among the first ``k`` results."""
    return float((results[:, :k] == relevant[:, None]).any(axis=1).mean())


# endregion


def recall_by_collection_size(queries, corpus, relevant, sizes, draws: int = 10) -> dict:
    """Recall@10 inside random samples of the collection: more paragraphs, more near misses.

    For each sample only the questions whose paragraph is in it are counted. Returns the mean
    over ``draws`` samples per size, for full float32, full binary and 64 dimensions.
    """
    small_corpus, small_queries = truncate(corpus, 64), truncate(queries, 64)
    signs, query_signs = np.where(corpus > 0, 1.0, -1.0), np.where(queries > 0, 1.0, -1.0)
    all_scores = {
        "float32": queries @ corpus.T,
        "binary": query_signs @ signs.T,  # d - 2 x Hamming distance: the same order
        "64 dims": small_queries @ small_corpus.T,
    }
    rng = np.random.default_rng(SEED)
    samples = {n: [rng.permutation(len(corpus))[:n] for _ in range(draws)] for n in sizes}
    table = {"sizes": list(sizes)}
    for name, scores in all_scores.items():
        table[name] = []
        for n in sizes:
            recalls = []
            for kept in samples[n]:
                asked = np.isin(relevant, kept)
                right = scores[asked, relevant[asked]][:, None]
                better = (scores[asked][:, kept] > right).sum(axis=1)  # paragraphs ranked above
                recalls.append((better < 10).mean())
            table[name].append(float(np.mean(recalls)))
    return table


def storage_bytes(dim: int, precision: str) -> float:
    return bytes_per_vector(dim, "binary" if precision == "binary_rescored" else precision)


def main() -> None:
    _, _, relevant, _ = load_squad(seed_everything(SEED))
    for key, spec in MODELS.items():
        vectors = embed_squad(key)
        print(f"\n{spec['label']}  ({int(vectors['parameters']) / 1e6:.0f}M parameters, "
              f"{float(vectors['paragraphs_per_second']):.0f} paragraphs/s)")  # fmt: skip
        print("   dims  precision        bytes  recall@1  recall@10")
        full = spec["dims"][0]
        for dim, precision in [(full, "float32"), (full, "int8"), (full, "binary"),
                               (full, "binary_rescored"), (64, "float32"), (64, "int8")]:  # fmt: skip
            results = retrieve(vectors["queries"], vectors["corpus"], dim, precision)
            print(f"   {dim:4d}  {precision:15s} {storage_bytes(dim, precision):6g}"
                  f"  {recall_at(results, relevant, 1):8.3f}  {recall_at(results, relevant, 10):9.3f}")  # fmt: skip


if __name__ == "__main__":
    main()
