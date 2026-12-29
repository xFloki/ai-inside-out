# Modern variants

> Module 4, Transformers · lesson 7 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/modern-variants/)

What changed between the first GPTs and the models of 2026, each part in a few lines of NumPy: a KV
cache, grouped-query and latent attention, a mixture of experts, tiled (flash) attention and
linear attention.

## What is here

| File | What it does |
| --- | --- |
| `kv_cache.py` | A mini GPT with a KV cache and grouped-query attention, and the memory a cache needs. Start here. |
| `variants.py` | Mixture of experts, tiled attention and linear attention. |
| `with_transformers.py` | The same cache in Hugging Face Transformers, on a tiny random model. |
| `measure.py` | Times one token with and without the cache and records `measured.json`. |
| `export.py` | Writes `race.json`, `budget.json` and `measured.json`, the data of the page. |
| `test_modern_variants.py` | Cached and plain models agree, tiled attention is exact, idle experts do no work. |

## Run it

From the repository root:

```bash
uv run python -m lessons.m04_transformer.l07_modern_variants.kv_cache   # the cache, and its size
uv run python -m lessons.m04_transformer.l07_modern_variants.variants   # the other three
uv run python -m lessons.m04_transformer.l07_modern_variants.with_transformers   # the same with a library
uv run python -m lessons.m04_transformer.l07_modern_variants.measure   # time it on your machine
uv run python -m lessons.m04_transformer.l07_modern_variants.export   # regenerate the page's data
uv run pytest lessons/m04_transformer/l07_modern_variants   # tests
```

Each command takes a few seconds, `measure` about a minute. Nothing is downloaded.

Expected output of `kv_cache`:

```text
the first 12 tokens: [63, 52, 55, 52, 0, 3, 45, 38, 55, 52, 0, 38]
same tokens with and without the cache: True
positions computed without cache: 2010
positions computed with cache:    63

cache of a DeepSeek-V3-sized model at 128,000 tokens:
  multi-head      32768 numbers per token and layer    511.7 GB
  grouped-query    4096 numbers per token and layer     64.0 GB
  multi-query       256 numbers per token and layer      4.0 GB
  latent            576 numbers per token and layer      9.0 GB
```

And of `variants`:

```text
tiled attention gives the textbook result: True
linear attention does not: mean difference 0.15
token 0 goes to experts [7, 6] of 8
token 1 goes to experts [1, 5] of 8
token 2 goes to experts [0, 5] of 8
token 3 goes to experts [0, 6] of 8
token 4 goes to experts [1, 2] of 8
```

## How it works

A causal mask means that a token never sees what comes after it, so its key and its value are
final once it has been read. `CachedAttention` keeps them and lets only new tokens through the
network. Over 60 generated tokens that is 63 positions of work instead of 2,010, with the same
result. At a length of 512 tokens the recorded run took 465 ms per token without the cache and
2.9 ms with it (NumPy on a cloud CPU; clock times differ on every machine, so the page shows the
recorded file).

The cache costs `2 · n_kv_head · d_head` numbers per token and layer. Sharing key heads makes
`n_kv_head` smaller. Latent attention stores one short vector per token and rebuilds keys and
values from it. The sizes above use the shape in the DeepSeek-V3 report: 61 layers, 128 heads of
128, a latent of 512 plus 64 numbers for the position, at 2 bytes per number. Only the "latent"
row is the real model.

`MixtureOfExperts` sends each token to its two best-scoring experts. `tiled_attention` returns
exactly what textbook attention returns, and holds one tile of the score table at a time.
`linear_attention` replaces the softmax by a positive function, so the past fits in two running
sums, and the result is a different one.

## Go deeper

- Joshua Ainslie and others, _GQA_ (2023), [arXiv:2305.13245](https://arxiv.org/abs/2305.13245).
- Tri Dao and others, _FlashAttention_ (2022), [arXiv:2205.14135](https://arxiv.org/abs/2205.14135).
- DeepSeek-AI, _DeepSeek-V2_ (2024), [arXiv:2405.04434](https://arxiv.org/abs/2405.04434), and
  _DeepSeek-V3 Technical Report_ (2024), [arXiv:2412.19437](https://arxiv.org/abs/2412.19437).
- Sebastian Raschka, [_The Big LLM Architecture Comparison_](https://magazine.sebastianraschka.com/p/the-big-llm-architecture-comparison).
