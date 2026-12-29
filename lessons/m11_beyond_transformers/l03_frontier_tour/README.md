# A tour of the frontier

> Module 11, Beyond transformers · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/beyond-transformers/frontier-tour/)

Three ideas that do not bet on size: small recursive models, JEPA and graph neural networks. The
code builds the first one, a network of 5,977 parameters that finds its way out of a maze by
improving its own answer.

## What is here

| File                    | What it does                                                                  |
| ----------------------- | ----------------------------------------------------------------------------- |
| `recursive.py`          | The recursive model. Start here.                                              |
| `maze.py`               | Mazes with one route, and the classic way to find it.                         |
| `train.py`              | Trains on 11 × 11 mazes and tests on bigger ones (a few minutes).             |
| `graph.py`              | Message passing, the core of a graph neural network, in one function.         |
| `with_pytorch.py`       | Message passing with a sparse matrix, for graphs too large for a table.       |
| `export.py`             | Writes `mazes.json` and `accuracy.json`.                                      |
| `test_frontier_tour.py` | Routes are unbroken, one round sees three cells away, more rounds solve more. |

## Run it

From the repository root:

```bash
uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.recursive   # solve one maze
uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.graph   # news traveling along a chain
uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.with_pytorch   # a ring of 100,000 nodes
uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.train   # train it again
uv run python -m lessons.m11_beyond_transformers.l03_frontier_tour.export   # regenerate the page's data
uv run pytest lessons/m11_beyond_transformers/l03_frontier_tour   # tests
```

The trained weights are in the repository, so the demo is instant.

Expected output of `recursive` (the first of its three pictures):

```text
after round 1: 26 cells wrong
##############################
##      ##        .   .   S ##
######  ##########  ######. ##
##      ##  . . . . ##. . . ##
##  ######  ##########. ######
##  ##      ##      ##    . ##
##  ######  ######  ######. ##
##    .     ##E .       ##  ##
##############. ##########  ##
##  ##  . . . . ##  .   .   ##
##  ##. ######  ##. ##########
##  ##      ##  ##. . . ##  ##
##  ######  ##  ######. ##  ##
##          ##        .     ##
##############################
```

And of `graph`:

```text
after 0 rounds: [1. 0. 0. 0.]
after 1 rounds: [0.5  0.33 0.   0.  ]
after 2 rounds: [0.42 0.28 0.11 0.  ]
after 3 rounds: [0.35 0.27 0.13 0.06]
```

## How it works

The model keeps the maze `x`, its answer `y` and a scratchpad `z`. One round updates `z` twice
from all three, then rewrites `y`. The same small convolutional network does every update, and
each use of it lets a cell see one cell further. (Its normalization also averages over the whole
grid, but that carries no detail about where things are.)

Training uses 11 × 11 mazes and between 3 and 10 rounds, and grades only the last three answers.
At test time you can allow more rounds:

| Maze    | 10 rounds | 60 rounds |
| ------- | --------- | --------- |
| 11 × 11 | 99%       | 97%       |
| 15 × 15 | 75%       | 84%       |
| 21 × 21 | 14%       | 60%       |

The share counts a maze only if every cell is right. More time helps on mazes the model never
trained on, up to a point. Long routes are that point: on 600 other 21 × 21 mazes, routes of up
to 20 cells reach 84% at round 60, and routes over 60 cells 33%, with no change at round 200.

This is a miniature of the Tiny Recursive Model, which has 5 to 7 million parameters and works
on sudokus, larger mazes and ARC-AGI puzzles. JEPA is explained on the page, without code.

## Go deeper

- Alexia Jolicoeur-Martineau, _Less is More: Recursive Reasoning with Tiny Networks_ (2025),
  [arXiv:2510.04871](https://arxiv.org/abs/2510.04871).
- Mido Assran and others, _V-JEPA 2_ (2025), [arXiv:2506.09985](https://arxiv.org/abs/2506.09985).
- Randall Balestriero and Yann LeCun, _LeJEPA_ (2025),
  [arXiv:2511.08544](https://arxiv.org/abs/2511.08544).
- Remi Lam and others, _GraphCast_ (2022), [arXiv:2212.12794](https://arxiv.org/abs/2212.12794).
