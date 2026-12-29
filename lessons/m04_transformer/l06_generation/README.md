# Generation

A language model outputs a probability for every possible next token. Text appears only when a
rule picks one of them, and the rule matters as much as the model: the same trained GPT writes a
loop, a passable scene or noise depending on it. This folder implements the rules from scratch in
NumPy (temperature, top-k, top-p, the repetition penalty, and beam search), runs them on the
character GPT of the [previous lesson](../l05_build_a_gpt/README.md), and checks each one
against Hugging Face Transformers.

![The sampling playground: the bars reshape as temperature and top-p change, then the model writes](../../../web/public/media/m04_transformer/l06_generation/sampling-lab.gif)

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/transformer/generation/>

## What is here

| File                   | What it is                                                                                  |
| ---------------------- | ------------------------------------------------------------------------------------------- |
| `sampling.py`          | Temperature, top-k, top-p, repetition penalty, the pipeline and `generate`. Start here.     |
| `beam_search.py`       | Beam search with a trace of every candidate, and the log-probability of a text.             |
| `tiny_gpt.py`          | The trained character GPT as one small NumPy class, to have real logits to sample from.     |
| `examples.py`          | Two prompts and what every setting leaves of the distribution: the numbers the page quotes. |
| `tail.py`              | What an unlikely character does to the word it lands in, counted on 12,000 characters.      |
| `with_transformers.py` | The same pipeline built from the logits processors of Hugging Face Transformers.            |
| `demo.py`              | Prints the run above.                                                                       |
| `export.py`            | Writes the weights, `reference.json`, `examples.json`, `sweep.json`, `tail.json`, `beam.json`. |
| `test_*.py`            | Hand-computed cases, agreement with Transformers, the greedy trap, the claims of the page.  |

## Run it

From the repository root. The trained weights are in the repository; nothing is downloaded:

```bash
uv run python -m lessons.m04_transformer.l06_generation.demo                # every rule on the same model
uv run python -m lessons.m04_transformer.l06_generation.with_transformers   # the same pipeline in Transformers
uv run pytest lessons/m04_transformer/l06_generation                        # the tests
uv run python -m lessons.m04_transformer.l06_generation.export              # regenerate the page's data (12 minutes)
```

`export` also needs Tiny Shakespeare (1.1 MB of public-domain text, downloaded once by
`lessons.common.data`) to measure how many generated words are real.

## Expected output

The demo prints exactly this (everything is seeded, and a test compares this block with the real
output). `↵` is a line break, "in play" is the number of characters that can still be drawn, and
"bits" is how undecided the distribution is:

```text
After "ROMEO:↵" the model is unsure. What each setting leaves of its distribution:
setting                  in play   bits   five most likely next characters
as the model said             65   4.08   I  12%  T  12%  W  12%  A   9%  S   8%
temperature 0.2               65   2.14   I  34%  T  30%  W  24%  A   6%  S   3%
temperature 2.0               65   4.90   I   7%  T   7%  W   7%  A   6%  S   6%
top-k 5                        5   2.30   I  24%  T  23%  W  22%  A  17%  S  14%
top-p 0.9                     15   3.67   I  14%  T  13%  W  13%  A  10%  S   8%
top-p 0.5                      5   2.30   I  24%  T  23%  W  22%  A  17%  S  14%
repetition penalty 1.5        65   3.93   I  14%  T  14%  W  13%  A  10%  S   8%

After "ens, the p" the model is fairly sure. What each setting leaves of its distribution:
setting                  in play   bits   five most likely next characters
as the model said             65   2.56   r  27%  e  23%  o  20%  a  14%  l   7%
temperature 0.2               65   1.42   r  62%  e  24%  o  12%  a   2%  l   0%
temperature 2.0               65   3.22   r  19%  e  18%  o  16%  a  14%  l  10%
top-k 5                        5   2.20   r  30%  e  25%  o  22%  a  16%  l   8%
top-p 0.9                      5   2.20   r  30%  e  25%  o  22%  a  16%  l   8%
top-p 0.5                      2   0.99   r  55%  e  45%
repetition penalty 1.5        65   2.37   l  48%  r  13%  e  11%  o  10%  a   8%

60 characters after "ROMEO:↵", the same dice for every setting
greedy                        I will not see the sea of the sea of the sea↵And the sea of
temperature 0.5               The sun of Clarence and thy princely to see↵The country of b
temperature 1.0               Reacherous,↵Well, ere thousand in persuadenly.↵↵BUCKINGHAM:↵
temperature 1.5               Peace; powe, Claudio Plantus.↵I confess repent of thy farth
0.8, top-p 0.95, penalty 1.2  Shall do your perhis contrix'd, and my grave unset?↵The kind

30 characters after "KING RICHARD III:↵": how likely the model finds each text
method                   log p   text
greedy (1 beam)         -23.93   Why, then I will be so much a
beam search, 3 beams    -12.21   What is this?↵↵KING RICHARD II
sampled at 0.8          -30.63   Shall every tell me a princely
```

## How it works

Every sampling rule edits the logits $\mathbf{z}$ before they become probabilities, and then
one token is drawn. Temperature divides them by $\tau$:

$$
p_i = \frac{e^{z_i / \tau}}{\sum_j e^{z_j / \tau}}
$$

Below 1 the favorites gain, above 1 the tail gains, and the order never changes. Top-k keeps the
$k$ highest logits. Top-p keeps the smallest set of top tokens whose probabilities reach $p$.
The repetition penalty pushes down the logits of tokens that appeared recently. The pipeline
applies them in that order: penalty, temperature, top-k, top-p.

Beam search does not draw at all. It keeps the $B$ most probable beginnings, extends each one,
ranks all candidates by the log-probability of the whole text, and keeps the best $B$ again.

## What to notice

- **Top-k counts, top-p adapts.** `top-k 5` leaves 5 characters whether the model is unsure or
  fairly sure. `top-p 0.9` leaves 15 in the first case and 5 in the second.
- **The tail breaks words, one at a time.** Drawing at temperature 1, 5.6% of the characters come
  from the tail that top-p 0.9 would cut. Of the words that hold one, 75% exist in Shakespeare,
  against 98% of the rest. The words right after are fine (99%), so the damage does not spread.
- **Greedy loops.** The `greedy` line of the third block: "the sea of the sea of the sea". On 600
  characters, 89% of the greedy text repeats something it already wrote.
- **Greedy is not even the most probable text.** With 3 beams the model finds "What is this?",
  which it rates at a log-probability of −12.21 against −23.93 for the greedy text.
- **More probable is not better.** Over 60 characters, 8 beams reach −23.5 by writing "My lord,
  my lord" (see `beam.json`). Sampled text scores far lower and reads more like the play.
- **The repetition penalty is blunt on characters.** After "the p" it makes `l` the favorite with
  48%, up from 7%, only because `l` did not occur in the last 64 characters.

## Go deeper

The [interactive lesson](https://xfloki.github.io/ai-inside-out/transformer/generation/) runs the
model in your browser: move the sliders and watch the distribution reshape before each character
is drawn, step through a beam search, and read the same prompt at nine temperatures.

- Holtzman et al., [_The Curious Case of Neural Text Degeneration_](https://arxiv.org/abs/1904.09751) (2020): top-p.
- Keskar et al., [_CTRL_](https://arxiv.org/abs/1909.05858) (2019): the repetition penalty.
- Fan, Lewis and Dauphin, [_Hierarchical Neural Story Generation_](https://arxiv.org/abs/1805.04833) (2018): top-k.
- Hugging Face, [_Generation strategies_](https://huggingface.co/docs/transformers/generation_strategies): the same settings as arguments of `generate()`.
