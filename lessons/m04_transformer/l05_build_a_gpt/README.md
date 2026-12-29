# Build a GPT

A complete GPT in about 150 lines of PyTorch: token and position embeddings, 4 transformer
blocks with 4 attention heads each, and an output matrix, 826,368 parameters in all. It reads
Shakespeare one character at a time and learns to predict the next one. Training takes 38 minutes
on 4 CPU cores, no GPU, and brings the loss on unseen text from 4.22 (blind guessing) to 1.48.
The same forward pass is written a second time in plain NumPy, with every intermediate value
kept, and a third time in TypeScript, so the trained model runs inside the lesson page. Tests
hold the three implementations to the same numbers, and a fourth check loads the weights into
the GPT-2 class of Hugging Face Transformers and gets the same logits.

![The GPT writing in the browser while its attention and residual stream are shown](../../../web/public/media/m04_transformer/l05_build_a_gpt/gpt-lab.gif)

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/transformer/build-a-gpt/>

## What is here

| File                   | What it is                                                                                     |
| ---------------------- | ---------------------------------------------------------------------------------------------- |
| `model.py`             | The GPT in PyTorch: attention, MLP, block, the model, `generate`. Start here.                  |
| `data.py`              | The character tokenizer (65 characters) and the batches of 128-character windows.              |
| `train.py`             | The training loop: AdamW, warm-up and cosine learning rate, 9 saved checkpoints.               |
| `gap.py`               | Why unseen text has a higher loss: how much is memorization, how much is different text.       |
| `inference.py`         | The same forward pass in NumPy, keeping attention, residual stream and early guesses.          |
| `anatomy.py`           | Where each attention head looks, and how good the guess is after every sublayer.               |
| `with_transformers.py` | Our weights inside the GPT-2 class of Hugging Face Transformers.                               |
| `export.py`            | Writes the int8 checkpoints, `model.json`, `anatomy.json` and `reference.json` for the page.   |
| `test_*.py`            | Parameter count, causality, PyTorch against NumPy, export determinism, the claims of the page. |

## Run it

From the repository root. The trained weights are in the repository, so everything except
`train` and `export` runs right away. `export` needs the checkpoints of a full `train` run:

```bash
uv run python -m lessons.m04_transformer.l05_build_a_gpt.inference "KING:" 200   # make it write
uv run python -m lessons.m04_transformer.l05_build_a_gpt.anatomy                 # what it learned
uv run python -m lessons.m04_transformer.l05_build_a_gpt.with_transformers       # the same model in Hugging Face
uv run pytest lessons/m04_transformer/l05_build_a_gpt                            # the tests

uv run python -m lessons.m04_transformer.l05_build_a_gpt.train                   # train it yourself: 38 minutes
uv run python -m lessons.m04_transformer.l05_build_a_gpt.train --steps 500       # or a 2-minute taste
uv run python -m lessons.m04_transformer.l05_build_a_gpt.export                  # checkpoints → the page's data
```

`train` writes its checkpoints to `.cache/`, which git ignores, and `export` turns them into the
files under `web/public/data/m04_transformer/l05_build_a_gpt/`. Tiny Shakespeare (1.1 MB of
public-domain text) is downloaded once by `lessons.common.data` and cached.

## Expected output

`inference "KING:" 200` writes with the trained weights (seeded, so you get the same text):

```text
KING:
Ha! who woes this in the wrong conjurious good brother's daughter's country;
Which is the way? Justicer of France.
Say Hereford Henry Mercutio him;
The people is with them as surely stander of yourse
```

`anatomy` measures the trained model on text it never saw. A test compares this block with the
real output:

```text
Averages over 40 held-out windows of 128 characters

Where each head looks (share of its attention)
head            itself   1 back   2 back   3 back   4 back   line breaks
block 1 head 1       1%       2%      24%      58%       6%            4%
block 1 head 2      10%      58%      21%       1%       0%            4%
block 1 head 3       0%     100%       0%       0%       0%            4%
block 1 head 4       0%       0%      99%       0%       0%            4%
block 2 head 1       7%      45%      16%       5%       3%            5%
block 2 head 2       5%      17%      11%       8%       6%            9%
block 2 head 3       8%      13%      12%      10%       8%            6%
block 2 head 4       4%       5%       5%       5%       5%           66%
block 3 head 1       9%       9%      10%      10%       8%            6%
block 3 head 2       5%      24%      17%       8%       6%            2%
block 3 head 3       8%      17%      18%      10%       7%            6%
block 3 head 4       8%      14%      12%       8%       6%            6%
block 4 head 1       8%      11%       8%       6%       5%            8%
block 4 head 2       6%       7%       8%       7%       6%            5%
block 4 head 3       8%      12%      10%       8%       6%            5%
block 4 head 4       6%      12%       8%       6%       6%            5%
(line breaks are 4.2% of the characters)

If the model stopped early: loss and accuracy of the guess at each stop
embedding          loss 3.88   right 10%
block 1 attention  loss 3.45   right 13%
block 1 MLP        loss 2.46   right 28%
block 2 attention  loss 2.39   right 30%
block 2 MLP        loss 2.14   right 36%
block 3 attention  loss 2.07   right 38%
block 3 MLP        loss 1.68   right 49%
block 4 attention  loss 1.65   right 51%
block 4 MLP        loss 1.45   right 57%

The whole model with one part switched off
block 1 attention  loss 2.90   right 25%
block 1 MLP        loss 4.44   right 11%
block 2 attention  loss 1.52   right 55%
block 2 MLP        loss 1.54   right 54%
block 3 attention  loss 1.52   right 55%
block 3 MLP        loss 1.59   right 52%
block 4 attention  loss 1.47   right 57%
block 4 MLP        loss 1.68   right 50%
```

`with_transformers` copies the trained weights into `GPT2LMHeadModel`:

```text
our GPT:           826,368 parameters
GPT2LMHeadModel:   818,048 parameters (lm_head shares the embedding)
largest difference between their logits on the same input: 4.8e-06
```

## How it works

Each character becomes a vector: a row of the token embedding plus a row of the position
embedding. Four blocks then add to that vector twice each, once with attention (the only step
where positions exchange information) and once with an MLP. A last layer normalization and one
matrix turn the result into 65 logits, one per character. The loss is the average surprise at the
character that really came next:

$$
\mathcal{L} = -\frac{1}{T} \sum_{t=1}^{T} \log p_t(c_{t+1})
$$

A model that knows nothing scores $\ln 65 = 4.17$. Every window of 128 characters gives 128
predictions at once, because the causal mask lets position $t$ see only positions up to $t$.

## What to notice

![The same prompt written at 9 moments of training, next to the loss curve](../../../web/public/media/m04_transformer/l05_build_a_gpt/noise-to-language.gif)

- **The order in which it learns.** Step 25 has close to the right share of spaces and line breaks. Step
  100 writes capitals and colons at the start of lines, with a few very short words. Step 500 writes
  pronounceable syllables, step 1,000 mostly real words and names. `model.json` holds a sample
  for each checkpoint.
- **It built its own n-gram window.** In block 1, head 3 puts 100% of its attention on the
  character before and head 4 puts 99% on the one before that. Nobody designed that.
- **One head tracks line breaks.** Block 2, head 4 spends 66% of its attention on a character
  that makes up 4.2% of the text: line breaks mark where lines, names and speeches begin.
- **The guess shows up after the MLPs, and still needs attention.** Reading the residual stream
  early, the guess gains 1 to 3 points of accuracy after each attention step and 6 to 15 points
  after each MLP. But switch off the attention of block 1 (it then writes its average vector
  everywhere) and the finished model drops from 57% to 25%. An early readout shows when the answer
  becomes readable. It does not show which parts the answer depends on.
- **Training loss flatters.** 1.24 on the training text against 1.48 on unseen text at the end.
- **One byte per parameter is enough here.** The page loads int8 weights (0.8 MB per checkpoint
  instead of 3.3 MB). On the same windows the loss is 1.448 before and after rounding.
- `gap.py` splits the gap between training text and unseen text. With one seed, at step 8,000 the loss
  is 1.241 on the text it trained on, 1.344 on unseen blocks taken from the same part of the
  corpus and 1.499 on the last 10%, which is the rest of The Taming of the Shrew and The Tempest, a
  play it never met: about 0.10 is memorization and 0.16 is the change of text.

## Go deeper

The [interactive lesson](https://xfloki.github.io/ai-inside-out/transformer/build-a-gpt/) runs
this model in your browser: you watch it write, click any character and see what every head,
every MLP and the residual stream did there, and drag training back to step 0. The next lesson,
[Generation](../l06_generation/README.md), looks at the ways of choosing from the probabilities
this model produces.

- Vaswani et al., [_Attention Is All You Need_](https://arxiv.org/abs/1706.03762) (2017).
- Andrej Karpathy, [nanoGPT](https://github.com/karpathy/nanoGPT), the model this one follows.
