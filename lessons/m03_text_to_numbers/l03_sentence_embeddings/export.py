"""Write the data the sentence-embeddings page shows.

    uv run python -m lessons.m03_text_to_numbers.l03_sentence_embeddings.export

Writes to ``web/public/data/m03_text_to_numbers/l03_sentence_embeddings/``:

* ``corpus``             the 144 sentences, their topics and a 2D position each
* ``corpus_vectors``     their embeddings, (144, 384) float32
* ``queries``            preset queries with the results of semantic and keyword search
* ``query_vectors``      the embeddings of the preset queries
* ``pipeline``           one sentence followed through tokens, pooling and normalization
* ``similarity``         a matrix of cosine similarities between hand-picked sentences

Needs ``all-MiniLM-L6-v2`` from the Hugging Face Hub (91 MB, cached). Takes a few seconds.
"""

from __future__ import annotations

import time

import numpy as np
import torch
from sklearn.manifold import TSNE

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m03_text_to_numbers.l03_sentence_embeddings.embed import (
    MODEL,
    embed,
    keyword_scores,
    library_embed,
    load_corpus,
    load_model,
    mean_pool,
    normalize,
    search,
)

LESSON = "m03_text_to_numbers/l03_sentence_embeddings"
SEED = 0
TOP_K = 5

# Preset queries. "note" says what the query is there to show.
QUERIES = [
    ("How do I get my money back?", "No word in common with the best answer."),
    (
        "feline nap time",
        "No sentence says feline or nap. Several say time, which misleads word search.",
    ),
    ("Why is the sky so loud during a storm?", "A question finds the sentence that answers it."),
    ("my parcel never showed up", "Parcel, package and delivery land in the same place."),
    ("how to make dough puff up", "Everyday wording against textbook wording."),
    ("getting ill while on holiday", "British words, American corpus."),
    ("saving for unexpected expenses", "A description finds the name: emergency fund."),
    ("What keeps the beat in a group of musicians?", "Beat and tempo, group and band."),
    (
        "wehn did peopel land on teh moon",
        "Only land and moon still match anything. Word search ranks elephants level with the Moon.",
    ),
    ("When were the first Olympics?", "Two sentences mention the Olympics. Only one answers."),
    ("Which planet is not hot?", "Negation: the model mostly hears 'planet' and 'hot'."),
    ("¿Cuántas horas duerme un gato?", "Spanish query, English-only model."),
    ("How do I grow tomatoes?", "Nothing in the corpus answers this. Something is still nearest."),
]

# Sentences for the similarity matrix, in groups that should (or should not) look alike.
MATRIX_SENTENCES = [
    "A man is playing a guitar.",
    "Someone is strumming an instrument.",
    "The cat sleeps on the sofa.",
    "A kitten is napping on the couch.",
    "Stock prices fell sharply today.",
    "The market dropped this afternoon.",
    "The dog bit the man.",
    "The man bit the dog.",
    "I love this movie.",
    "I do not love this movie.",
]

PIPELINE_SENTENCES = ["The cat sleeps on the sofa.", "Cats nap."]
SHOWN_DIMS = 12  # how many of the 384 numbers the step-through shows


def export_corpus(tokenizer, model) -> tuple[list[str], np.ndarray, np.ndarray]:
    sentences, topics = load_corpus()
    started = time.perf_counter()
    corpus_vectors = embed(sentences, tokenizer, model)  # (144, 384)
    seconds = time.perf_counter() - started
    print(f"embedded {len(sentences)} sentences in {seconds:.1f} s")

    # Check our pooling against the library before anything is written.
    difference = float(np.abs(corpus_vectors - library_embed(sentences)).max())
    if difference > 1e-5:
        raise AssertionError(f"embed() and sentence-transformers differ by {difference}")

    query_vectors = embed([q for q, _ in QUERIES], tokenizer, model)

    # One 2D map for the sentences and the preset queries together, so a query's dot is
    # placed by the same procedure as everything else.
    everything = np.concatenate([corpus_vectors, query_vectors])
    xy = TSNE(n_components=2, perplexity=12, init="pca", random_state=SEED).fit_transform(
        everything
    )
    xy = (xy - xy.mean(axis=0)) / np.abs(xy - xy.mean(axis=0)).max()

    topic_names = list(dict.fromkeys(topics))
    payload = {
        "model": MODEL,
        "dim": corpus_vectors.shape[1],
        "topics": topic_names,
        "sentences": [
            {"text": s, "topic": topic_names.index(t), "xy": xy[i]}
            for i, (s, t) in enumerate(zip(sentences, topics))
        ],
        "max_difference_from_library": difference,
    }
    write_json(LESSON, "corpus", payload, seed=SEED, digits=4)
    write_tensors(LESSON, "corpus_vectors", {"vectors": corpus_vectors}, seed=SEED)
    write_tensors(LESSON, "query_vectors", {"vectors": query_vectors}, seed=SEED)

    queries = []
    for i, (text, note) in enumerate(QUERIES):
        top, scores = search(query_vectors[i], corpus_vectors, k=TOP_K)
        keywords = keyword_scores(text, sentences)
        keyword_top = [
            int(j) for j in np.argsort(-keywords, kind="stable")[:TOP_K] if keywords[j] > 0
        ]
        queries.append(
            {
                "text": text,
                "note": note,
                "xy": xy[len(sentences) + i],
                "semantic": [{"index": int(j), "score": float(s)} for j, s in zip(top, scores)],
                "keyword": [{"index": j, "score": float(keywords[j])} for j in keyword_top],
            }
        )
    write_json(LESSON, "queries", {"queries": queries}, seed=SEED, digits=4)
    return sentences, corpus_vectors, query_vectors


def export_pipeline(tokenizer, model) -> None:
    """Follow two sentences through the model, keeping every intermediate value."""
    batch = tokenizer(PIPELINE_SENTENCES, padding=True, return_tensors="pt")
    with torch.no_grad():
        token_vectors = model(**batch).last_hidden_state.numpy()  # (2, time, 384)
    mask = batch["attention_mask"].numpy()
    pooled = mean_pool(token_vectors, mask)
    norms = np.linalg.norm(pooled, axis=1)
    unit = pooled / norms[:, None]
    # What goes wrong when the mask is forgotten: padding rows are averaged in as well.
    careless = normalize(token_vectors.mean(axis=1))
    steps = []
    for i, sentence in enumerate(PIPELINE_SENTENCES):
        steps.append(
            {
                "text": sentence,
                "tokens": tokenizer.convert_ids_to_tokens(batch["input_ids"][i]),
                "ids": batch["input_ids"][i].tolist(),
                "mask": mask[i].tolist(),
                "token_vectors": token_vectors[i, :, :SHOWN_DIMS],
                "pooled": pooled[i, :SHOWN_DIMS],
                "norm": float(norms[i]),
                "unit": unit[i, :SHOWN_DIMS],
            }
        )
    payload = {
        "dim": int(token_vectors.shape[2]),
        "shown_dims": SHOWN_DIMS,
        "sentences": steps,
        "cosine": float(unit[0] @ unit[1]),
        "cosine_if_padding_averaged": float(careless[1] @ unit[1]),
        "parameters": sum(p.numel() for p in model.parameters()),
        "layers": model.config.num_hidden_layers,
        "max_tokens": 256,
    }
    write_json(LESSON, "pipeline", payload, seed=SEED, digits=4)


def export_similarity(tokenizer, model) -> None:
    vectors = embed(MATRIX_SENTENCES, tokenizer, model)
    write_json(
        LESSON,
        "similarity",
        {"sentences": MATRIX_SENTENCES, "matrix": vectors @ vectors.T},
        seed=SEED,
        digits=3,
    )


def main() -> None:
    seed_everything(SEED)
    tokenizer, model = load_model()
    export_corpus(tokenizer, model)
    export_pipeline(tokenizer, model)
    export_similarity(tokenizer, model)
    print(f"Wrote data for {LESSON}")


if __name__ == "__main__":
    main()
