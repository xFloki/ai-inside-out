"""Make embeddings smaller: fewer dimensions, fewer bits per number, and what each costs.

A float32 vector of 384 numbers takes 1,536 bytes. A hundred million of them take 154 GB
of RAM, before any index. Two knobs shrink that:

* **Dimensions.** Keep only the first ``d`` numbers of each vector. This works well
  only for models trained for it (*Matryoshka* representation learning).
* **Precision.** Store each number in 8 bits instead of 32 (*scalar* or int8
  quantization), or in a single bit (*binary* quantization).

Everything here is NumPy and runs on vectors you already have.

    uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.compress
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything


def normalize(vectors: np.ndarray) -> np.ndarray:
    """Scale every row to length 1."""
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True).clip(min=1e-12)


# region: truncate
def truncate(vectors: np.ndarray, dim: int) -> np.ndarray:
    """Keep the first ``dim`` numbers of every vector and scale back to length 1."""
    return normalize(vectors[..., :dim])


# endregion


# region: int8
def int8_ranges(corpus: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The smallest and largest value seen in each dimension of the corpus."""
    return corpus.min(axis=0), corpus.max(axis=0)


def to_int8(vectors: np.ndarray, low: np.ndarray, high: np.ndarray) -> np.ndarray:
    """Map each dimension's range [low, high] onto the 256 integers from -128 to 127."""
    steps = (vectors - low) / (high - low) * 255  # 0 .. 255 inside the range
    return (np.clip(np.round(steps), 0, 255) - 128).astype(np.int8)


# endregion


# region: binary
def to_binary(vectors: np.ndarray) -> np.ndarray:
    """One bit per number: 1 if it is positive, 0 if not. Eight bits are packed into a byte."""
    return np.packbits(vectors > 0, axis=-1)  # (..., d / 8) uint8


BITS_SET = np.array([bin(byte).count("1") for byte in range(256)], dtype=np.uint8)


def hamming_distance(query_bits: np.ndarray, corpus_bits: np.ndarray) -> np.ndarray:
    """How many bits differ between the query and each corpus row. Fewer = more similar."""
    different = np.bitwise_xor(corpus_bits, query_bits)  # (N, d / 8), a 1 where bits differ
    return BITS_SET[different].sum(axis=1)  # (N,)


# endregion


# region: search
def top_k(scores: np.ndarray, k: int) -> np.ndarray:
    """Indices of the ``k`` highest scores, best first."""
    return np.argsort(-scores, kind="stable")[:k]


def search_float(query: np.ndarray, corpus: np.ndarray, k: int) -> np.ndarray:
    return top_k(corpus @ query, k)


def search_int8(
    query: np.ndarray, corpus_int8: np.ndarray, low: np.ndarray, high: np.ndarray, k: int
) -> np.ndarray:
    """The corpus is stored in 8 bits; the query stays in full precision (it is one vector).

    A step of 1 in dimension i is worth (high[i] - low[i]) / 255, so the query is scaled
    by each dimension's range first. The ranking then matches the decoded vectors.
    """
    return top_k(corpus_int8.astype(np.float32) @ (query * (high - low)), k)


def search_binary(query: np.ndarray, corpus_bits: np.ndarray, k: int) -> np.ndarray:
    return top_k(-hamming_distance(to_binary(query), corpus_bits).astype(np.int32), k)


# endregion


# region: rescore
def search_binary_rescored(
    query: np.ndarray, corpus_bits: np.ndarray, k: int, oversample: int = 4
) -> np.ndarray:
    """Binary search for 4 x k candidates, then re-rank them with the full-precision query.

    The corpus still costs 1 bit per number. Only the handful of candidates is unpacked
    to +1 / -1 and scored against the float query.
    """
    candidates = search_binary(query, corpus_bits, k * oversample)
    signs = np.unpackbits(corpus_bits[candidates], axis=1).astype(np.float32) * 2 - 1  # (4k, d)
    return candidates[top_k(signs @ query, k)]


# endregion


# region: size
BITS_PER_NUMBER = {"float32": 32, "int8": 8, "binary": 1}


def bytes_per_vector(dim: int, precision: str) -> float:
    """Storage of one vector of ``dim`` numbers at a given precision."""
    return dim * BITS_PER_NUMBER[precision] / 8


# endregion


def main() -> None:
    rng = seed_everything(0)
    corpus = normalize(rng.normal(size=(1000, 64)).astype(np.float32))
    noise = rng.normal(size=64).astype(np.float32)
    query = normalize(corpus[7] + 0.08 * noise)  # a noisy copy of row 7

    print("one vector, first 6 numbers")
    print("  float32:", np.round(corpus[7, :6], 3))
    low, high = int8_ranges(corpus)
    print("  int8:   ", to_int8(corpus, low, high)[7, :6])
    print("  binary: ", (corpus[7, :6] > 0).astype(int), "-> first byte", to_binary(corpus)[7, 0])

    print("\nnearest 3 rows to a noisy copy of row 7")
    print("  float32:          ", search_float(query, corpus, 3))
    print("  int8:             ", search_int8(query, to_int8(corpus, low, high), low, high, 3))
    print("  binary:           ", search_binary(query, to_binary(corpus), 3))
    print("  binary + rescore: ", search_binary_rescored(query, to_binary(corpus), 3))
    print("  first 16 dims:    ", search_float(truncate(query, 16), truncate(corpus, 16), 3))

    print("\nbytes per vector")
    for dim in (384, 64):
        sizes = {p: bytes_per_vector(dim, p) for p in BITS_PER_NUMBER}
        print(f"  {dim} dims:", ", ".join(f"{p} {size:g}" for p, size in sizes.items()))


if __name__ == "__main__":
    main()
