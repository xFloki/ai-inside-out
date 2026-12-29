# Modern variants

> Module 4, Transformers · lesson 8 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/modern-variants/)

The [KV cache](../l07_kv_cache/) saves work and costs memory. This lesson shows how large models
make that memory, or the work around it, smaller: grouped-query and latent attention, a mixture of
experts, tiled (flash) attention and linear attention, each in a few lines of NumPy.

## What is here

| File                      | What it does                                                                           |
| ------------------------- | -------------------------------------------------------------------------------------- |
| `grouped_query.py`        | A mini GPT with grouped-query attention, and the memory each design needs. Start here. |
| `variants.py`             | Mixture of experts, tiled attention and linear attention.                              |
| `with_transformers.py`    | Grouped-query attention in Hugging Face Transformers, on a tiny random model.          |
| `export.py`               | Writes `budget.json` and `experts.json`, the data of the page.                         |
| `test_modern_variants.py` | Cached and plain models agree, tiled attention is exact, idle experts do no work.      |

## Run it

From the repository root:

```bash
uv run python -m lessons.m04_transformer.l08_modern_variants.grouped_query   # shared keys, and four cache sizes
uv run python -m lessons.m04_transformer.l08_modern_variants.variants   # the other three
uv run python -m lessons.m04_transformer.l08_modern_variants.with_transformers   # the same with a library
uv run python -m lessons.m04_transformer.l08_modern_variants.export   # regenerate the page's data
uv run pytest lessons/m04_transformer/l08_modern_variants   # tests
```

Each command takes a few seconds. Nothing is downloaded.

Expected output of `grouped_query`:

```text
8 query heads, 8 key heads:  4096 numbers in the cache, right: True
8 query heads, 2 key heads:  1024 numbers in the cache, right: True
8 query heads, 1 key heads:   512 numbers in the cache, right: True

cache of a model shaped like DeepSeek-V3, at 128,000 tokens:
  multi-head     32768 per token and layer  511.7 GB, as large as the weights at     335,693 tokens
  grouped-query   4096 per token and layer   64.0 GB, as large as the weights at   2,685,547 tokens
  multi-query      256 per token and layer    4.0 GB, as large as the weights at  42,968,750 tokens
  latent           576 per token and layer    9.0 GB, as large as the weights at  19,097,222 tokens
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

The cache costs `2 · n_kv_head · d_head` numbers per token and layer. Queries are never stored, so
`GroupedQueryAttention` keeps all its query heads and lets several of them share one key head and
one value head. "right" in the output means that the model writes the same tokens with and without
its cache.

Latent attention stores one short vector per token, from which keys and values can be made. The
sizes above use the shape in the DeepSeek-V3 report: 61 layers, 128 heads of 128, a latent of 512
plus 64 numbers for the position, at 2 bytes per number, and 671 billion weights. Only the "latent"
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
