# Pretraining

> Module 5, Large language models · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/pretraining/)

How a language model is made: one training loop on raw text, repeated. You train a 354,336-parameter
character-level GPT on Tiny Shakespeare and watch the loss, the text it writes and one prediction
change from step 0 to step 3,000.

## What is here

| File                  | What it does                                                                                              |
| --------------------- | --------------------------------------------------------------------------------------------------------- |
| `pretraining.py`      | The anatomy of the loop: tokenizer, batches, the next-token loss, the learning-rate schedule, one step, the loop, and three baselines without a network |
| `gpt.py`              | The model being trained: a small decoder-only transformer (the one `m04_transformer/l05_build_a_gpt` builds) |
| `train.py`            | The full run: 3,000 steps, stopping at 16 checkpoints to sample text and record one prediction             |
| `gap.py`              | Splits the gap between training and held-back loss into its two causes                                     |
| `with_transformers.py` | The same loss from the `transformers` library on SmolLM2-135M (Apache-2.0, downloads 270 MB on the first run) |
| `export.py`           | Writes the data the page shows to `web/public/data/m05_llms/l01_pretraining/`                              |
| `test_pretraining.py` | Hand-computed losses and baselines, the shifted targets, a tiny run that learns, the committed export      |

## Run it

```bash
uv run python -m lessons.m05_llms.l01_pretraining.pretraining   # demo: 300 steps, about 20 s
uv run python -m lessons.m05_llms.l01_pretraining.train         # the full run: about 2 minutes on 4 CPU cores, no GPU
uv run python -m lessons.m05_llms.l01_pretraining.gap           # why unseen text costs more: about 2.5 minutes
uv run python -m lessons.m05_llms.l01_pretraining.export        # regenerate the page's data
uv run pytest lessons/m05_llms/l01_pretraining                  # tests, offline
```

The demo and the full run download Tiny Shakespeare (1.1 MB, public domain text collected by
Andrej Karpathy for `char-rnn`) on the first run. The tests need no download.

Expected output of the demo:

```text
corpus: 1,115,394 characters, 65 distinct
one window: x = 'hew thy ta'
            y = 'ew thy tar'  (x moved one character)

loss of models with no network, in nats per character:
  uniform guess        4.174
  letter frequencies   3.347
  previous character   2.482

training a GPT with 354,336 parameters for 300 steps:
  step    0   train loss 4.166   val loss 4.164
  step  100   train loss 2.449   val loss 2.469
  step  200   train loss 2.267   val loss 2.295
  step  300   train loss 2.174   val loss 2.215

sample after 300 steps:
ROMEO:
Thremhis kess selle, oo a meaman youd I tle fend cofursy hif therer? hath gooo berellese.
…
```

The full run ends at a validation loss of 1.62, and by then 87% of the words it writes are
words that occur in the plays:

```text
step     0  train 4.166  val 4.164  real words 4%
step   100  train 2.477  val 2.483  real words 23%
step   500  train 1.902  val 2.010  real words 64%
step  1000  train 1.670  val 1.834  real words 78%
step  3000  train 1.424  val 1.622  real words 87%
```

## How it works

Pretraining needs no labels, because text labels itself. `get_batch` cuts 32 random windows of
64 characters out of the corpus, and the targets are the same windows moved one character to
the right: each window holds 64 questions of the form "given everything so far, what comes
next?". The model answers every one of them with a distribution over the 65 characters, and
the loss is the average surprise at the true answers,

$$
\mathcal{L}(\theta) = -\frac{1}{B\,T} \sum_{b=1}^{B} \sum_{t=1}^{T} \log p_\theta\big(x^{(b)}_{t+1} \mid x^{(b)}_{1..t}\big).
$$

`train_step` is the whole algorithm: compute that loss, backpropagate, clip the gradient, let
AdamW move every parameter a little. `lr_at` warms the learning rate up for 100 steps and then
decays it along a cosine. Everything else in `train` is bookkeeping.

The loss has landmarks you can compute without a network. Guessing uniformly costs
$\ln 65 = 4.17$ nats per character, which is where the untrained model starts. Knowing only
letter frequencies gives 3.35; knowing the previous character gives 2.48. The GPT passes the
bigram table by step 150 and ends at 1.62 on text it never trained on. The gap
between the training loss (1.42) and the validation loss (1.62) has two causes, and `gap.py` measures
them apart by also holding back blocks from the first 90%. In that run, those unseen blocks
cost 0.06 more than the training text (1.48 against 1.42), and the last 10% of the
corpus, the rest of The Taming of the Shrew and then The Tempest, costs another 0.15 (1.62). Most of the gap is a change of text; the smaller part is memorization.

Large models run this same loop. What changes is scale: subword tokens instead of characters,
trillions of tokens instead of a million, billions of parameters, and thousands of GPUs for
weeks instead of 4 CPU cores for two minutes.

## Go deeper

- Brown et al., _Language Models are Few-Shot Learners_ (2020), [arXiv:2005.14165](https://arxiv.org/abs/2005.14165). GPT-3: the same objective with 175 billion parameters, trained for 300 billion tokens.
- Llama Team, AI @ Meta, _The Llama 3 Herd of Models_ (2024), [arXiv:2407.21783](https://arxiv.org/abs/2407.21783). A detailed account of pretraining at today's scale: 405 billion parameters, 15.6 trillion tokens, up to 16,000 H100 GPUs.
- Hoffmann et al., _Training Compute-Optimal Large Language Models_ (2022), [arXiv:2203.15556](https://arxiv.org/abs/2203.15556). How to split a compute budget between model size and training tokens.
