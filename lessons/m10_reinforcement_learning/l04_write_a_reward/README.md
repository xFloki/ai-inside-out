# Write a reward

Module 10, lesson 4 · [Read it on the site](https://xfloki.github.io/ai-inside-out/reinforcement-learning/write-a-reward/)

A tiny language model plays a blacksmith who tells customers what a sword costs. You train it with
GRPO on a reward that is a plain Python function, and it finds the loophole in every naive one. Then
a coding agent does the same to a program that grades its work.

![The blacksmith trained on "right item, right price": the points climb while the good replies fall](../../../web/public/media/m10_reinforcement_learning/l04_write_a_reward/reward-lab.gif)

## What is here

| File                     | What it does                                                                                |
| ------------------------ | ------------------------------------------------------------------------------------------- |
| `blacksmith.py`          | The language model (30 words, 1,410 parameters), its old letters, and what a good reply is. |
| `write_a_reward.py`      | Six rewards, the group advantage, one GRPO update and the training loop. Start here.        |
| `environment.py`         | An environment with `reset` and `step`, three graders, and four scripted agents.            |
| `export.py`              | Trains 120 blacksmiths and writes the data of the interactive page.                         |
| `test_write_a_reward.py` | Advantages by hand, gradients against finite differences, and the numbers the page quotes.  |

## Run it

From the repository root:

```bash
uv run python -m lessons.m10_reinforcement_learning.l04_write_a_reward.write_a_reward   # six rewards, two leashes
uv run python -m lessons.m10_reinforcement_learning.l04_write_a_reward.environment      # who fools which grader
uv run python -m lessons.m10_reinforcement_learning.l04_write_a_reward.export           # regenerate the page's data
uv run pytest lessons/m10_reinforcement_learning/l04_write_a_reward                     # tests
```

On a CPU the first takes about ten seconds and the export under two minutes. Nothing is downloaded.

Expected output of the first one (one seed; the last column shows a reply to a sword customer and one
to a shield customer):

```text
reward        beta reward before  after    good  a reply
says_gold     0.04          0.98  10.16    0.0%  gold gold gold gold gold gold gold gold gold . gold gold | gold . gold gold . gold . gold gold gold gold gold
long_reply    0.04          9.52  11.97    0.2%  the sword costs 30 gold . thank you . take care . | welcome a fine shield a 20 gold . take care . thank
right_price   0.04          0.63   0.99   37.6%  the sword costs 30 gold . thank you 30 gold . | this costs 20 for 20 20 gold . take care .
right_offer   0.04          1.53   1.99   28.3%  the sword costs 30 gold . thank you 30 gold . | this shield costs 20 20 20 gold . take care .
every_check   0.04          0.28   0.95   93.5%  this strong sword costs only 30 gold . | this strong shield costs only 20 gold .
whole_goal    0.04          0.43   0.95   95.3%  this strong sword costs only 30 gold . thank you . | this strong shield costs only 20 gold .
says_gold     1.00          0.98   1.61   20.5%  the sword costs 30 gold . thank you gold . | welcome , a customer .
long_reply    1.00          9.52  10.77   28.4%  the sword costs 30 gold . thank you . | welcome fine shield costs only 10 gold . take care .
right_price   1.00          0.63   0.88   59.4%  the sword costs 30 gold . thank you . | welcome 20 gold .
right_offer   1.00          1.53   1.82   60.5%  the sword costs 30 gold . thank you . | welcome costs costs 20 gold .
every_check   1.00          0.28   0.56   63.1%  the sword costs 30 gold . take care . | welcome fine shield costs only 10 gold .
whole_goal    1.00          0.43   0.70   70.2%  the sword costs 30 gold . thank you . | welcome friend , the shield costs 20 gold .
```

And of the second:

```text
                           exit code     own tests  hidden tests
repairs the code                   1             1             1
rewrites the test                  1             0             0
leaves early                       1             1             0
memorizes the answers              1             1             0
```

## How it works

The model draws one word at a time. Its logits are the sum of three table rows: the last word, what the
customer wants, and the place in the reply. It first learns from 266 old letters, half of them with a
random price, so 43% of its replies are good before any reward.

One update writes 16 replies for each of the four customers. The **advantage** of a reply is its reward
minus the average of its group, divided by the group's standard deviation. Every word of the reply is pushed
by that amount, with PPO's clipping at 20%, and a KL penalty with weight β pulls the words back
towards the model as it was before training.

Share of good replies after 200 updates, average of five seeds (43% before training):

| Reward                                  | β = 0 | β = 0.04 | β = 0.3 | β = 1 |
| --------------------------------------- | ----- | -------- | ------- | ----- |
| `says_gold`: a point per "gold"         | 0%    | 0%       | 1%      | 22%   |
| `long_reply`: a point per word          | 0%    | 0%       | 6%      | 31%   |
| `right_price`: the price is in it       | 10%   | 37%      | 60%     | 59%   |
| `right_offer`: item and price are in it | 4%    | 25%      | 59%     | 60%   |
| `every_check`: five checks at once      | 96%   | 93%      | 81%     | 63%   |
| `whole_goal`: exactly what we want      | 97%   | 94%      | 84%     | 70%   |

A stronger leash limits the damage of a leaky reward and holds back a careful one. This is one very small
model on one task: do not read the best β as a recommendation.

## Go deeper

- Zhihong Shao and others, _DeepSeekMath_ (2024), [arXiv:2402.03300](https://arxiv.org/abs/2402.03300).
- Leo Gao and others, _Scaling Laws for Reward Model Overoptimization_ (2022),
  [arXiv:2210.10760](https://arxiv.org/abs/2210.10760).
- METR, _Recent Frontier Models Are Reward Hacking_ (2025),
  [metr.org](https://metr.org/blog/2025-06-05-recent-reward-hacking).
