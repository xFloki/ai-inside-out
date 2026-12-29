# Linear regression

You fit a straight line, `ŷ = w·x + b`, to 20 noisy points. The line has two knobs: `w` (its
slope) and `b` (its height at x = 0). The mean squared error turns "how wrong is this line?" into
one number, the loss. Its gradient says which way to turn each knob to make that number smaller,
and gradient descent turns them a little, 60 times, from a bad first guess (`w = -2, b = 2`) to
the best line. A closed-form solution gives the exact answer to check against. You also see what
the learning rate does: too small and you run out of steps, too large and every step lands
farther away than the last. Everything is NumPy, about 55 lines of code once you take out the
comments, and the same fit is then repeated with scikit-learn and PyTorch.

![Gradient descent finding the line](../../../web/public/media/m01_learning_from_data/l01_linear_regression/gradient-descent.gif)

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/learning-from-data/linear-regression/>

## Run it

From the repository root:

```bash
uv run python -m lessons.m01_learning_from_data.l01_linear_regression.demo     # watch it learn
uv run python -m lessons.m01_learning_from_data.l01_linear_regression.export   # regenerate the page's data
uv run pytest lessons/m01_learning_from_data/l01_linear_regression             # the tests
```

Each command takes a few seconds on a laptop CPU. Nothing is downloaded.

## Expected output

The demo prints exactly this (the data is seeded, and a test compares this block with the real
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

## Files

| File                        | What it is                                                                       |
| --------------------------- | -------------------------------------------------------------------------------- |
| `linear_regression.py`      | The model, the loss, its gradients and the closed-form solution. Start here.     |
| `gradient_descent.py`       | The update loop, and the largest learning rate that still converges.             |
| `data.py`                   | The toy dataset: points scattered around a line you know.                        |
| `with_libraries.py`         | The same fit with scikit-learn and with PyTorch autograd.                        |
| `demo.py`                   | Prints the run above.                                                            |
| `export.py`                 | Writes `run.json` and `lr_sweep.json`, the data the interactive page shows.      |
| `test_linear_regression.py` | Gradients against finite differences, convergence, agreement with the libraries. |

## What to notice

- **Two roads, one answer, and it is not the "true" one.** Gradient descent and the closed form
  both end at `w = 0.7414, b = 0.5278`. The data was generated with 0.8 and 0.5. The model
  recovers the line that fits these 20 noisy points best, which is not the line that made them.
  The loss also stops at 0.0719, not at 0: that is the noise, which no straight line can explain.
- **Fast, then slow.** The first 10 steps take the loss from 14.29 to 0.11. The next 10 only take
  it from 0.11 to 0.07. Nothing changed in the algorithm: the gradient shrinks as the bottom gets
  closer, so the steps shrink with it.
- **The learning rate has a hard limit, and you can compute it.** For this data it is 0.6025. At
  0.02, 40 steps are not enough. At 0.55 every step jumps over the best `w` and still lands
  closer. At 0.65, just 8% past the limit, the loss is over a million after 40 steps.

## Go deeper

The [interactive lesson](https://xfloki.github.io/ai-inside-out/learning-from-data/linear-regression/)
lets you drag the points, watch the ball roll down the loss surface and push the learning rate
past the limit yourself. It also explains where the gradient formulas and the limit come from.
