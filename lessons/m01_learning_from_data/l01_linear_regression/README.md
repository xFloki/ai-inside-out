# Linear regression

> Module 1, Learning from data · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/learning-from-data/linear-regression/)

You fit a straight line to 20 noisy points with gradient descent, in NumPy, and check the result
against the exact answer. You also see what the learning rate does: too small and you run out of
steps, too large and every step lands farther away than the last.

![Gradient descent finding the line](../../../web/public/media/m01_learning_from_data/l01_linear_regression/gradient-descent.gif)

## What is here

| File                        | What it does                                                                     |
| --------------------------- | -------------------------------------------------------------------------------- |
| `linear_regression.py`      | The model, the loss, its gradients and the closed-form solution. Start here.     |
| `gradient_descent.py`       | The update loop, and the largest learning rate that still converges.             |
| `data.py`                   | The toy dataset: points scattered around a line you know.                        |
| `with_libraries.py`         | The same fit with scikit-learn and with PyTorch autograd.                        |
| `demo.py`                   | Prints the run below.                                                            |
| `export.py`                 | Writes `run.json` and `lr_sweep.json`, the data the interactive page shows.      |
| `test_linear_regression.py` | Gradients against finite differences, convergence, agreement with the libraries. |

The two core files hold about 60 lines of code once you take out comments, docstrings and blank
lines.

## Run it

From the repository root:

```bash
uv run python -m lessons.m01_learning_from_data.l01_linear_regression.demo     # watch it learn
uv run python -m lessons.m01_learning_from_data.l01_linear_regression.export   # regenerate the page's data
uv run pytest lessons/m01_learning_from_data/l01_linear_regression             # tests
```

Each command takes a few seconds on a laptop CPU. Nothing is downloaded.

Expected output of the demo (the data is seeded, and a test compares this block with the real
output):

```text
Dataset: 20 points from y = 0.8·x + 0.5 plus noise
Closed form: w = 0.7414, b = 0.5278, loss = 0.0719

Gradient descent from w = -2.0, b = 2.0 with lr = 0.1
step        w        b      loss
   0  -2.0000   2.0000   14.2854
  10   0.6815   0.7051    0.1083
  20   0.7391   0.5473    0.0723
  30   0.7413   0.5299    0.0719
  40   0.7414   0.5280    0.0719
  50   0.7414   0.5278    0.0719
  60   0.7414   0.5278    0.0719

Loss after 40 steps (this data is stable below lr = 0.6025)
lr = 0.02  too small    loss = 0.2266
lr = 0.10  about right  loss = 0.0719
lr = 0.55  oscillating  loss = 0.0719
lr = 0.65  diverging    loss = 1,380,429.5124
```

## How it works

The model is a line, `ŷ = w·x + b`, with two knobs: `w` is its slope and `b` is its height at
x = 0. `mse_loss` turns "how wrong is this line?" into one number, the mean of the squared
errors. `gradients` returns the slope of that number along each knob, and `gradient_descent`
repeats one update from a bad first guess (`w = -2, b = 2`):

```text
w ← w − lr · mean(2 · error · x)
b ← b − lr · mean(2 · error)          where error = ŷ − y
```

Three things to notice in the output above:

- **Two roads, one answer, and it is not the "true" one.** Gradient descent and
  `fit_closed_form` both end at `w = 0.7414, b = 0.5278`. The data was generated with 0.8 and
  0.5. The model recovers the line that fits these 20 noisy points best, which is not the line
  that made them. The loss stops at 0.0719, not at 0: that is the noise, which no straight line
  can explain.
- **Fast, then slow.** The first 10 steps take the loss from 14.29 to 0.11. The next 10 only take
  it from 0.11 to 0.07. The gradient shrinks as the bottom gets closer, so the steps shrink too.
- **The learning rate has a hard limit, and you can compute it.** `stable_learning_rate_limit`
  returns 2 divided by the largest curvature of the loss, 0.6025 for this data. At 0.02, 40
  steps are not enough. At 0.55 every step jumps over the best `w` and still lands closer. At
  0.65, 8% past the limit, the loss is over a million after 40 steps.

The page explains where the gradient formulas and the limit come from.

## Go deeper

- Sebastian Ruder, _An overview of gradient descent optimization algorithms_ (2016),
  [arXiv:1609.04747](https://arxiv.org/abs/1609.04747). What changes when the data is too large
  to use all of it in every step, and the variants (momentum, Adam) that later lessons build on.
- Gabriel Goh, _Why Momentum Really Works_, Distill (2017),
  [distill.pub/2017/momentum](https://distill.pub/2017/momentum/). Its first sections analyze
  plain gradient descent on a bowl like this one and derive the 2 / λ limit.
- Ian Goodfellow, Yoshua Bengio and Aaron Courville, _Deep Learning_ (2016), section 4.3,
  "Gradient-Based Optimization", free at [deeplearningbook.org](https://www.deeplearningbook.org/).
  The same idea stated for any number of knobs.
