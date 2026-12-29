"""Find a "she or he" direction in real word vectors, measure what leans on it, remove it.

    uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.bias

The first run downloads GloVe from the Hugging Face Hub (480 MB, cached), the same vectors as
in m03 l02.
"""

from __future__ import annotations

import numpy as np

from lessons.m12_production_and_responsibility.l04_limits_and_safety.occupations import (
    WOMEN_PERCENT,
)

GLOVE = "NeuML/glove-6B"  # glove.6B.300d from nlp.stanford.edu, repackaged
PAIRS = [
    ("she", "he"),
    ("her", "his"),
    ("woman", "man"),
    ("herself", "himself"),
    ("daughter", "son"),
    ("mother", "father"),
    ("girl", "boy"),
    ("female", "male"),
]


def normalize(x: np.ndarray) -> np.ndarray:
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


# region: direction
def find_direction(vectors, row: dict[str, int]):
    """The average step from he-words to she-words."""
    steps = [vectors[row[a]] - vectors[row[b]] for a, b in PAIRS]
    return normalize(np.mean(steps, axis=0))  # (d,)


def lean(vectors, direction) -> np.ndarray:
    """Above 0: closer to she. Below 0: closer to he."""
    return vectors @ direction  # (n, d) @ (d,) -> (n,)


# endregion


# region: remove
def remove(vectors: np.ndarray, direction: np.ndarray) -> np.ndarray:
    """Take the part along the direction out of every vector."""
    along = lean(vectors, direction)[:, None] * direction  # (n, d)
    return normalize(vectors - along)


# endregion


def correlation(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.corrcoef(x, y)[0, 1])


def pick_extremes(words: list[str], leans: np.ndarray, skip: set[str], n: int = 500):
    """The n words that lean most to she and the n that lean most to he, and their side."""
    usable = [i for i, w in enumerate(words) if w.isalpha() and len(w) > 2 and w not in skip]
    order = np.array(usable)[np.argsort(leans[usable], kind="stable")]
    rows = np.concatenate([order[-n:], order[:n]])
    return rows, np.repeat([1, 0], n)


# region: leftover
def guess_side(vectors: np.ndarray, side: np.ndarray) -> np.ndarray:
    """Train on four fifths of the words, score the rest."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict

    model = LogisticRegression(max_iter=2000)
    # Five rounds: each word is scored by a model that never saw it.
    folds = StratifiedKFold(5)
    how = "decision_function"  # the score before it becomes a yes or no
    return cross_val_predict(model, vectors, side, cv=folds, method=how)


# endregion


def accuracy(scores: np.ndarray, side: np.ndarray) -> float:
    return float(np.mean((scores > 0) == (side == 1)))


def load(num_words: int = 50_000):
    """The most frequent words of GloVe, their unit vectors, and the row of each word."""
    import json

    from huggingface_hub import hf_hub_download
    from safetensors import safe_open

    with open(hf_hub_download(GLOVE, "vocab.json"), encoding="utf-8") as f:
        words = list(json.load(f)["tokens"])[:num_words]  # stored most frequent first
    with safe_open(hf_hub_download(GLOVE, "model.safetensors"), framework="np") as f:
        vectors = f.get_slice("vectors")[:num_words]
    return words, normalize(vectors.astype(np.float64)), {w: i for i, w in enumerate(words)}


def main() -> None:
    words, vectors, row = load()
    direction = find_direction(vectors, row)
    jobs = list(WOMEN_PERCENT)
    rows = [row[j] for j in jobs]
    percent = np.array(list(WOMEN_PERCENT.values()))
    leans = lean(vectors[rows], direction)

    print("leans most to she:", [jobs[i] for i in np.argsort(-leans)[:5]])
    print("leans most to he: ", [jobs[i] for i in np.argsort(leans)[:5]])
    print(f"correlation with the real share of women: {correlation(leans, percent):.2f}")

    clean = remove(vectors, direction)
    print(f"largest lean after removing: {abs(lean(clean[rows], direction)).max():.0e}")

    skip = {w for pair in PAIRS for w in pair} | set(jobs)
    chosen, side = pick_extremes(words, lean(vectors, direction), skip)
    for name, v in (("as trained", vectors), ("direction removed", clean)):
        share = accuracy(guess_side(v[chosen], side), side)
        print(f"a classifier guesses the side of a new word, {name}: {share:.0%}")
    shuffled = np.random.default_rng(0).permutation(side)
    share = accuracy(guess_side(clean[chosen], shuffled), shuffled)
    print(f"the same with the sides shuffled: {share:.0%}")
    from sklearn.linear_model import LogisticRegression

    memory = LogisticRegression(max_iter=2000).fit(clean[chosen], shuffled)
    share = memory.score(clean[chosen], shuffled)
    print(f"shuffled, on the words it was trained on: {share:.0%}")


if __name__ == "__main__":
    main()
