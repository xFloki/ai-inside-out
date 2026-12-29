"""Self-attention and multi-head attention from scratch in NumPy.

In self-attention the queries, keys and values all come from the same
sequence: every token is turned into a query, a key and a value by three
learned matrices, and then attends to the tokens of its own sentence.

Run the demo from the repository root:

    uv run python -m lessons.m04_transformer.l02_self_attention.self_attention
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import make_rng


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """Positive weights that sum to 1. A score of -inf gets a weight of exactly 0."""
    x = x - x.max(axis=axis, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)


# region: causal_mask
def causal_mask(n_tokens: int) -> np.ndarray:
    """True where looking is allowed: token i may look at tokens 0..i, never ahead."""
    return np.tril(np.ones((n_tokens, n_tokens), dtype=bool))


# endregion


# region: self_attention
def self_attention(
    x: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
    mask: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """One attention head over a sequence. Returns every intermediate step by name.

    x             (T, d_model)       one row per token
    w_q, w_k, w_v (d_model, d_head)  the three learned projections
    mask          (T, T) of bool     True where looking is allowed
    """
    q = x @ w_q  # (T, d_head) what each token is looking for
    k = x @ w_k  # (T, d_head) what each token can be found by
    v = x @ w_v  # (T, d_head) what each token hands over
    d_head = q.shape[-1]
    scores = q @ k.T / np.sqrt(d_head)  # (T, T) row i: token i scores every token
    if mask is not None:
        scores = np.where(mask, scores, -np.inf)  # forbidden pairs can never win
    weights = softmax(scores, axis=-1)  # (T, T) every row sums to 1
    output = weights @ v  # (T, d_head) each token's blend of values
    steps = {"q": q, "k": k, "v": v}
    return steps | {"scores": scores, "weights": weights, "output": output}


# endregion


# region: multi_head
def multi_head_attention(
    x: np.ndarray,
    heads: list[dict[str, np.ndarray]],
    w_o: np.ndarray,
    mask: np.ndarray | None = None,
) -> dict:
    """Run several heads, glue their outputs side by side, and mix them with w_o.

    heads  one {"w_q", "w_k", "w_v"} per head, each matrix (d_model, d_head)
    w_o    (n_head * d_head, d_model)
    """
    steps = [self_attention(x, h["w_q"], h["w_k"], h["w_v"], mask) for h in heads]
    outputs = [s["output"] for s in steps]  # n_head times (T, d_head)
    concat = np.concatenate(outputs, axis=-1)  # (T, n_head * d_head)
    output = concat @ w_o  # (T, d_model) back to the width of the input
    return {"heads": steps, "concat": concat, "output": output}


# endregion


# region: batched
def multi_head_attention_batched(
    x: np.ndarray,
    w_q: np.ndarray,
    w_k: np.ndarray,
    w_v: np.ndarray,
    w_o: np.ndarray,
    n_head: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """The same computation the way libraries write it: all heads at once, no Python loop.

    w_q, w_k, w_v, w_o are (d_model, d_model): the per-head matrices stored side by side.
    """
    n_tokens, d_model = x.shape
    d_head = d_model // n_head

    def split(t: np.ndarray) -> np.ndarray:  # (T, d_model) -> (n_head, T, d_head)
        return t.reshape(n_tokens, n_head, d_head).transpose(1, 0, 2)

    q, k, v = split(x @ w_q), split(x @ w_k), split(x @ w_v)
    scores = q @ k.transpose(0, 2, 1) / np.sqrt(d_head)  # (n_head, T, T)
    if mask is not None:
        scores = np.where(mask, scores, -np.inf)
    weights = softmax(scores, axis=-1)  # (n_head, T, T)
    out = weights @ v  # (n_head, T, d_head)
    concat = out.transpose(1, 0, 2).reshape(n_tokens, d_model)  # (T, d_model)
    return concat @ w_o


# endregion


def stack_heads(heads: list[dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    """Store per-head matrices side by side, the layout the batched version expects."""
    return {
        name: np.concatenate([h[name] for h in heads], axis=1) for name in ("w_q", "w_k", "w_v")
    }


# region: small_example
# Small numbers on purpose, so that every step can be checked by hand. The
# embeddings and the weights are random draws from a coarse grid: nothing here
# was trained. In a real model all of these matrices are learned. The seed was
# picked among a few hundred so that the two heads show clearly different patterns.
TOKENS = ["the", "cat", "sat", "down"]
D_MODEL = 4
N_HEAD = 2
D_HEAD = D_MODEL // N_HEAD
EXAMPLE_SEED = 151


def small_example(seed: int = EXAMPLE_SEED) -> dict:
    """Embeddings for four tokens and the weights of a two-head attention layer."""
    rng = make_rng(seed)
    x = rng.integers(-2, 3, size=(len(TOKENS), D_MODEL)) / 2  # steps of 0.5 in [-1, 1]
    heads = [
        {
            name: rng.integers(-1, 2, size=(D_MODEL, D_HEAD)).astype(float)  # -1, 0 or 1
            for name in ("w_q", "w_k", "w_v")
        }
        for _ in range(N_HEAD)
    ]
    w_o = rng.integers(-1, 2, size=(D_MODEL, D_MODEL)).astype(float)  # -1, 0 or 1
    return {"tokens": TOKENS, "x": x, "heads": heads, "w_o": w_o}


# endregion


def main() -> None:
    np.set_printoptions(precision=2, suppress=True)
    example = small_example()
    x, heads, w_o = example["x"], example["heads"], example["w_o"]
    result = multi_head_attention(x, heads, w_o, causal_mask(len(x)))

    print("tokens:", example["tokens"])
    print("x (one row per token):")
    print(x)
    for i, step in enumerate(result["heads"]):
        print(f"\nhead {i}: scores, with the future masked out")
        print(step["scores"])
        print(f"head {i}: weights (each row sums to 1)")
        print(step["weights"])
    print("\noutput (same shape as x):")
    print(result["output"])


if __name__ == "__main__":
    main()
