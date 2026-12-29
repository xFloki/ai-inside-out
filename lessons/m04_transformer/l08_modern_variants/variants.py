"""The other modern changes, each as the few lines that matter.

Mixture of experts changes the MLP. Tiled ("flash") attention changes the order of the work and
not the result. Linear attention changes the formula itself.

    uv run python -m lessons.m04_transformer.l08_modern_variants.variants
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l08_modern_variants.grouped_query import softmax


# region: moe
class MixtureOfExperts:
    """Many small MLPs and a router that sends each token to a few of them."""

    def __init__(self, d_model: int, n_expert: int, top_k: int, rng: np.random.Generator):
        scale = d_model**-0.5
        self.top_k = top_k
        self.router = rng.normal(0, scale, (d_model, n_expert))
        self.up = rng.normal(0, scale, (n_expert, d_model, 2 * d_model))
        self.down = rng.normal(0, scale, (n_expert, 2 * d_model, d_model))

    def __call__(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        scores = x @ self.router  # (T, n_expert)
        chosen = np.argsort(-scores, axis=-1)[:, : self.top_k]  # (T, top_k)
        out = np.zeros_like(x)
        for t, experts in enumerate(chosen):
            share = softmax(scores[t, experts])  # how much each chosen expert counts
            for weight, e in zip(share, experts, strict=True):
                out[t] += weight * (np.maximum(x[t] @ self.up[e], 0) @ self.down[e])
        return out, chosen  # the experts that were not chosen did no work


# endregion


def causal_attention(q: np.ndarray, k: np.ndarray, v: np.ndarray) -> np.ndarray:
    """One head, written the textbook way: it stores the whole T x T table."""
    scores = q @ k.T / np.sqrt(q.shape[-1])
    scores[np.triu_indices(len(q), k=1)] = -np.inf
    return softmax(scores) @ v


# region: tiled
def tiled_attention(q: np.ndarray, k: np.ndarray, v: np.ndarray, tile: int) -> np.ndarray:
    """The same result while holding only one tile of the T x T table at a time."""
    n_tokens, d_head = q.shape
    out = np.empty((n_tokens, v.shape[1]))
    for start in range(0, n_tokens, tile):
        rows = np.arange(start, min(start + tile, n_tokens))
        top = np.full((len(rows), 1), -np.inf)  # running maximum, for a safe softmax
        total, mixed = np.zeros((len(rows), 1)), np.zeros((len(rows), v.shape[1]))
        for left in range(0, rows[-1] + 1, tile):
            cols = np.arange(left, min(left + tile, n_tokens))
            scores = q[rows] @ k[cols].T / np.sqrt(d_head)  # one tile
            scores[cols[None, :] > rows[:, None]] = -np.inf
            new_top = np.maximum(top, scores.max(axis=1, keepdims=True))
            weights, rescale = np.exp(scores - new_top), np.exp(top - new_top)
            total = total * rescale + weights.sum(axis=1, keepdims=True)
            mixed = mixed * rescale + weights @ v[cols]
            top = new_top
        out[rows] = mixed / total
    return out


# endregion


# region: linear
def feature(x: np.ndarray) -> np.ndarray:
    """Any positive function can replace the softmax here. This one is elu(x) + 1."""
    return np.where(x > 0, x + 1, np.exp(np.minimum(x, 0)))


def linear_attention(q: np.ndarray, k: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Causal attention without a softmax: two running sums replace the whole cache."""
    summary = np.zeros((k.shape[1], v.shape[1]))  # (d_head, d_head), however long the text
    total = np.zeros(k.shape[1])
    out = np.empty((len(q), v.shape[1]))
    for t in range(len(q)):
        summary += np.outer(feature(k[t]), v[t])
        total += feature(k[t])
        out[t] = feature(q[t]) @ summary / (feature(q[t]) @ total)
    return out


# endregion


def main() -> None:
    rng = seed_everything(0)
    q, k, v = rng.normal(size=(3, 100, 16))
    same = np.allclose(tiled_attention(q, k, v, tile=16), causal_attention(q, k, v))
    print("tiled attention gives the textbook result:", same)
    gap = np.abs(linear_attention(q, k, v) - causal_attention(q, k, v)).mean()
    print(f"linear attention does not: mean difference {gap:.2f}")

    moe = MixtureOfExperts(d_model=16, n_expert=8, top_k=2, rng=rng)
    _, chosen = moe(q[:5])
    for t, experts in enumerate(chosen):
        print(f"token {t} goes to experts {experts.tolist()} of 8")


if __name__ == "__main__":
    main()
