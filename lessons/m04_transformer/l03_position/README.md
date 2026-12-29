# Position

> Module 4, The transformer · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/position/)

You see why attention cannot tell "dog bites man" from "man bites dog", and build the three usual
fixes: a fixed table of sines and cosines, a learned table, and RoPE, which rotates queries and
keys.

## What is here

| File                | What it does                                                                                     |
| ------------------- | ------------------------------------------------------------------------------------------------ |
| `position.py`       | Sinusoidal encoding, a learned table, RoPE (real and complex versions), a "bag of tokens" demo   |
| `experiment.py`     | Trains four tiny attention models on a task that needs word order, one per scheme and one blind  |
| `gpt2_positions.py` | Loads the position table GPT-2 learned and measures how similar its rows are                     |
| `export.py`         | Writes the data the page shows to `web/public/data/m04_transformer/l03_position/`                |
| `test_position.py`  | Hand-computed values, the relative-position property of RoPE, the experiment, the exported files |

## Run it

```bash
uv run python -m lessons.m04_transformer.l03_position.position     # demo
uv run python -m lessons.m04_transformer.l03_position.experiment   # four tiny models, about 10 s on a CPU
uv run python -m lessons.m04_transformer.l03_position.export       # regenerate the page's data
uv run pytest lessons/m04_transformer/l03_position                 # tests
```

The export downloads GPT-2 small (`openai-community/gpt2`, MIT license, about 550 MB) the first time. The
demo, the experiment and the tests need no download.

Expected output of the demo:

```text
Shuffle the other tokens. How much does the first token's output change?
  without positions:    0.000000
  with sinusoidal ones: 0.077128

Sinusoidal encoding, positions 0 to 3, d_model = 8:
[[ 0.     1.     0.     1.     0.     1.     0.     1.   ]
 [ 0.841  0.54   0.1    0.995  0.01   1.     0.001  1.   ]
 [ 0.909 -0.416  0.199  0.98   0.02   1.     0.002  1.   ]
 [ 0.141 -0.99   0.296  0.955  0.03   1.     0.003  1.   ]]

RoPE: the score between a query and a key depends only on how far apart they are.
  query at   3, key at   1 (offset 2): score -7.8627
  query at  10, key at   8 (offset 2): score -7.8627
  query at 100, key at  98 (offset 2): score -7.8627
  query at  10, key at   5 (offset 5): score -1.9970
```

Expected output of the experiment:

```text
Task: output the previous token. 12 tokens, vocabulary of 16.
  none        accuracy after 600 steps: 22.7%
  sinusoidal  accuracy after 600 steps: 100.0%
  learned     accuracy after 600 steps: 100.0%
  rope        accuracy after 600 steps: 100.0%
  best possible without order: 22.3%
```

## How it works

Attention scores depend only on the content of the tokens, so shuffling a sentence shuffles the
output and changes nothing else. The demo measures it: without positions, the first token's
output changes by exactly 0 when the others swap places.

**Sinusoidal** (the original transformer) builds a fixed table. Each pair of columns is a clock
hand, `(sin, cos)` of an angle that grows with the position, and each pair turns at its own speed:

$$
p_{t,\,2i} = \sin(t\,\omega_i), \qquad
p_{t,\,2i+1} = \cos(t\,\omega_i), \qquad
\omega_i = 10000^{-2i/d}
$$

Here $t$ is the position, $i$ counts the pairs, $d$ is the width of a token vector and $\omega_i$ is
the speed of pair $i$ in radians per position (`frequencies` in the code). Row $t$ of the table is
added to the embedding of the token at position $t$.

**Learned** positions (GPT-2, BERT) are a table too, but its rows start random and are trained
with the model. The table has a fixed number of rows, so the model cannot read longer inputs.

**RoPE** (Llama since 2023, Qwen and many other LLMs) adds nothing to the embeddings. Inside every
attention layer it rotates pair $i$ of the queries and keys by $t\,\omega_i$.
Rotating both sides by the same amount leaves a dot product unchanged, so the attention score
between two tokens depends only on how far apart they are, not on where they are.

The experiment makes the need concrete. A model without position information reaches 23% on
"output the previous token": it knows which tokens are in the sentence, not their order. All
three schemes reach 100%, RoPE first and the learned table last.

## Go deeper

- Vaswani et al., _Attention Is All You Need_ (2017), [arXiv:1706.03762](https://arxiv.org/abs/1706.03762). Section 3.5 introduces the sinusoidal encoding.
- Su et al., _RoFormer: Enhanced Transformer with Rotary Position Embedding_ (2021),
  [arXiv:2104.09864](https://arxiv.org/abs/2104.09864). The paper that introduced RoPE.
- Touvron et al., _LLaMA: Open and Efficient Foundation Language Models_ (2023),
  [arXiv:2302.13971](https://arxiv.org/abs/2302.13971). Section 2.2 replaces the position table
  with RoPE.
- Liu et al., _Beyond Real: Imaginary Extension of Rotary Position Embeddings for Long-Context
  LLMs_ (December 2025), [arXiv:2512.07525](https://arxiv.org/abs/2512.07525). Calls RoPE a standard.
- Haviv et al., _Transformer Language Models without Positional Encodings Still Learn Positional
  Information_ (2022), [arXiv:2203.16634](https://arxiv.org/abs/2203.16634).
