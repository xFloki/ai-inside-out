"""The trained character GPT without a cache: what the cached version is compared with.

The same forward pass, explained step by step, is in
``lessons/m04_transformer/l05_build_a_gpt/inference.py``. The weights are the ones that lesson
exports for the site.
"""

from __future__ import annotations

import json
import os

import numpy as np

from lessons.common.export import export_dir, read_tensors

SOURCE_LESSON = "m04_transformer/l05_build_a_gpt"
Params = dict[str, np.ndarray]


def load_gpt() -> tuple[Params, dict]:
    """The committed weights, also when ``AIO_DATA_DIR`` sends this lesson's exports elsewhere."""
    elsewhere = os.environ.pop("AIO_DATA_DIR", None)
    try:
        folder = export_dir(SOURCE_LESSON)
        info = json.loads((folder / "model.json").read_text(encoding="utf-8"))["data"]
        name = info["checkpoints"][-1]["name"]
        manifest = json.loads((folder / f"{name}.tensors.json").read_text(encoding="utf-8"))
        scales, arrays = manifest["meta"]["scales"], read_tensors(SOURCE_LESSON, name)
    finally:
        if elsewhere is not None:
            os.environ["AIO_DATA_DIR"] = elsewhere
    # The site stores int8 numbers and one scale per array.
    return {k: a.astype(np.float32) * np.float32(scales[k]) for k, a in arrays.items()}, info


def linear(x: np.ndarray, p: Params, name: str) -> np.ndarray:
    return x @ p[f"{name}.weight"].T + p[f"{name}.bias"]


def layer_norm(x: np.ndarray, p: Params, name: str) -> np.ndarray:
    centered = x - x.mean(axis=-1, keepdims=True)
    scale = np.sqrt(x.var(axis=-1, keepdims=True) + 1e-5)
    return centered / scale * p[f"{name}.weight"] + p[f"{name}.bias"]


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def mlp(x: np.ndarray, p: Params, name: str) -> np.ndarray:
    x = linear(x, p, f"{name}.fc")
    gelu = 0.5 * x * (1.0 + np.tanh(np.sqrt(2.0 / np.pi) * (x + 0.044715 * x**3)))
    return linear(gelu, p, f"{name}.proj")


def unembed(x: np.ndarray, p: Params) -> np.ndarray:
    return layer_norm(x, p, "ln_f") @ p["lm_head.weight"].T


def split_heads(a: np.ndarray, n_head: int) -> np.ndarray:  # (T, C) -> (n_head, T, C / n_head)
    return a.reshape(len(a), n_head, -1).transpose(1, 0, 2)


def forward(p: Params, ids: list[int], n_head: int) -> np.ndarray:
    """Read the whole text at once, keeping nothing. Logits at every position: (T, V)."""
    T = len(ids)
    x = p["wte.weight"][ids] + p["wpe.weight"][:T]
    future = np.triu(np.ones((T, T), dtype=bool), k=1)
    for i in range(sum(name.endswith(".ln1.weight") for name in p)):
        h = f"blocks.{i}"
        normed = layer_norm(x, p, f"{h}.ln1")
        q, k, v = (
            split_heads(linear(normed, p, f"{h}.attn.{name}"), n_head)
            for name in ("query", "key", "value")
        )
        scores = q @ k.transpose(0, 2, 1) / np.sqrt(k.shape[-1])
        mixed = softmax(np.where(future, -np.inf, scores)) @ v
        x = x + linear(mixed.transpose(1, 0, 2).reshape(T, -1), p, f"{h}.attn.proj")
        x = x + mlp(layer_norm(x, p, f"{h}.ln2"), p, f"{h}.mlp")
    return unembed(x, p)


def generate_without_cache(p: Params, prompt: list[int], n_new: int, n_head: int) -> list[int]:
    """Greedy generation that reads the whole text again for every token."""
    ids = list(prompt)
    for _ in range(n_new):
        ids.append(int(forward(p, ids, n_head)[-1].argmax()))
    return ids[len(prompt) :]
