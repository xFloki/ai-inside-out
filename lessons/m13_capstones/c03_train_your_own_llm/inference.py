"""The trained model in NumPy: the version the browser repeats.

PyTorch trained the weights; this file only reads them. It writes one token at a time and keeps
the keys and values of the tokens it has already seen (a KV cache), so each new token costs one
pass over one position. The page runs the same steps in TypeScript, on the same int8 weights.
"""

from __future__ import annotations

import numpy as np

Params = dict[str, np.ndarray]


# region: quantize
def quantize(array: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Round a table to whole numbers from -127 to 127, with one scale per row."""
    rows = array.reshape(len(array), -1) if array.ndim == 2 else array.reshape(1, -1)
    scale = np.maximum(np.abs(rows).max(axis=1), 1e-12) / 127
    return np.rint(rows / scale[:, None]).astype(np.int8).reshape(array.shape), scale


# endregion


def dequantize(ints: np.ndarray, scale: np.ndarray) -> np.ndarray:
    return (ints * scale[:, None] if ints.ndim == 2 else ints * scale[0]).astype(np.float32)


def layer_norm(x: np.ndarray, params: Params, name: str) -> np.ndarray:
    centered = x - x.mean()
    x = centered / np.sqrt(np.mean(centered**2) + 1e-5)
    return x * params[f"{name}.weight"] + params[f"{name}.bias"]


def linear(x: np.ndarray, params: Params, name: str) -> np.ndarray:
    return params[f"{name}.weight"] @ x + params[f"{name}.bias"]


def gelu(x: np.ndarray) -> np.ndarray:
    return 0.5 * x * (1 + np.tanh(np.sqrt(2 / np.pi) * (x + 0.044715 * x**3)))


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


class Session:
    """One text being read and written, token by token."""

    def __init__(self, params: Params, n_head: int) -> None:
        self.params = params
        self.n_head = n_head
        self.n_layer = sum(name.endswith("ln1.weight") for name in params)
        self.block_size = len(params["wpe.weight"])
        self.keys: list[list[np.ndarray]] = [[] for _ in range(self.n_layer)]
        self.values: list[list[np.ndarray]] = [[] for _ in range(self.n_layer)]

    # region: step
    def step(self, token: int) -> np.ndarray:
        """Read one token and return the logits of the next one: ``(vocab_size,)``."""
        p, heads = self.params, self.n_head
        position = len(self.keys[0])
        x = p["wte.weight"][token] + p["wpe.weight"][position]  # (d_model,)
        for layer in range(self.n_layer):
            name = f"blocks.{layer}"
            q, k, v = np.split(linear(layer_norm(x, p, f"{name}.ln1"), p, f"{name}.attn.qkv"), 3)
            self.keys[layer].append(k.reshape(heads, -1))
            self.values[layer].append(v.reshape(heads, -1))
            K = np.stack(self.keys[layer], axis=1)  # (heads, tokens so far, d_head)
            V = np.stack(self.values[layer], axis=1)
            scores = np.einsum("hd,htd->ht", q.reshape(heads, -1), K) / np.sqrt(K.shape[-1])
            mixed = np.einsum("ht,htd->hd", softmax(scores), V).reshape(-1)
            x = x + linear(mixed, p, f"{name}.attn.proj")
            hidden = gelu(linear(layer_norm(x, p, f"{name}.ln2"), p, f"{name}.fc"))
            x = x + linear(hidden, p, f"{name}.proj")
        return p["wte.weight"] @ layer_norm(x, p, "ln_f")

    # endregion


# region: sample
def sample(logits: np.ndarray, temperature: float, top_p: float, u: float) -> int:
    """Pick a token. ``u`` is a random number from 0 to 1; temperature 0 takes the best one."""
    if temperature == 0:
        return int(np.argmax(logits))
    probs = softmax(logits / temperature)
    order = np.argsort(-probs, kind="stable")
    total = np.cumsum(probs[order])
    keep = int(np.searchsorted(total, top_p)) + 1  # the smallest group that reaches top_p
    kept = probs[order[:keep]]
    return int(order[min(np.searchsorted(np.cumsum(kept), u * kept.sum()), len(kept) - 1)])


# endregion


def write(
    params: Params,
    n_head: int,
    prompt: list[int],
    max_new_tokens: int,
    *,
    temperature: float = 0.8,
    top_p: float = 0.95,
    rng: np.random.Generator | None = None,
) -> list[int]:
    """Continue ``prompt`` until the model ends the story or the context is full."""
    session = Session(params, n_head)
    for token in prompt[:-1]:
        session.step(token)
    written, token = [], prompt[-1]
    room = min(max_new_tokens, session.block_size - len(prompt))
    for _ in range(room):
        logits = session.step(token)
        token = sample(logits, temperature, top_p, rng.random() if rng else 0.0)
        if token == 0:
            break
        written.append(token)
    return written
