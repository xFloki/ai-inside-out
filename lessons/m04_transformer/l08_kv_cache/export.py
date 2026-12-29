"""Export the data that the "The KV cache" page shows.

    uv run python -m lessons.m04_transformer.l08_kv_cache.export

Writes to web/public/data/m04_transformer/l08_kv_cache/. Running it twice gives identical files:
the clock times come from ``measured.json``, which ``chat.py`` recorded once. The first piece runs
the GPT of "Build a GPT" in the browser; ``edits.json`` is what a test compares it with.
"""

from __future__ import annotations

import json

from lessons.common.export import write_json
from lessons.m04_transformer.l08_kv_cache.chat import FILE
from lessons.m04_transformer.l08_kv_cache.gpt import load_gpt
from lessons.m04_transformer.l08_kv_cache.kv_cache import (
    BEFORE,
    EDITS,
    empty_cache,
    generate,
    read,
    reuse,
    surviving,
    tokens_read,
)

LESSON = "m04_transformer/l08_kv_cache"


def build_edits() -> dict:
    """What is left of the cache after each edit, block by block and letter by letter."""
    p, info = load_gpt()
    n_head, vocab = info["config"]["n_head"], info["vocab"]
    before = [vocab.index(ch) for ch in BEFORE]
    edits = []
    for name, text in EDITS.items():
        after = [vocab.index(ch) for ch in text]
        cache = empty_cache(p)
        read(p, before, cache, n_head)
        edits.append(
            {
                "name": name,
                "text": text,
                "same": surviving(p, before, after, n_head).astype(int),  # (n_layer, T)
                "to_read": len(reuse(cache, before, after)),
            }
        )
    return {"before": BEFORE, "edits": edits}


def build_race() -> dict:
    """Which letters go through the network at every call, without and with a cache."""
    p, info = load_gpt()
    vocab = info["vocab"]
    prompt, n_new = "To b", 8
    written = generate(p, [vocab.index(ch) for ch in prompt], n_new, info["config"]["n_head"])
    return {
        "prompt": prompt,
        "written": "".join(vocab[i] for i in written),
        "calls": [
            {
                "length": len(prompt) + i,
                "without_total": tokens_read(len(prompt), i + 1, False),
                "with_total": tokens_read(len(prompt), i + 1, True),
            }
            for i in range(n_new)
        ],
    }


def main() -> None:
    print(f"wrote {write_json(LESSON, 'race', build_race())}")
    print(f"wrote {write_json(LESSON, 'edits', build_edits())}")
    chat = json.loads(FILE.read_text(encoding="utf-8"))
    meta = {"kind": "recorded", "source": chat["model"]}
    print(f"wrote {write_json(LESSON, 'chat', chat, meta=meta)}")


if __name__ == "__main__":
    main()
