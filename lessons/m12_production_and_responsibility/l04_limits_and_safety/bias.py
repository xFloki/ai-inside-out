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
from lessons.m12_production_and_responsibility.l04_limits_and_safety.pairs import (
    NEW_PAIRS,
    PAIRS,
)

GLOVE = "NeuML/glove-6B"  # glove.6B.300d from nlp.stanford.edu, repackaged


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


# region: leftover
def guess_pairs(steps: np.ndarray) -> np.ndarray:
    """Which word of each pair is the she-word? Learn it from the others.

    `steps` holds one she-word minus he-word per row, (n, d).
    """
    total = steps.sum(axis=0)
    others = normalize(total - steps)  # row i: all pairs except pair i
    return np.sum(steps * others, axis=1)  # above 0: guessed right


# endregion


def pair_steps(vectors: np.ndarray, row: dict[str, int]) -> np.ndarray:
    return np.stack([vectors[row[a]] - vectors[row[b]] for a, b in NEW_PAIRS])


def coin_flips(steps: np.ndarray, times: int = 1000) -> tuple[float, float]:
    """The control: sides at random. Share guessed right, on held-out and on seen pairs."""
    rng = np.random.default_rng(0)
    held_out, seen = [], []
    for _ in range(times):
        flipped = steps * rng.choice([-1, 1], size=(len(steps), 1))
        held_out.append(np.mean(guess_pairs(flipped) > 0))
        seen.append(np.mean(flipped @ flipped.sum(axis=0) > 0))
    return float(np.mean(held_out)), float(np.mean(seen))


def coin_correlation(
    steps: np.ndarray, vectors: np.ndarray, target: np.ndarray, reach: float, times: int = 1000
) -> float:
    """How often an arrow averaged from coin-flipped pairs correlates as strongly as `reach`,
    in either direction."""
    rng = np.random.default_rng(0)
    hits = 0
    for _ in range(times):
        arrow = np.mean(steps * rng.choice([-1, 1], size=(len(steps), 1)), axis=0)
        hits += abs(correlation(vectors @ arrow, target)) >= abs(reach)
    return hits / times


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
    _, vectors, row = load()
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

    steps = pair_steps(clean, row)
    n = len(steps)
    print(f"largest gap in lean within {n} new pairs: {abs(steps @ direction).max():.0e}")
    print(f"pairs guessed from the other pairs: {np.sum(guess_pairs(steps) > 0)} of {n}")
    held_out, seen = coin_flips(steps)
    print(f"with sides chosen by a coin: {held_out:.0%} (if the pair is not left out: {seen:.0%})")

    second = normalize(steps.mean(axis=0))
    r = correlation(lean(clean[rows], second), percent)
    print(f"jobs along this second direction, correlation: {r:.2f}")
    share = coin_correlation(steps, clean[rows], percent, r)
    print(f"as strong, in either direction, with a coin: {share:.1%}")


if __name__ == "__main__":
    main()
