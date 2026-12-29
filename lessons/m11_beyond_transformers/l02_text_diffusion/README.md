# Text diffusion

> Module 11, Beyond transformers · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/beyond-transformers/text-diffusion/)

A small transformer that writes by filling in blanks, in any order, next to its twin that writes
from left to right. Both speak a toy language of 305 sentences, so "correct" can be counted.

![A line of hidden characters turning into a sentence, next to the same model writing left to right](../../../web/public/media/m11_beyond_transformers/l02_text_diffusion/unmasking.gif)

## What is here

| File                     | What it does                                                                           |
| ------------------------ | -------------------------------------------------------------------------------------- |
| `sentences.py`           | The toy language: every correct sentence, and characters to ids.                       |
| `model.py`               | One transformer; a flag decides whether it may look ahead.                             |
| `diffusion.py`           | The training loss and the sampler. Start here.                                         |
| `train.py`               | Trains both models (about 6 minutes each on 2 CPU cores).                              |
| `schedules.py`           | Two sampler choices, measured: how much to write per round, and where.                 |
| `with_transformers.py`   | The training loss with a BERT from Hugging Face Transformers.                          |
| `export.py`              | Writes `runs.json`, `quality.json` and `reference.json`.                               |
| `test_text_diffusion.py` | What each round writes, gaps that agree with their context, more rounds against fewer. |

## Run it

From the repository root:

```bash
uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.diffusion   # a few sentences from the trained models
uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.sentences   # the language
uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.schedules   # compare samplers, about 40 seconds
uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.with_transformers   # the same loss with a library
uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.train   # train both models again
uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.export   # regenerate the page's data, about a minute
uv run pytest lessons/m11_beyond_transformers/l02_text_diffusion   # tests
```

The trained weights are in the repository (`web/public/data/`), because the page runs the model in
the browser too.

Expected output of `diffusion`:

```text
one sentence in 8 rounds:
   ############################################
   t## ###################################    #
   the #################################
   the ############ ######e##e#######
   the ############ ### t#e#re# ##y##
   the ############ #as the#red k#y#
   the ##### ###### has the red key.
   the lr#ey a####r has the red key.
   the lrcey archer has the red key.
filling a gap between fixed words:
   the green key opens the green tower.
left to right:
   the hungry knight has the red key.
```

## How it works

**Training.** `diffusion_loss` hides a random share of the characters of each sentence, from
almost none to all, and asks for the hidden ones with cross-entropy. The network sees the whole
line, hidden cells included, so there is no causal mask.

**Writing.** `unmask` starts with 44 hidden characters. In every round the model draws a guess
for each hidden cell. The guesses with the highest probability are written, the others are thrown
away and guessed again in the next round.

The number of rounds is a free choice, and it is a trade. Guesses made in the same round do not
see each other, so they can belong to different words. Out of 1,000 sentences, 95% are correct with
44 rounds, 53% with 22 and fewer than 1% with 4. The left-to-right twin reaches 99% with its 44 calls.
In the output above, 8 rounds are not enough for the first sentence.

**Correct is not varied.** With 44 rounds, 94% of the lines follow one of the four patterns
("one troll guards the exit."), and the 1,000 lines hold about 20 different correct sentences. The
left-to-right twin writes more than 280 different ones. Keeping the surest guesses is what does it:
if the same model writes at random places instead, it reaches 232 different sentences, and only 56%
of its lines are correct. `schedules.py` runs both. It draws
another 1,000 lines, so for surest first it prints 97% correct and 96% in one pattern.

On this tiny language diffusion does not win. What it adds is the choice of speed, and the
ability to fill a gap from both sides.

## Go deeper

- Subham Sahoo and others, _Simple and Effective Masked Diffusion Language Models_ (2024),
  [arXiv:2406.07524](https://arxiv.org/abs/2406.07524).
- Shen Nie and others, _Large Language Diffusion Models_ (2025),
  [arXiv:2502.09992](https://arxiv.org/abs/2502.09992).
- Kuleshov Group, _How to Build a Diffusion Language Model_ (2026),
  [blog post](https://kuleshov-group.github.io/blog/blog/2026/how-to-build-a-diffusion-language-model/).
