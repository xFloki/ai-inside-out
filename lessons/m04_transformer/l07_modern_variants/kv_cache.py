"""A mini GPT with a KV cache, in NumPy, and what the cache costs in memory.

The weights are random: the cache changes how fast the model runs, not what it answers, so an
untrained model shows everything there is to see.

    uv run python -m lessons.m04_transformer.l07_modern_variants.kv_cache
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything


def softmax(x: np.ndarray) -> np.ndarray:
    x = np.exp(x - x.max(axis=-1, keepdims=True))
    return x / x.sum(axis=-1, keepdims=True)


def normalize(x: np.ndarray) -> np.ndarray:
    """RMSNorm without a learned scale."""
    return x / np.sqrt((x**2).mean(axis=-1, keepdims=True) + 1e-6)


# region: attention
class CachedAttention:
    """Causal self-attention that can remember the keys and values of earlier tokens.

    With n_kv_head = n_head this is ordinary multi-head attention. With fewer, several query
    heads share one key head and one value head: grouped-query attention.
    """

    def __init__(self, d_model: int, n_head: int, n_kv_head: int, rng: np.random.Generator):
        self.n_head, self.n_kv_head, self.d_head = n_head, n_kv_head, d_model // n_head
        scale = d_model**-0.5
        self.W_q = rng.normal(0, scale, (d_model, n_head * self.d_head))
        self.W_k = rng.normal(0, scale, (d_model, n_kv_head * self.d_head))
        self.W_v = rng.normal(0, scale, (d_model, n_kv_head * self.d_head))
        self.W_o = rng.normal(0, scale, (n_head * self.d_head, d_model))

    def __call__(self, x: np.ndarray, cache: dict | None = None) -> np.ndarray:
        n_new = len(x)  # x holds only the tokens we have not seen: (n_new, d_model)
        q = (x @ self.W_q).reshape(n_new, self.n_head, self.d_head)
        k = (x @ self.W_k).reshape(n_new, self.n_kv_head, self.d_head)
        v = (x @ self.W_v).reshape(n_new, self.n_kv_head, self.d_head)
        if cache is not None:
            k = cache["k"] = np.concatenate([cache["k"], k]) if "k" in cache else k
            v = cache["v"] = np.concatenate([cache["v"], v]) if "v" in cache else v

        share = self.n_head // self.n_kv_head  # query heads per key head
        k, v = k.repeat(share, axis=1), v.repeat(share, axis=1)  # (n_all, n_head, d_head)
        scores = np.einsum("qhd,khd->hqk", q, k) / np.sqrt(self.d_head)
        n_all = len(k)
        future = np.triu(np.ones((n_new, n_all), dtype=bool), k=n_all - n_new + 1)
        weights = softmax(np.where(future, -np.inf, scores))  # (n_head, n_new, n_all)
        mixed = np.einsum("hqk,khd->qhd", weights, v).reshape(n_new, -1)
        return mixed @ self.W_o


# endregion


class MiniGPT:
    def __init__(
        self,
        *,
        vocab: int = 64,
        d_model: int = 128,
        n_layer: int = 4,
        n_head: int = 8,
        n_kv_head: int = 8,
        max_len: int = 512,
        rng: np.random.Generator,
    ):
        self.n_layer = n_layer
        self.embed = rng.normal(0, 1, (vocab, d_model))
        self.positions = rng.normal(0, 1, (max_len, d_model))
        self.attention = [CachedAttention(d_model, n_head, n_kv_head, rng) for _ in range(n_layer)]
        scale = d_model**-0.5
        self.up = [rng.normal(0, scale, (d_model, 4 * d_model)) for _ in range(n_layer)]
        self.down = [rng.normal(0, scale / 2, (4 * d_model, d_model)) for _ in range(n_layer)]
        self.unembed = rng.normal(0, 1, (d_model, vocab))

    def __call__(self, tokens: list[int], caches: list[dict] | None = None) -> np.ndarray:
        """Logits for the given tokens. With caches, pass only the new tokens."""
        start = len(caches[0]["k"]) if caches and caches[0] else 0
        x = self.embed[tokens] + self.positions[start : start + len(tokens)]
        for i in range(self.n_layer):
            x = x + self.attention[i](normalize(x), caches[i] if caches else None)
            x = x + np.maximum(normalize(x) @ self.up[i], 0) @ self.down[i]
        return normalize(x) @ self.unembed  # (n_new, vocab)


# region: generate
def generate(model: MiniGPT, prompt: list[int], n_new: int, use_cache: bool) -> list[int]:
    """Greedy generation. The two branches return the same tokens."""
    tokens = list(prompt)
    caches = [{} for _ in range(model.n_layer)] if use_cache else None
    unseen = tokens  # the first call reads the whole prompt
    for _ in range(n_new):
        logits = model(unseen, caches) if use_cache else model(tokens)
        tokens.append(int(logits[-1].argmax()))
        unseen = tokens[-1:]  # with a cache, one token per call is enough
    return tokens


# endregion


def rows_computed(n_prompt: int, n_new: int, use_cache: bool) -> int:
    """How many token positions go through the network in total."""
    if use_cache:
        return n_prompt + (n_new - 1)
    return sum(n_prompt + i for i in range(n_new))


# region: budget
def numbers_per_token(design: str, *, n_head: int, d_head: int, latent: int, rope: int) -> int:
    """Numbers one layer keeps in its cache for each token of the context."""
    return {
        "multi-head": 2 * n_head * d_head,  # one key and one value per head
        "grouped-query": 2 * (n_head // 8) * d_head,  # eight query heads share a pair
        "multi-query": 2 * d_head,  # all the heads share one pair
        "latent": latent + rope,  # a short vector that keys and values are rebuilt from
    }[design]


def cache_gigabytes(per_token: int, n_layer: int, n_tokens: int, bytes_each: int = 2) -> float:
    return per_token * n_layer * n_tokens * bytes_each / 1e9


# endregion

# The shape of DeepSeek-V3, from sections 2 and 4 of its report (arXiv 2412.19437): the real model
# uses the "latent" design; the others are what the same shape would need.
DEEPSEEK_V3 = {"n_layer": 61, "n_head": 128, "d_head": 128, "latent": 512, "rope": 64}
DESIGNS = ("multi-head", "grouped-query", "multi-query", "latent")


def main() -> None:
    rng = seed_everything(0)
    model = MiniGPT(rng=rng)
    prompt = [5, 17, 42, 8]
    slow = generate(model, prompt, 60, use_cache=False)
    fast = generate(model, prompt, 60, use_cache=True)
    print("the first 12 tokens:", fast[4:16])
    print("same tokens with and without the cache:", slow == fast)
    print("positions computed without cache:", rows_computed(4, 60, False))
    print("positions computed with cache:   ", rows_computed(4, 60, True))
    shape = {k: v for k, v in DEEPSEEK_V3.items() if k != "n_layer"}
    print("\ncache of a DeepSeek-V3-sized model at 128,000 tokens:")
    for design in DESIGNS:
        per_token = numbers_per_token(design, **shape)
        size = cache_gigabytes(per_token, DEEPSEEK_V3["n_layer"], 128_000)
        print(f"  {design:14s} {per_token:6d} numbers per token and layer  {size:7.1f} GB")


if __name__ == "__main__":
    main()
