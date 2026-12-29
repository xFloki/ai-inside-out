# The KV cache

> Module 4, The transformer · lesson 7 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/kv-cache/)

Why the first word of an answer is slow and the rest is fast, and what may be reused from a text already read.

## What is here

| File | What it does |
|---|---|
| `kv_cache.py` | A cache for the trained GPT of "Build a GPT", in NumPy, and what survives an edit of the text |
| `gpt.py` | The same GPT without a cache, to compare with, and its weights |
| `chat.py` | A real chat (SmolLM2-360M), timed with and without its cache; writes `measured.json` |
| `measured.json` | The recorded times. Clock times change on every run, so they are not part of the export |
| `export.py` | Writes the data the page shows to `web/public/data/m04_transformer/l07_kv_cache/` |
| `test_kv_cache.py` | Tests: same logits and text as the plain model, what each edit costs, the memory formula |

## Run it

```bash
uv run python -m lessons.m04_transformer.l07_kv_cache.kv_cache     # demo
uv run python -m lessons.m04_transformer.l07_kv_cache.chat         # time the chat again (downloads SmolLM2-360M, Apache-2.0, 0.7 GB)
uv run python -m lessons.m04_transformer.l07_kv_cache.export       # regenerate the page's data
uv run pytest lessons/m04_transformer/l07_kv_cache           # tests
```

Expected output of the demo:

```text
'I will not see the sea of the sea of the'
tokens read with a cache: 46, without one: 1060

Read before: 'To be, or not to be'. # = same key and value as before, . = different

one letter more
           To be, or not to be,
  block 1  ###################.
  block 2  ###################.
  block 3  ###################.
  block 4  ###################.
  the model has to read 1 of 20 letters

one letter changed
           To me, or not to be
  block 1  ###.###############
  block 2  ###................
  block 3  ###................
  block 4  ###................
  the model has to read 16 of 19 letters

first letter dropped
           o be, or not to be
  block 1  ..................
  block 2  ..................
  block 3  ..................
  block 4  ..................
  the model has to read 18 of 18 letters
```

## How it works

Attention needs three vectors per token: a query, a key and a value. The query is used once, by its own token. The key and the value are used again by every later token. A causal model never looks ahead, so they are final once the token has been read. `attend` therefore appends the new keys and values to the stored ones, and computes a query only for the new tokens. Reading a prompt of `n` tokens and writing `m` costs `n + m - 1` tokens instead of `n + (n + 1) + ... + (n + m - 1)`.

`surviving` reads two texts from scratch and compares every key and value. Adding a letter changes none of the old ones. Changing a letter changes its own in every block, and those of all later letters from block 2 on. In block 1 a key depends only on the letter and its place. Dropping the first letter moves every letter, so nothing is left. That is why `reuse` cuts the cache at the first difference.

The cache of `T` tokens takes `2 × blocks × heads × head size × T × bytes per number`, with one key and one value per head and block. For SmolLM2-360M in 32-bit floats that is 81,920 bytes per token.

## Go deeper

- Reiner Pope and others, _Efficiently Scaling Transformer Inference_ (2022), [arXiv:2211.05102](https://arxiv.org/abs/2211.05102).
- Hugging Face, [_How caching works_](https://huggingface.co/docs/transformers/cache_explanation).
