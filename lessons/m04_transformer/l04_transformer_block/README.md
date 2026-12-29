# The transformer block

> Module 4, The transformer · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/transformer-block/)

You build one transformer block in PyTorch, load GPT-2's weights into 12 of them, and watch what
each block adds to the residual stream. You also see how a mask turns the same block into an
encoder, a decoder or an encoder-decoder.

## What is here

| File                        | What it does                                                                                            |
| --------------------------- | ------------------------------------------------------------------------------------------------------- |
| `transformer_block.py`      | `LayerNorm`, `Attention`, `MLP`, `Block` (GPT or BERT style) and `CrossBlock` (T5 style) in PyTorch     |
| `gpt2_stream.py`            | Loads GPT-2 small's weights into 12 of our `Block`s and records what each one writes into the stream    |
| `export.py`                 | Writes the data the page shows to `web/public/data/m04_transformer/l04_transformer_block/`              |
| `test_transformer_block.py` | Agreement with `nn.LayerNorm`, `nn.TransformerEncoderLayer` and `nn.TransformerDecoderLayer`; causality |

## Run it

```bash
uv run python -m lessons.m04_transformer.l04_transformer_block.transformer_block   # demo
uv run python -m lessons.m04_transformer.l04_transformer_block.export              # regenerate the page's data
uv run pytest lessons/m04_transformer/l04_transformer_block                        # tests
```

The export downloads GPT-2 small (`openai-community/gpt2`, MIT license, about 550 MB) the first time. The demo
and these tests need no download.

Expected output of the demo:

```text
input  (1, 5, 16)  ->  output (1, 5, 16)
how long each token's vector is, and how much each part added to it:
token  stream in  + attention   + mlp  stream out
    0       4.41         1.40    1.03        5.17
    1       3.95         1.02    0.76        4.13
    2       3.88         1.24    1.02        4.67
    3       3.57         1.01    0.64        3.51
    4       4.26         0.90    0.63        4.28

parameters of one GPT-2 small block (d_model = 768, 12 heads):
  attention    2,362,368
  mlp          4,722,432
  layer_norms      3,072
  total        7,087,872
```

## How it works

A block takes one vector per token and returns one vector per token of the same size. Inside, two
parts take turns, and each one **adds** its result to what was there:

$$
x \leftarrow x + \text{Attention}(\text{LayerNorm}(x)), \qquad
x \leftarrow x + \text{MLP}(\text{LayerNorm}(x))
$$

Attention is the only place where tokens exchange information. The MLP (widen to `4 × d_model`,
GELU, narrow back) works on every token separately and holds two thirds of the block's
parameters. Layer normalization rescales each vector before a part reads it, which keeps
training stable. Because every part only adds, the vectors form a **residual stream** that runs
from the embeddings to the output, and each of the model's blocks reads from it and writes into it.

`Block(causal=True)` is a decoder block as in GPT: tokens cannot look ahead. `causal=False` gives
an encoder block. BERT's has the same parts, with the normalization after each addition
(post-norm) instead of before. `CrossBlock` adds a second attention step that reads another
sequence, which is how the decoder of an encoder-decoder model (T5) sees its input.

`gpt2_stream.py` shows that this is the real thing: GPT-2 small's weights loaded into 12 of
these blocks reproduce the original model's output (a test checks it to three decimals; it needs the model, so run it with
`uv run pytest -m slow lessons/m04_transformer/l04_transformer_block`). On
"When Mary and John went to the store, John gave a drink to", the stream of the last token gives
" Mary" a probability below 0.001 after block 9 and 0.998 after block 10. (GPT-2's start token,
`<|endoftext|>`, stands in front of every sentence. Without it the numbers are different.)

## Go deeper

- Vaswani et al., _Attention Is All You Need_ (2017), [arXiv:1706.03762](https://arxiv.org/abs/1706.03762). The original block, with normalization after each part instead of before.
- nostalgebraist, _interpreting GPT: the logit lens_ (2020),
  [lesswrong.com](https://www.lesswrong.com/posts/AcKRB8wDpdaN6v6ru/interpreting-gpt-the-logit-lens).
  The post that introduced reading the stream early, as `gpt2_stream.py` does.
- Elhage et al., _A Mathematical Framework for Transformer Circuits_ (2021),
  [transformer-circuits.pub](https://transformer-circuits.pub/2021/framework/). Where the term
  "residual stream" comes from.
- Ba, Kiros and Hinton, _Layer Normalization_ (2016),
  [arXiv:1607.06450](https://arxiv.org/abs/1607.06450).
