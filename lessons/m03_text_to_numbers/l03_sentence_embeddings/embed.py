"""Sentence embeddings by hand: tokens in, one vector out, then search by meaning.

A sentence-embedding model is a small transformer plus two lines of arithmetic. The
transformer turns every token into a vector that already takes the whole sentence into
account. Averaging those vectors (*mean pooling*) gives one vector for the sentence, and
scaling it to length 1 turns a dot product into a cosine similarity.

Here the transformer is ``all-MiniLM-L6-v2`` (6 layers, 22.7 million parameters, vectors
of 384 numbers), run through ``transformers``. The pooling, the normalization and the
search are written out in NumPy, and checked against ``sentence-transformers``, the
library you would use in practice.

    uv run python -m lessons.m03_text_to_numbers.l03_sentence_embeddings.embed

The first run downloads the model from the Hugging Face Hub (91 MB, cached).
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

MODEL = "sentence-transformers/all-MiniLM-L6-v2"


# region: pooling
def mean_pool(token_vectors: np.ndarray, attention_mask: np.ndarray) -> np.ndarray:
    """Average the token vectors of each sentence, skipping the padding.

    ``token_vectors`` is (batch, time, d_model). ``attention_mask`` is (batch, time), 1 for a
    real token and 0 for padding added to make every sentence in the batch equally long.
    """
    mask = attention_mask[:, :, None]  # (batch, time, 1)
    return (token_vectors * mask).sum(axis=1) / mask.sum(axis=1)  # (batch, d_model)


def normalize(vectors: np.ndarray) -> np.ndarray:
    """Scale every row to length 1."""
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


# endregion


# region: embed
def load_model():
    """The tokenizer and the transformer, without the sentence-transformers wrapper."""
    return AutoTokenizer.from_pretrained(MODEL), AutoModel.from_pretrained(MODEL).eval()


def embed(sentences: list[str], tokenizer, model) -> np.ndarray:
    """Sentences -> unit vectors, (len(sentences), 384)."""
    batch = tokenizer(sentences, padding=True, truncation=True, max_length=256, return_tensors="pt")
    with torch.no_grad():
        token_vectors = model(**batch).last_hidden_state  # (batch, time, 384)
    pooled = mean_pool(token_vectors.numpy(), batch["attention_mask"].numpy())
    return normalize(pooled)


# endregion


# region: search
def search(query_vector: np.ndarray, corpus_vectors: np.ndarray, k: int = 5):
    """The ``k`` corpus rows most similar to the query, best first, with their scores.

    Every vector has length 1, so one matrix-vector product gives all the cosine
    similarities at once.
    """
    scores = corpus_vectors @ query_vector  # (N,)
    top = np.argsort(-scores)[:k]
    return top, scores[top]


# endregion


# region: keywords
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for", "from", "how", "i",
    "in", "is", "it", "my", "of", "on", "or", "so", "that", "the", "to", "was", "what", "when",
    "where", "which", "who", "why", "will", "with", "you", "your",
}  # fmt: skip


def content_words(text: str) -> set[str]:
    """Lower-case words of a text, without the most common function words."""
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP_WORDS


def keyword_scores(query: str, corpus: list[str]) -> np.ndarray:
    """The old way to search: the share of words two texts have in common (Jaccard)."""
    q = content_words(query)
    scores = []
    for sentence in corpus:
        s = content_words(sentence)
        scores.append(len(q & s) / len(q | s) if q | s else 0.0)
    return np.array(scores)


# endregion


def load_corpus() -> tuple[list[str], list[str]]:
    """The 144 sentences written for this lesson, and the topic of each."""
    lines = (Path(__file__).parent / "corpus.txt").read_text(encoding="utf-8").splitlines()
    rows = [line.split("\t") for line in lines if line and not line.startswith("#")]
    return [sentence for _, sentence in rows], [topic for topic, _ in rows]


def library_embed(sentences: list[str]) -> np.ndarray:
    """The same vectors from sentence-transformers, as you would compute them in practice."""
    # region: library
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL)
    return model.encode(sentences, normalize_embeddings=True)
    # endregion


def main() -> None:
    tokenizer, model = load_model()
    sentences, _ = load_corpus()
    corpus_vectors = embed(sentences, tokenizer, model)
    print(f"{len(sentences)} sentences -> array of shape {corpus_vectors.shape}")

    difference = np.abs(corpus_vectors - library_embed(sentences)).max()
    print(f"largest difference from sentence-transformers: {difference:.1e}\n")

    for query in ["How do I get my money back?", "feline nap time"]:
        query_vector = embed([query], tokenizer, model)[0]
        print(f"query: {query}")
        top, scores = search(query_vector, corpus_vectors, k=3)
        for i, score in zip(top, scores):
            print(f"  {score:.2f}  {sentences[i]}")
        best = int(np.argmax(keyword_scores(query, sentences)))
        print(f"  by shared words: {sentences[best]}\n")


if __name__ == "__main__":
    main()
