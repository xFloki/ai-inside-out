# Interpretability

> Module 5, Large language models · lesson 9 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/interpretability/)

Three ways to read GPT-2 small from the inside: the logit lens, a linear probe with a control, and
a small sparse autoencoder. And one way to test a reading: activation patching.

![Block by block, GPT-2's guess for the word after "The first president of the United States was George" goes from George to Bush to Washington](../../../web/public/media/m05_llms/l09_interpretability/logit-lens.gif)

## What is here

| File | What it does |
| --- | --- |
| `logit_lens.py` | Collects the residual stream and decodes it after every block |
| `probe.py` | Trains a linear classifier per depth: is the subject of the sentence plural? |
| `patch.py` | Replaces what one block adds and measures the effect on the answer |
| `sae.py` | Trains a sparse autoencoder on the stream after block 6 and lists what activates its features |
| `export.py` | Writes the data the page shows to `web/public/data/m05_llms/l09_interpretability/` |
| `test_interpretability.py` | Tests: the stream against the model's real output, ranks by hand, probe, sparsity, exported claims |

## Run it

```bash
uv run python -m lessons.m05_llms.l09_interpretability.logit_lens  # seconds
uv run python -m lessons.m05_llms.l09_interpretability.probe       # under a minute
uv run python -m lessons.m05_llms.l09_interpretability.patch  # seconds
uv run python -m lessons.m05_llms.l09_interpretability.sae         # about 2 minutes, trains the dictionary
uv run python -m lessons.m05_llms.l09_interpretability.export      # regenerate the page's data
uv run pytest lessons/m05_llms/l09_interpretability                # tests
```

All of it runs on a CPU. GPT-2 small (about 550 MB) is downloaded on the first run.

Expected output of `logit_lens` (first of three sentences):

```text
'The first president of the United States was George': what comes next, read after every block
  embeddings  ' George'        99%   answer rank 1051
  block  1    ' George'        93%   answer rank 19
  block  2    ' George'        85%   answer rank 29
  block  3    ' George'        44%   answer rank 6
  block  4    ' George'        43%   answer rank 5
  block  5    ' Bush'          43%   answer rank 5
  block  6    ' Bush'          35%   answer rank 6
  block  7    ' Bush'          38%   answer rank 4
  block  8    ' Bush'          49%   answer rank 3
  block  9    ' Bush'          67%   answer rank 2
  block 10    ' Bush'          76%   answer rank 1
  block 11    ' Washington'    84%   answer rank 0
  block 12    ' Washington'    45%   answer rank 0
```

Expected output of `probe`:

```text
400 sentences, for example ['The managers behind the dogs', 'The key near the letters', 'The doctors beside the manager', 'The student next to the dog']

Is the subject plural? Accuracy of a linear probe on 100 held-out sentences
  embeddings    50%   (shuffled labels:  53%)
  block  1      91%   (shuffled labels:  48%)
  block  2      95%   (shuffled labels:  47%)
  block  3     100%   (shuffled labels:  45%)
  block  4      98%   (shuffled labels:  47%)
  block  5      99%   (shuffled labels:  45%)
  block  6     100%   (shuffled labels:  43%)
  block  7      99%   (shuffled labels:  43%)
  block  8     100%   (shuffled labels:  45%)
  block  9     100%   (shuffled labels:  47%)
  block 10     100%   (shuffled labels:  46%)
  block 11      98%   (shuffled labels:  46%)
  block 12      99%   (shuffled labels:  45%)
```

Expected output of `patch`:

```text
'When Mary and John went to the store, John gave a drink to'
Original run: ' Mary' 68%, ' Anna' 0%
With one block's addition taken from the sentence about Anna:
  block  1  Mary   0%  Anna  34%
  block  2  Mary  76%  Anna   0%
  block  3  Mary  71%  Anna   0%
  block  4  Mary  71%  Anna   0%
  block  5  Mary  61%  Anna   0%
  block  6  Mary  69%  Anna   0%
  block  7  Mary  70%  Anna   0%
  block  8  Mary  73%  Anna   0%
  block  9  Mary  66%  Anna   0%
  block 10  Mary  18%  Anna  22%
  block 11  Mary  54%  Anna   0%
  block 12  Mary  54%  Anna   0%
Block 1, only at the name itself: Mary 1%
```

Expected output of `sae`:

```text
20,400 activation vectors of 768 numbers from block 6
2048 features: 85% of the variance explained, 20 features active per token, 0 never fire

on 10,200 tokens from other plays, which it never saw: 71% explained, 28 active per token

feature 1599 (fires on 4.94% of tokens):  usurers;[ repeal] |  rich, and[ provide] | patience;[ and] | : but he[ hath] | ⏎And,[ through] |  much alone.[ You]
feature 1658 (fires on 3.75% of tokens): ⏎To him[ or] | come by him[ where] | ⏎Upon him[ as] | ⏎comes,[ and] |  him as he[ pass] | And leave me[ but]
feature  603 (fires on 2.83% of tokens): Nor cowardly in[ retire] |  depends⏎Upon[ your] |  at⏎Your[ only] | ⏎From the[ noise] | ⏎In your[ condemned] | ,⏎By[ inter]
feature  550 (fires on 2.43% of tokens): , hail![⏎] |  not that;[⏎] |  noble fellow![⏎] | -bred![⏎] |  begg'd![⏎] |  They say![⏎]
feature 1143 (fires on 2.02% of tokens):  of you.[⏎] |  is mine.[⏎] |  maliciously.[⏎] |  and services.[⏎] |  own desire.[⏎] |  nobly.[⏎]
feature  979 (fires on 1.83% of tokens): 't.⏎[⏎] |  him.⏎[⏎] |  compass.⏎[⏎] |  them.⏎[⏎] | it!⏎[⏎] |  you.⏎[⏎]
feature  514 (fires on 1.66% of tokens):  dying cries:[ alone] |  a planet:[ now] |  rakes:[ for] |  sweet voices:[ now] |  your hearing:[ all] |  alms:[ ad]
feature 1649 (fires on 1.52% of tokens):  worthy man:[ make] |  much corn;[ take] | inius,[ speak] |  valiant Titus,[ take] |  city mills--[bring] |  your asking:[ take]
feature 1619 (fires on 1.40% of tokens): BRUTUS[:] | BRUTUS[:] | BRUTUS[:] | BRUTUS[:] | BRUTUS[:] | BRUTUS[:]
feature 1874 (fires on 1.31% of tokens): IUS:[⏎] | IUS:[⏎] | IUS:[⏎] | IUS:[⏎] | IUS:[⏎] | IUS:[⏎]
```

## How it works

A transformer block adds its result to a shared vector, the residual stream, so after block $\ell$ the
stream is the embedding plus $\ell$ additions. The logit lens applies the model's own final
LayerNorm and unembedding matrix to it early:

$$
\mathbf{p}_\ell = \mathrm{softmax}\big(W_U \, \mathrm{LN}(\mathbf{x}_\ell)\big)
$$

Nothing is trained. The early rows should be read with care, because those two steps were only ever
trained to read the stream after the last block.

The probe asks a narrower question: can a linear rule read one property from the stream? It is
trained on 300 sentences and scored on 100 others. The same probe is trained on shuffled labels as
a control, and it stays around 50%.

The sparse autoencoder rewrites each 768-number vector as a sum of a few of 2,048 learned
directions. Its loss is the squared error of the copy plus a penalty on the active features. The
features printed above are picked by rule (evenly spaced among the 300 most frequent that fire on
fewer than 5% of tokens), so some have a clear reading and some do not. It is trained on 20,400
tokens of Shakespeare, which is tiny: expect punctuation and position, not concepts.

These three read; none proves that the model uses what it finds. `patch.py` intervenes: it lets one
block add what it added in a sentence about Anna. With block 10 swapped, "Mary" falls from 68% to 18% and "Anna" rises from 0% to 22%; with block 9 swapped it stays at 66%. Block 1 takes it to 0.4%, because of what it writes at the name itself.

## Go deeper

- nostalgebraist, _interpreting GPT: the logit lens_ (2020), [lesswrong.com](https://www.lesswrong.com/posts/AcKRB8wDpdaN6v6ru/interpreting-gpt-the-logit-lens). The post that introduced the technique.
- Nora Belrose and others, _Eliciting Latent Predictions from Transformers with the Tuned Lens_ (2023), [arXiv:2303.08112](https://arxiv.org/abs/2303.08112). A trained correction for the early rows.
- Kevin Wang and others, _Interpretability in the Wild: a Circuit for Indirect Object Identification in GPT-2 small_ (2022), [arXiv:2211.00593](https://arxiv.org/abs/2211.00593). The "Mary and John" circuit, taken apart by patching.
- Nelson Elhage and others, _Toy Models of Superposition_ (2022), [arXiv:2209.10652](https://arxiv.org/abs/2209.10652). How a model stores more concepts than dimensions.
- Trenton Bricken and others, _Towards Monosemanticity: Decomposing Language Models With Dictionary Learning_ (2023), [transformer-circuits.pub](https://transformer-circuits.pub/2023/monosemantic-features). Sparse autoencoders on a small transformer, with an interactive browser of features.
