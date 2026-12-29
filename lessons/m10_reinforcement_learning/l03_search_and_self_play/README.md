# Search and self-play

Module 10, lesson 3 · [Read it on the site](https://xfloki.github.io/ai-inside-out/reinforcement-learning/search-and-self-play/)

You write Monte Carlo tree search for tic-tac-toe and watch it fall into a trap and climb out. Then
a player learns by playing only against itself, and you lend its judgment to the search. That is
the recipe of AlphaGo Zero, small enough to read in one sitting.

## What is here

| File                           | What it does                                                                           |
| ------------------------------ | -------------------------------------------------------------------------------------- |
| `tic_tac_toe.py`               | The rules, and a perfect player to test against.                                       |
| `mcts.py`                      | The tree, UCB, rollouts and the four parts of a simulation. Start here.                |
| `self_play.py`                 | A table of position values learned from self-play, and how it replaces the rollouts.    |
| `with_pytorch.py`              | A miniature AlphaZero network: one body, a policy and a value, and its loss.           |
| `demo.py`                      | Prints the run below.                                                                  |
| `export.py`                    | Writes `tree.json` and `self_play.json`, the data the interactive page shows.          |
| `test_search_and_self_play.py` | The rules, the UCB example, the trap, self-play getting better, the network learning.  |

## Run it

From the repository root:

```bash
uv run python -m lessons.m10_reinforcement_learning.l03_search_and_self_play.demo     # the trap
uv run python -m lessons.m10_reinforcement_learning.l03_search_and_self_play.export   # regenerate the page's data
uv run pytest lessons/m10_reinforcement_learning/l03_search_and_self_play             # tests
```

The demo and the tests take a few seconds on a laptop CPU, the export about 40 seconds on four
cores. Nothing is downloaded.

Expected output of the demo:

```text
O to move. Both free corners lose, all four edges hold the draw.

  X . .
  . O .
  . . X

simulations    visits per free cell (1 2 3 5 6 7)        choice
         10       2     2     2     1     1     2        corner
         20       4     5     2     3     3     3        corner
         40       7    10     6     5     7     5        corner
         80      14    19    10    11    15    11        corner
        150      31    28    19    18    21    33   bottom edge
        300      54    48    59    43    39    57     left edge
        500      88    76   105    68    58   105     left edge
```

## How it works

Each simulation walks down the tree by the UCB rule, adds one position if the game goes on, finishes the game with
random moves and reports the result to every position on the way back:

```text
UCB = average result + c * sqrt(ln(visits of the parent) / visits)
```

Three things to notice:

- **The corners look good to random players.** X's winning reply is rarely found by chance. With
  100 simulations the search still picks a losing corner in 34% of 200 tries. With 300 it is 3%.
- **Self-play learns without a teacher.** Averaged over 8 tables, a perfect player wins 87% of the
  games before training and 11% after 20,000 games of self-play.
- **Together they are better, up to a point.** With 30 simulations per move the search loses 49% of
  its games against a perfect player with random rollouts, and 11% with the learned values. At 300
  simulations both lose about 14%: the table calls every position it has not seen a draw. Give
  those their true value and the losses fall to about 4%.

## Go deeper

- David Silver and others, _Mastering the game of Go without human knowledge_ (2017),
  [PDF](https://rose-hulman.edu/class/cs/csse313/schedule/day17/AlphaGoZero.pdf).
- David Silver and others, _Mastering Chess and Shogi by Self-Play with a General Reinforcement
  Learning Algorithm_ (2017), [arXiv:1712.01815](https://arxiv.org/abs/1712.01815).
- Cameron Browne and others, _A Survey of Monte Carlo Tree Search Methods_ (2012),
  [PDF](https://turing.iimas.unam.mx/~luis/cursos/IA2022-1/lecturas/SurveyMCTS.pdf).
- DeepSeek-AI, _DeepSeek-R1_ (2025), [arXiv:2501.12948v1](https://arxiv.org/abs/2501.12948v1).
