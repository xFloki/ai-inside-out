# Attention, intuitively

> Module 4, The transformer · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/attention-intuition/)

You see where 144 attention heads of GPT-2 look in real sentences, and compute the idea behind
them by hand: each token asks a question (query), matches it against labels (keys) and takes home
a blend of answers (values).

![A tour of six attention heads of GPT-2: a line runs from the token that asks to the token it looks at, from "it" to "animal", from "to" to "Mary"](../../../web/public/media/m04_transformer/l01_attention_intuition/attention-explorer.gif)

## What is here

| File                  | What it does                                                                                   |
| --------------------- | ---------------------------------------------------------------------------------------------- |
| `attention.py`        | Attention from scratch in NumPy: `softmax`, a hard best-match lookup, the soft lookup, a toy   |
| `gpt2_traces.py`      | Runs GPT-2 small on five sentences and returns the attention weights of its 144 heads          |
| `export.py`           | Writes the data the page shows to `web/public/data/m04_transformer/l01_attention_intuition/`   |
| `test_attention.py`   | Hand-computed values, the best-match limit, agreement with PyTorch                             |
| `test_gpt2_traces.py` | Checks the exported GPT-2 data: rows sum to 1, nothing looks ahead, presets show what they say |

## Run it

```bash
uv run python -m lessons.m04_transformer.l01_attention_intuition.attention   # demo
uv run python -m lessons.m04_transformer.l01_attention_intuition.export      # regenerate the page's data
uv run pytest lessons/m04_transformer/l01_attention_intuition                # tests
```

The export downloads GPT-2 small from Hugging Face (`openai-community/gpt2`, MIT license, about 550 MB) the
first time, then runs in a few seconds on a CPU. The demo and the tests need no download.

Expected output of the demo:

```text
query from "it": [1. 1.]
   token         key    q·k   score  weight
  animal     [2. 2.]    4.0    2.83   0.929
  street   [ 2. -2.]    0.0    0.00   0.055
   cross   [-2.  0.]   -2.0   -1.41   0.013
 because   [-2. -2.]   -4.0   -2.83   0.003
soft lookup (attention): [0.929 0.055 0.017]
hard lookup (best match): [1. 0. 0.]
```

## How it works

A dictionary returns the one value whose key equals your query, or a `KeyError`. Attention is the soft version:
it compares a query with every key, turns the comparison scores into weights that sum to 1, and
returns the weighted average of all the values.

$$
\text{weights} = \text{softmax}\left(\frac{q \cdot k_j}{\sqrt{d_k}}\right), \qquad
\text{output} = \sum_j \text{weights}_j \, v_j
$$

In a transformer every token plays all three roles. It emits a **query** (what it is looking
for), a **key** (what it can be found by) and a **value** (what it hands over when picked).
`attention()` does this for all queries at once with two matrix products.

The toy example gives `it` the query "a living thing" and four earlier tokens hand-made keys.
`animal` matches best and gets 93% of the weight, so the output is almost entirely `animal`'s
value. Those numbers are illustrative: they were chosen by hand so the arithmetic is easy to follow.

The GPT-2 data is real. `gpt2_traces.py` asks the model for its attention weights
(`output_attentions=True`) on five sentences. Each sentence gives an array of shape
`(12 layers, 12 heads, T, T)`; row `i` of a head is how token `i` spreads its attention over
tokens `0..i`. The export stores each weight in one byte (steps of 1/255). Six preset heads are
listed in `PRESETS`, and a test checks that each one really points where its caption says: for
example, in layer 4, head 3, `it` puts 0.92 of its weight on `animal`.

## Go deeper

- Vaswani et al., _Attention Is All You Need_ (2017), [arXiv:1706.03762](https://arxiv.org/abs/1706.03762). Section 3.2 defines scaled dot-product attention.
- Bahdanau, Cho and Bengio, _Neural Machine Translation by Jointly Learning to Align and Translate_
  (2014), [arXiv:1409.0473](https://arxiv.org/abs/1409.0473). Where attention first appeared, on
  top of an RNN.
- Wang et al., _Interpretability in the Wild: a Circuit for Indirect Object Identification in
  GPT-2 small_ (2022), [arXiv:2211.00593](https://arxiv.org/abs/2211.00593). The source of the
  "Mary and John" sentence and of the heads that look at the name.
