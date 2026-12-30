# The math in depth

> Module 0, Start here · lesson 4, optional · [open the interactive page](https://xfloki.github.io/ai-inside-out/start-here/math-in-depth/)

Matrices and what they do to space, derivatives with their formula, and softmax. For when a later lesson leans on them. The ideas without the formulas are in [The math you need](../l02_math_you_need/).

![Five matrices move a grid in turn: a stretch, a rotation, a shear, a flip, and a squash that collapses the plane onto a line](../../../web/public/media/m00_start_here/l04_math_in_depth/matrix-playground.gif)

## What is here

| File | What it does |
| --- | --- |
| `matrices.py` | A matrix as a transformation: columns, determinant, rotation, scaling, shear, composition |
| `derivatives.py` | Slope of a secant line, numerical derivative, gradient of a function of two inputs |
| `softmax.py` | Softmax, expected value, surprise |
| `with_libraries.py` | The same in one line of NumPy each; softmax and derivatives from PyTorch |
| `export.py` | Writes the data the page shows to `web/public/data/m00_start_here/l04_math_in_depth/` |
| `test_math_in_depth.py` | Every function checked against a value you can compute by hand |

## Run it

```bash
uv run python -m lessons.m00_start_here.l04_math_in_depth.matrices       # demo, one per topic
uv run python -m lessons.m00_start_here.l04_math_in_depth.derivatives
uv run python -m lessons.m00_start_here.l04_math_in_depth.softmax
uv run python -m lessons.m00_start_here.l04_math_in_depth.with_libraries # NumPy and PyTorch
uv run python -m lessons.m00_start_here.l04_math_in_depth.export         # regenerate the page's data
uv run pytest lessons/m00_start_here/l04_math_in_depth                   # tests
```

Expected output of the `derivatives` demo:

```text
f(x) = x² at x = 1. Exact slope: 2
  slope of the line through x and x + 1    : 3.0000
  slope of the line through x and x + 0.5  : 2.5000
  slope of the line through x and x + 0.1  : 2.1000
  slope of the line through x and x + 0.01 : 2.0100
  slope of the line through x and x + 0.001: 2.0010
  numerical derivative: 2.000000

bowl(3, 0) = 12, gradient = [4. 8.]
one small step against the gradient -> [ 2.6 -0.8], bowl = 5.440
```

## How it works

- **Matrices.** A matrix moves every point of space at once. Its columns are where the basis
  arrows `(1, 0)` and `(0, 1)` land, and `M @ v` is "`v[0]` of the first column plus `v[1]` of the
  second". The determinant is the factor by which areas grow. A layer of a neural network is one
  such transformation plus a shift, followed by a nonlinear function.
- **Derivatives.** The derivative is the slope of a curve at a point. `derivatives.py` measures it
  by taking two nearby points and dividing rise by run, then does the same for each input of a
  function of two inputs to get the gradient. Training walks against the gradient of the loss.
- **Softmax.** It exponentiates every logit and divides by the total, so any list of numbers becomes
  positive numbers that add up to 1. `-log(p)` measures how surprising an outcome is, which is the
  loss used to train classifiers and language models.

## Go deeper

- 3Blue1Brown, _Essence of Linear Algebra_ (video series, 2016): the geometric view of matrices
  used in this lesson, in short animated episodes.
- Deisenroth, Faisal and Ong, _Mathematics for Machine Learning_ (2020), chapters 2, 3, 5 and 6:
  linear algebra, geometry, vector calculus and probability at the level the rest of the course assumes.
- Goodfellow, Bengio and Courville, _Deep Learning_ (2016), chapters 2 to 4: a compact reference
  for the notation you will meet in papers.
