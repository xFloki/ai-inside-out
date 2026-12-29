# Self-attention

> Module 4, The transformer · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/self-attention/)

You compute a two-head attention layer on four tokens by hand, see why a model that predicts the
next token hides the future, and what several heads add over one.

![Self-attention on four tokens, one matrix at a time: queries times keys give scores, the mask hides the future, softmax gives weights, values are blended, two heads are combined](../../../web/public/media/m04_transformer/l02_self_attention/self-attention-steps.gif)

## What is here

| File                     | What it does                                                                                                         |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| `self_attention.py`      | One head (`self_attention`), the causal mask, several heads in a loop, the batched version libraries use, an example |
| `with_pytorch.py`        | The same head in one call to `torch.nn.functional.scaled_dot_product_attention` |
| `gpt2_heads.py`          | The 12 heads of GPT-2 small's layer 4 on one sentence                                                                |
| `export.py`              | Writes the data the page shows to `web/public/data/m04_transformer/l02_self_attention/`                              |
| `test_self_attention.py` | Hand-computed scores, masking, loop against batched, agreement with `torch.nn.MultiheadAttention`                    |

## Run it

```bash
uv run python -m lessons.m04_transformer.l02_self_attention.self_attention   # demo
uv run python -m lessons.m04_transformer.l02_self_attention.export           # regenerate the page's data
uv run pytest lessons/m04_transformer/l02_self_attention                     # tests
```

The export downloads GPT-2 small (`openai-community/gpt2`, MIT license, about 550 MB) the first time. The demo
and the tests need no download.

Expected output of the demo (first head only):

```text
tokens: ['the', 'cat', 'sat', 'down']
x (one row per token):
[[ 0.5  0.   1.  -0.5]
 [ 1.   0.5 -0.5  0.5]
 [ 0.   0.  -1.   0. ]
 [-1.  -1.  -1.   1. ]]

head 0: scores, with the future masked out
[[ 1.94  -inf  -inf  -inf]
 [-0.88  1.24  -inf  -inf]
 [-1.41 -0.35  0.71  -inf]
 [-2.12  1.41  1.41  2.83]]
head 0: weights (each row sums to 1)
[[1.   0.   0.   0.  ]
 [0.11 0.89 0.   0.  ]
 [0.08 0.24 0.68 0.  ]
 [0.   0.16 0.16 0.67]]
```

## How it works

Self-attention is attention where queries, keys and values all come from the same sequence.
Three learned matrices turn the token matrix `X` (one row per token) into `Q = X W_Q`,
`K = X W_K` and `V = X W_V`. Then:

$$
\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{Q K^\top}{\sqrt{d_k}} + M\right) V
$$

`Q Kᵀ` holds one score per pair of tokens. The mask `M` is 0 where looking is allowed and −∞
where it is not; a decoder such as GPT uses a causal mask so that token `i` only sees tokens
`0..i`. The softmax turns each row of scores into weights that sum to 1, and multiplying by `V`
gives each token its own blend of values.

One head can only express one pattern of "who looks at whom". **Multi-head attention** runs
several smaller heads in parallel (`d_head = d_model / n_head`, which is $d_k$ in the formula), concatenates their outputs and
mixes them with one more matrix, `W_O`. `multi_head_attention` writes this as a loop over heads;
`multi_head_attention_batched` is the same computation with one reshape and no loop, which is how
PyTorch and every other library does it. A test checks that both agree with
`torch.nn.MultiheadAttention`.

The small example (4 tokens, `d_model = 4`, 2 heads) uses random numbers from a coarse grid, so
every step can be verified by hand. Its weights are not trained and its patterns mean nothing; it
is labeled illustrative on the page. The GPT-2 heads are real.

## Go deeper

- Vaswani et al., _Attention Is All You Need_ (2017), [arXiv:1706.03762](https://arxiv.org/abs/1706.03762). Sections 3.2.1 and 3.2.2 define the computation and the heads.
- Michel, Levy and Neubig, _Are Sixteen Heads Really Better than One?_ (2019),
  [arXiv:1905.10650](https://arxiv.org/abs/1905.10650). Many heads can be removed after training
  with little loss.
