"""Three ways to tell a transformer where each token is: sinusoidal, learned and rotary (RoPE).

Attention on its own treats a sentence as a bag of tokens: shuffle the input
and the output is shuffled the same way, nothing else changes. Every
transformer therefore adds position information somewhere. This file
implements the three schemes you will meet most often.

Run the demo from the repository root:

    uv run python -m lessons.m04_transformer.l03_position.position
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import make_rng


# region: frequencies
def frequencies(d: int, base: float = 10000.0) -> np.ndarray:
    """One rotation speed per pair of dimensions, from fast (1 radian per position) to very slow."""
    pair = np.arange(d // 2)  # (d/2,) pair index 0, 1, 2, ...
    return 1.0 / base ** (2 * pair / d)  # (d/2,) radians per position


# endregion


# region: sinusoidal
def sinusoidal_encoding(n_positions: int, d_model: int, base: float = 10000.0) -> np.ndarray:
    """The fixed encoding of the original transformer: one row per position, added to the embeddings.

    Each pair of columns is a clock hand: (sin, cos) of an angle that grows with the position.
    """
    position = np.arange(n_positions)[:, None]  # (n_positions, 1)
    angle = position * frequencies(d_model, base)  # (n_positions, d_model/2)
    encoding = np.zeros((n_positions, d_model))
    encoding[:, 0::2] = np.sin(angle)  # even columns
    encoding[:, 1::2] = np.cos(angle)  # odd columns
    return encoding


# endregion


# region: learned
def learned_positions(n_positions: int, d_model: int, rng: np.random.Generator) -> np.ndarray:
    """A learned encoding is just a table with one row per position, also added to the embeddings.

    It starts as small random numbers and is trained with the rest of the model (GPT-2 and BERT
    do this). The table has a fixed number of rows: the model cannot read past ``n_positions``.
    """
    return rng.normal(scale=0.02, size=(n_positions, d_model))


def add_positions(token_embeddings: np.ndarray, table: np.ndarray) -> np.ndarray:
    """Sinusoidal and learned encodings are used the same way: add row i to token i."""
    n_tokens = token_embeddings.shape[0]
    return token_embeddings + table[:n_tokens]  # (T, d_model)


# endregion


# region: rope
def rope(x: np.ndarray, positions: np.ndarray, base: float = 10000.0) -> np.ndarray:
    """Rotary position embedding: rotate each pair of dimensions by an angle set by the position.

    x          (T, d_head)  queries or keys, never values
    positions  (T,)         the position of each row

    Nothing is added. Pair i of the token at position p is turned by p * frequencies[i] radians.
    """
    angle = positions[:, None] * frequencies(x.shape[-1], base)  # (T, d_head/2)
    cos, sin = np.cos(angle), np.sin(angle)
    x_even, x_odd = x[:, 0::2], x[:, 1::2]  # the two coordinates of every pair
    rotated = np.empty_like(x, dtype=float)
    rotated[:, 0::2] = x_even * cos - x_odd * sin  # a plain 2D rotation, pair by pair
    rotated[:, 1::2] = x_even * sin + x_odd * cos
    return rotated


# endregion


def rope_complex(x: np.ndarray, positions: np.ndarray, base: float = 10000.0) -> np.ndarray:
    """The same rotation written with complex numbers, as most libraries do it."""
    pairs = x[:, 0::2] + 1j * x[:, 1::2]  # (T, d_head/2) each pair as one complex number
    turn = np.exp(1j * positions[:, None] * frequencies(x.shape[-1], base))  # unit complex numbers
    turned = pairs * turn  # multiplying by e^{iθ} rotates by θ
    out = np.empty_like(x, dtype=float)
    out[:, 0::2], out[:, 1::2] = turned.real, turned.imag
    return out


def demo_bag_of_tokens(rng: np.random.Generator) -> tuple[float, float]:
    """How much does a token's attention output change when the other tokens are shuffled?

    Returns the largest change without positions (exactly 0) and with sinusoidal positions.
    """
    n_tokens, d = 5, 8
    x = rng.normal(size=(n_tokens, d))
    w_q, w_k, w_v = (rng.normal(size=(d, d)) for _ in range(3))

    def attend(tokens: np.ndarray) -> np.ndarray:
        scores = (tokens @ w_q) @ (tokens @ w_k).T / np.sqrt(d)
        weights = np.exp(scores - scores.max(axis=-1, keepdims=True))
        weights = weights / weights.sum(axis=-1, keepdims=True)
        return weights @ (tokens @ w_v)

    order = np.array([0, 4, 2, 1, 3])  # token 0 stays first, the others swap places
    table = sinusoidal_encoding(n_tokens, d)
    without = np.abs(attend(x)[0] - attend(x[order])[0]).max()
    with_positions = np.abs(attend(x + table)[0] - attend(x[order] + table)[0]).max()
    return float(without), float(with_positions)


def main() -> None:
    np.set_printoptions(precision=3, suppress=True)
    rng = make_rng(0)

    without, with_positions = demo_bag_of_tokens(rng)
    print("Shuffle the other tokens. How much does the first token's output change?")
    print(f"  without positions:    {without:.6f}")
    print(f"  with sinusoidal ones: {with_positions:.6f}")

    print("\nSinusoidal encoding, positions 0 to 3, d_model = 8:")
    print(sinusoidal_encoding(4, 8))

    q, k = rng.normal(size=(1, 8)), rng.normal(size=(1, 8))
    print("\nRoPE: the score between a query and a key depends only on how far apart they are.")
    for m, n in [(3, 1), (10, 8), (100, 98), (10, 5)]:
        score = (rope(q, np.array([m])) @ rope(k, np.array([n])).T).item()
        print(f"  query at {m:>3}, key at {n:>3} (offset {m - n}): score {score:.4f}")


if __name__ == "__main__":
    main()
