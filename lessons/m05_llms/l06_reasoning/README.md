# Reasoning

> Module 5, Large language models · lesson 6 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/reasoning/)

Why a model answers better when it writes its thinking first, measured on a small GPT that plays
the shell game: thinking tokens, thinking budgets, model depth and self-consistency voting.

## What is here

| File                   | What it does                                                                                  |
| ---------------------- | --------------------------------------------------------------------------------------------- |
| `shell_game.py`        | The task (a ball under one of five cups, twelve swaps) and how a problem is written as tokens |
| `model.py`             | A pocket GPT: 3 blocks, width 96, 343,008 parameters                                          |
| `train.py`             | Trains models with 1, 2 and 3 blocks; a budget token in the prompt sets how much to think     |
| `reasoning.py`         | `think` (generate thoughts and answer), `self_consistency` (sample and vote), the demo        |
| `with_a_real_model.py` | The same switch on Qwen3-0.6B: thinking off and on                                            |
| `export.py`            | Writes the data the page shows to `web/public/data/m05_llms/l06_reasoning/`                   |
| `test_reasoning.py`    | Hand-followed swaps, token layout, voting, a loss that goes down, the exported claims         |

## Run it

```bash
uv run python -m lessons.m05_llms.l06_reasoning.reasoning          # demo (trains on the first run)
uv run python -m lessons.m05_llms.l06_reasoning.with_a_real_model  # Qwen3-0.6B, thinking off and on
uv run python -m lessons.m05_llms.l06_reasoning.export             # regenerate the page's data
uv run pytest lessons/m05_llms/l06_reasoning                       # tests
```

The first run trains the models with 1, 2, 3 and 6 blocks: roughly 15 minutes on 4 CPU cores, no GPU. Checkpoints are
kept in `.cache/l06_reasoning/`.

Expected output of the demo:

```text
By hand: ball under cup 2, swaps [(1, 2), (2, 4), (1, 3), (4, 5)]
  the ball goes [1, 1, 3, 3]

One problem, two budgets (the model writes everything after '='):
  <s> [think 0] 3 2↔4 3↔4 4↔5 1↔2 1↔3 3↔5 4↔5 1↔4 1↔5 3↔5 2↔3 1↔4 = 1
  <s> [think 11] 3 2↔4 3↔4 4↔5 1↔2 1↔3 3↔5 4↔5 1↔4 1↔5 3↔5 2↔3 1↔4 = 3 4 5 5 5 3 3 3 3 5 5 5
  truth: the ball ends under cup 5

Accuracy on 1,000 new problems (12 swaps each), one greedy chain:
  thinking tokens   3 blocks  2 blocks  1 block
                0      19.5%     20.0%     22.1%
                1      48.4%     24.6%     21.1%
                2      84.1%     41.4%     21.6%
                3      98.2%     35.2%     19.5%
                5      99.9%     99.6%     27.3%
               11     100.0%    100.0%     87.2%

The same accuracies with 6 blocks: 21.7%  83.6%  99.8%  100.0%  100.0%  100.0%

Self-consistency, 3 blocks: sampled chains vote (temperature 1)
  thinking tokens   voters:     1      3      5      9     15     25
                0           19.8%  20.1%  19.3%  18.9%  18.3%  19.4%
                1           39.4%  41.5%  42.7%  45.0%  45.5%  45.5%
                2           76.9%  79.8%  81.4%  82.3%  83.0%  83.7%
                3           94.8%  97.1%  97.8%  98.0%  97.8%  98.1%
                5           99.4%  99.8%  99.9%  99.9%  99.9%  99.9%
               11           99.7%  100.0%  100.0%  100.0%  100.0%  100.0%
```

Expected output of `with_a_real_model` (Qwen3-0.6B, Apache-2.0, about 1.2 GB, one minute on a CPU):

```text
What is 23 + 48 + 19? Answer with one number. 

thinking off (17 tokens written)
  answer:   23 + 48 + 19 = **80**.

thinking on  (342 tokens written)
  thoughts: Okay, let's see. I need to calculate 23 plus 48 plus 19 and then give the answer as one number. Hmm, let me start by adding the first two numbers first. 23 plus 48. Let me do that step by step. 20 plus 40 is 60, and 3 plus 8 is 11, so altogether that's 60 plus 11, which is 71. So 23 + 48 equals 71. Now, I need to add 19 to that result. So 71 plus 19. Let me break that down. 70 plus 10 is 80, and 1 …
  answer:   23 + 48 + 19 = 90. 

Answer: 90
```

## How it works

A problem is written as tokens: a budget token, the cup the ball starts under, twelve swap tokens
and `=`. After `=` the model writes the ball's position every `stride` swaps. The last position
is the answer; the ones before it are its thinking. A stride of 12 means no thinking at all, a
stride of 1 means a position after every swap (11 thinking tokens).

`think` is plain autoregressive generation: one forward pass per token, each written token
appended to the input of the next pass. That is the whole mechanism. A pass through $L$ blocks
can only do a bounded number of dependent steps, and a chain of $K$ swaps written with $m$
thinking tokens asks every pass to cover

$$
s = \frac{K}{m + 1}
$$

swaps. The table above is that formula meeting three depths: the 1-block model manages 1 swap
per token, the 2-block model 2, the 3-block model 3 (and 4 most of the time).

`self_consistency` samples several chains at temperature 1 and lets the answers vote. On this
task it helps a little (76.9% to 83.7% with 25 chains at 2 thinking tokens) and never as much as
one more thinking token (98.2%), because many wrong chains
make the same mistake, and a vote cannot add computation that no chain did. It only wins back what
sampling lost: a single greedy chain already scores 84.1% there.

The numbers belong to these small models after 3,000 training steps. More blocks move the cliff (6 blocks reach 83.6% at 1 thinking token); width and longer training may too.

## Go deeper

- Jason Wei and others, _Chain-of-Thought Prompting Elicits Reasoning in Large Language Models_
  (2022), [arXiv:2201.11903](https://arxiv.org/abs/2201.11903).
- Xuezhi Wang and others, _Self-Consistency Improves Chain of Thought Reasoning in Language
  Models_ (2022), [arXiv:2203.11171](https://arxiv.org/abs/2203.11171).
- Guhao Feng and others, _Towards Revealing the Mystery behind Chain of Thought: A Theoretical
  Perspective_ (2023), [arXiv:2305.15408](https://arxiv.org/abs/2305.15408).
- Miles Turpin and others, _Language Models Don't Always Say What They Think_ (2023),
  [arXiv:2305.04388](https://arxiv.org/abs/2305.04388).
