"""A KV cache for the trained character GPT, and which parts of it survive an edit.

The weights are the ones you met in "Build a GPT". Nothing is trained here: a cache changes
how much work the model does, not what it answers.

    uv run python -m lessons.m04_transformer.l08_kv_cache.kv_cache

Shape comments: ``T`` tokens read so far, ``N`` new tokens, ``C = d_model``.
"""

from __future__ import annotations

import numpy as np

from lessons.m04_transformer.l08_kv_cache.gpt import (
    Params,
    layer_norm,
    linear,
    load_gpt,
    mlp,
    softmax,
    split_heads,
    unembed,
)

Cache = list[dict[str, np.ndarray]]  # one entry per block, with its keys and its values


def empty_cache(p: Params) -> Cache:
    C = p["wte.weight"].shape[1]
    n_layer = sum(1 for name in p if name.endswith(".ln1.weight"))
    nothing = np.zeros((0, C), dtype=np.float32)
    return [{"k": nothing, "v": nothing} for _ in range(n_layer)]


# region: attention
def attend(x, stored, p: Params, name: str, n_head: int):
    """Attention for the new tokens only.

    x: (N, C), the N new tokens. stored: k and v of the T old ones.
    """
    q = linear(x, p, f"{name}.query")  # (N, C)
    k = linear(x, p, f"{name}.key")
    v = linear(x, p, f"{name}.value")

    k = stored["k"] = np.concatenate([stored["k"], k])  # (T + N, C)
    v = stored["v"] = np.concatenate([stored["v"], v])

    q, k, v = (split_heads(a, n_head) for a in (q, k, v))
    scores = q @ k.transpose(0, 2, 1) / np.sqrt(k.shape[-1])
    future = is_future(*scores.shape[1:])  # (N, T + N)
    weights = softmax(np.where(future, -np.inf, scores))
    mixed = (weights @ v).transpose(1, 0, 2).reshape(x.shape)
    return linear(mixed, p, f"{name}.proj")


# endregion


def is_future(n_new: int, n_all: int) -> np.ndarray:
    """True where a new token would look at a token that comes after it."""
    return np.triu(np.ones((n_new, n_all), dtype=bool), k=n_all - n_new + 1)


def read(p: Params, new_ids: list[int], cache: Cache, n_head: int) -> np.ndarray:
    """Read tokens the cache has not seen, and add them to it. Logits after the last: (V,)."""
    start = len(cache[0]["k"])  # the first new token continues where the cache ends
    x = p["wte.weight"][new_ids] + p["wpe.weight"][start : start + len(new_ids)]  # (N, C)
    for i, stored in enumerate(cache):
        h = f"blocks.{i}"
        x = x + attend(layer_norm(x, p, f"{h}.ln1"), stored, p, f"{h}.attn", n_head)
        x = x + mlp(layer_norm(x, p, f"{h}.ln2"), p, f"{h}.mlp")
    return unembed(x[-1:], p)[0]


# region: generate
def generate(p: Params, prompt: list, n_new: int, n_head: int):
    """Greedy generation. Every token is read at most once."""
    cache, written = empty_cache(p), []
    # The slow call reads the whole prompt.
    logits = read(p, prompt, cache, n_head)
    while True:
        written.append(int(logits.argmax()))
        if len(written) == n_new:
            return written
        # The fast calls read one token each.
        logits = read(p, written[-1:], cache, n_head)


# endregion


# region: reuse
def reuse(cache: Cache, old: list, new: list):
    """Cut the cache at the first difference.

    Returns the tokens of new still to be read.
    """
    # Always read the last token: its output
    # is what predicts the next one.
    limit = min(len(old), len(new) - 1)
    same = 0
    while same < limit and old[same] == new[same]:
        same += 1
    for stored in cache:
        stored["k"] = stored["k"][:same]
        stored["v"] = stored["v"][:same]
    return new[same:]


# endregion


def tokens_read(n_prompt: int, n_new: int, cached: bool) -> int:
    """How many tokens go through the network to write ``n_new`` of them."""
    if cached:
        return n_prompt + (n_new - 1)
    return sum(n_prompt + i for i in range(n_new))


def surviving(p: Params, before: list[int], after: list[int], n_head: int) -> np.ndarray:
    """Per block and position of ``after``: are its key and value what they were in ``before``?"""
    old, new = empty_cache(p), empty_cache(p)
    read(p, before, old, n_head)
    read(p, after, new, n_head)
    result = np.zeros((len(new), len(after)), dtype=bool)
    shared = min(len(before), len(after))
    for i, (a, b) in enumerate(zip(old, new)):
        same_k = np.isclose(a["k"][:shared], b["k"][:shared], atol=1e-4).all(axis=1)
        same_v = np.isclose(a["v"][:shared], b["v"][:shared], atol=1e-4).all(axis=1)
        result[i, :shared] = same_k & same_v
    return result


# region: memory
def cache_bytes(n_tokens: int, *, n_layer: int, n_kv_head: int, d_head: int, size: int) -> int:
    """A key and a value per head, in every block, for every token. ``size``: bytes per number."""
    return 2 * n_layer * n_kv_head * d_head * size * n_tokens


# endregion

BEFORE = "To be, or not to be"
EDITS = {
    "one letter more": "To be, or not to be,",
    "one letter changed": "To me, or not to be",
    "first letter dropped": "o be, or not to be",
}


def main() -> None:
    p, info = load_gpt()
    n_head, vocab = info["config"]["n_head"], info["vocab"]
    encode = lambda text: [vocab.index(ch) for ch in text]  # noqa: E731

    prompt = encode("ROMEO:\n")
    written = generate(p, prompt, 40, n_head)
    print(repr("".join(vocab[i] for i in written)))
    with_it, without = (tokens_read(len(prompt), 40, cached) for cached in (True, False))
    print(f"tokens read with a cache: {with_it}, without one: {without}\n")

    print(f"Read before: {BEFORE!r}. # = same key and value as before, . = different")
    for name, after in EDITS.items():
        same = surviving(p, encode(BEFORE), encode(after), n_head)
        print(f"\n{name}\n           {after}")
        for i, row in enumerate(same, start=1):
            print(f"  block {i}  {''.join('#' if s else '.' for s in row)}")
        cache = empty_cache(p)
        read(p, encode(BEFORE), cache, n_head)
        unread = reuse(cache, encode(BEFORE), encode(after))
        print(f"  the model has to read {len(unread)} of {len(after)} letters")


if __name__ == "__main__":
    main()
