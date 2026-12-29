# Q-learning

Module 10, lesson 1 · [Read it on the site](https://xfloki.github.io/ai-inside-out/reinforcement-learning/q-learning/)

An agent plays a small dungeon 400 times. Nobody tells it the rules. It keeps a table with one
number per cell and direction, corrects one number after every move, and ends up walking straight to
the big chest. You also see why it needs random moves, and why they should fade.

![An agent fills in its table of values while it learns the dungeon](../../../web/public/media/m10_reinforcement_learning/l01_q_learning/dungeon-agent.gif)

## What is here

| File                 | What it does                                                                                   |
| -------------------- | ---------------------------------------------------------------------------------------------- |
| `gridworld.py`       | The level: walls, lava, two chests, and one function that plays a move.                        |
| `q_learning.py`      | Epsilon-greedy choice, the update, the training loop and the learned route. Start here.        |
| `with_pytorch.py`    | The same update as a PyTorch training step, and the network that replaces the table in a DQN.  |
| `demo.py`            | Prints the run below.                                                                          |
| `export.py`          | Writes `run.json` and `exploration.json`, the data the interactive page shows.                 |
| `test_q_learning.py` | The worked example, the true values, the effect of exploration, agreement with PyTorch.        |

## Run it

From the repository root:

```bash
uv run python -m lessons.m10_reinforcement_learning.l01_q_learning.demo     # watch it learn
uv run python -m lessons.m10_reinforcement_learning.l01_q_learning.export   # regenerate the page's data
uv run pytest lessons/m10_reinforcement_learning/l01_q_learning             # tests
```

The demo and the tests take a few seconds on a laptop CPU, the export about half a minute. Nothing
is downloaded.

Expected output of the demo (`S` start, `#` wall, `L` lava, `c` chest worth 1, `C` chest worth 10):

```text
The level:
  S # L . . . . .
  . . . . c L . .
  . . # . . . . #
  . . . . . . # L
  . . . . . C # L

   games  average reward  average moves
   1-50            1.70           51.7
  51-100           7.12           33.0
 101-150           8.54           30.6
 151-200           8.80           18.4
 201-250           9.70           16.4
 251-300           9.82           12.3
 301-350          10.00           11.2
 351-400          10.00            9.5

What it learned (value of the start cell: 4.30):
  v # L v < < . .
  > v > v c L v .
  > v # v v < < #
  > > > v v v # L
  > > > > > C # L

It walks 9 moves and opens chest 'C'.
```

## How it works

`Q[s, a]` is the reward the agent expects if it does `a` in cell `s` and plays well afterward. After
every move one number changes:

```text
target  = reward + gamma * best value of the cell it reached      (only the reward, if the game ended)
Q[s, a] = Q[s, a] + alpha * (target - Q[s, a])
```

Three things to notice:

- **The value of the start is 4.30, and you can check it by hand.** The big chest is nine moves
  away, so its 10 points are discounted eight times: 10 · 0.9⁸ = 4.30.
- **Without random moves the agent settles for less.** Of 60 agents that never explore, 6 end up at
  the big chest. 33 of the other 54 opened it at least once, but they keep
  the chest whose trail of values reached the start first, and the small one is nearer.
- **Random moves have to fade.** Agents that always move at random learn the route perfectly and
  earn almost nothing. When the share of random moves fades from 100% to 0%, all 60 learn the route
  and earn 10 points a game by the end.

## Go deeper

- Richard Sutton and Andrew Barto, _Reinforcement Learning: An Introduction_, second edition (2018),
  [PDF](https://www.andrew.cmu.edu/course/10-703/textbook/BartoSutton.pdf). Chapter 6 covers
  Q-learning.
- Christopher Watkins and Peter Dayan, _Q-learning_ (1992),
  [doi:10.1007/BF00992698](https://www.doi.org/10.1007/BF00992698). The proof of convergence.
- Google Research, [_From Pixels to Actions_](https://research.google/blog/from-pixels-to-actions-human-level-control-through-deep-reinforcement-learning/)
  (2015). The deep Q-network that played 49 Atari games.
- Jack Clark and Dario Amodei, [_Faulty Reward Functions in the Wild_](https://openai.com/index/faulty-reward-functions/),
  OpenAI (2016). The boat that preferred going in circles.
