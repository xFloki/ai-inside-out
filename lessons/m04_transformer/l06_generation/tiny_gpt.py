"""The model the samplers are tried on: the character GPT from the previous lesson.

Samplers work on logits and do not care where the logits come from, so this file is
deliberately small. It loads the trained weights (copied into this lesson's data
folder by ``export.py``) and runs the forward pass in NumPy. The same computation is
explained step by step in ``lessons/m04_transformer/l05_build_a_gpt/inference.py``.
"""

from __future__ import annotations

import json
from collections.abc import Sequence

import numpy as np

from lessons.common.export import export_dir, read_tensors

LESSON = "m04_transformer/l06_generation"


class TinyGPT:
    def __init__(self, params: dict[str, np.ndarray], config: dict, vocab: list[str]) -> None:
        self.p = params
        self.vocab = vocab
        self.n_head = config["n_head"]
        self.n_layer = config["n_layer"]
        self.block_size = config["block_size"]
        self.char_to_id = {ch: i for i, ch in enumerate(vocab)}

    @classmethod
    def load(cls) -> TinyGPT:
        """The weights the lesson page runs: int8 values times one scale per array."""
        folder = export_dir(LESSON)
        info = json.loads((folder / "model.json").read_text(encoding="utf-8"))["data"]
        manifest = json.loads((folder / "weights.tensors.json").read_text(encoding="utf-8"))
        scales = manifest["meta"]["scales"]
        arrays = read_tensors(LESSON, "weights")
        params = {k: a.astype(np.float32) * np.float32(scales[k]) for k, a in arrays.items()}
        return cls(params, info["config"], info["vocab"])

    def encode(self, text: str) -> list[int]:
        return [self.char_to_id[ch] for ch in text]

    def decode(self, ids: Sequence[int]) -> str:
        return "".join(self.vocab[int(i)] for i in ids)

    def logits(self, ids: Sequence[int]) -> np.ndarray:
        """Logits for the token that follows ``ids`` (only the last block_size ids are seen)."""
        p = self.p
        ids = np.asarray(ids[-self.block_size :])
        T = len(ids)
        x = p["wte.weight"][ids] + p["wpe.weight"][:T]  # (T, C)
        for i in range(self.n_layer):
            h = f"blocks.{i}"
            x = x + self._attention(_layer_norm(x, p[f"{h}.ln1.weight"], p[f"{h}.ln1.bias"]), h)
            hidden = _layer_norm(x, p[f"{h}.ln2.weight"], p[f"{h}.ln2.bias"])
            hidden = _gelu(hidden @ p[f"{h}.mlp.fc.weight"].T + p[f"{h}.mlp.fc.bias"])
            x = x + hidden @ p[f"{h}.mlp.proj.weight"].T + p[f"{h}.mlp.proj.bias"]
        last = _layer_norm(x[-1], p["ln_f.weight"], p["ln_f.bias"])
        return last @ p["lm_head.weight"].T  # (V,)

    def _attention(self, x: np.ndarray, h: str) -> np.ndarray:
        p, (T, C) = self.p, x.shape
        d_head = C // self.n_head

        def heads(name: str) -> np.ndarray:  # (T, C) -> (n_head, T, d_head)
            y = x @ p[f"{h}.attn.{name}.weight"].T + p[f"{h}.attn.{name}.bias"]
            return y.reshape(T, self.n_head, d_head).transpose(1, 0, 2)

        q, k, v = heads("query"), heads("key"), heads("value")
        scores = q @ k.transpose(0, 2, 1) / np.sqrt(d_head)
        scores = np.where(np.triu(np.ones((T, T), dtype=bool), k=1), -np.inf, scores)
        weights = np.exp(scores - scores.max(axis=-1, keepdims=True))
        weights = weights / weights.sum(axis=-1, keepdims=True)
        out = (weights @ v).transpose(1, 0, 2).reshape(T, C)
        return out @ p[f"{h}.attn.proj.weight"].T + p[f"{h}.attn.proj.bias"]


def _layer_norm(x: np.ndarray, weight: np.ndarray, bias: np.ndarray) -> np.ndarray:
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mean) / np.sqrt(var + 1e-5) * weight + bias


def _gelu(x: np.ndarray) -> np.ndarray:
    return 0.5 * x * (1.0 + np.tanh(np.sqrt(2.0 / np.pi) * (x + 0.044715 * x**3)))
