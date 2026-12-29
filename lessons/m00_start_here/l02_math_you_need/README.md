# The math you need

> Module 0, Start here · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/start-here/math-you-need/)

Vectors, the dot product, matrices as transformations, derivatives as slopes, and probability distributions.

![Five matrices move a grid in turn: a stretch, a rotation, a shear, a flip, and a squash that collapses the plane onto a line](../../../web/public/media/m00_start_here/l02_math_you_need/matrix-playground.gif)

## What is here

| File                | What it does                                                                              |
| ------------------- | ----------------------------------------------------------------------------------------- |
| `vectors.py`        | Dot product (by hand and with NumPy), length, cosine similarity, angle, projection        |
| `matrices.py`       | A matrix as a transformation: columns, determinant, rotation, scaling, shear, composition |
| `derivatives.py`    | Slope of a secant line, numerical derivative, gradient of a function of two inputs        |
| `probability.py`    | Softmax, sampling, frequencies, expected value, surprise                                  |
| `with_libraries.py` | The linear algebra in one line of NumPy each; softmax and derivatives from PyTorch      |
| `export.py`         | Writes the data the page shows to `web/public/data/m00_start_here/l02_math_you_need/`     |
| `test_math.py`      | Every function checked against a value you can compute by hand                            |

## Run it

```bash
uv run python -m lessons.m00_start_here.l02_math_you_need.vectors       # demo, one per topic
uv run python -m lessons.m00_start_here.l02_math_you_need.matrices
uv run python -m lessons.m00_start_here.l02_math_you_need.derivatives
uv run python -m lessons.m00_start_here.l02_math_you_need.probability
uv run python -m lessons.m00_start_here.l02_math_you_need.with_libraries  # NumPy and PyTorch
uv run python -m lessons.m00_start_here.l02_math_you_need.export        # regenerate the page's data
uv run pytest lessons/m00_start_here/l02_math_you_need                  # tests
```

Expected output of the `vectors` demo:

```text
a = [3. 1.], b = [1. 3.]
a + b = [4. 4.]      2 * a = [6. 2.]
a · b = 3*1 + 1*3 = 6   (NumPy: 6)
|a| = 3.162   |b| = 3.162
cosine similarity = 0.600   angle = 53.1°
projection of a onto b = [0.6 1.8]
```

## How it works

Four ideas carry almost all of the math in this course, and each one is a few lines of NumPy.

- **Vectors and the dot product.** A vector is a list of numbers. The dot product multiplies
  matching entries and adds them up: `a·b = Σ aᵢbᵢ`. It is large when two vectors point the same
  way, zero when they are at right angles and negative when they oppose. This is the comparison
  inside attention. Dividing by both lengths gives the cosine similarity, the comparison used to
  search embeddings.
- **Matrices.** A matrix moves every point of space at once. Its columns are where the basis
  arrows `(1, 0)` and `(0, 1)` land, and `M @ v` is "`v[0]` of the first column plus `v[1]` of the
  second". The determinant is the factor by which areas grow. A layer of a neural network is one
  such transformation plus a shift, followed by a nonlinear function.
- **Derivatives.** The derivative is the slope of a curve at a point. `derivatives.py` measures it
  by taking two nearby points and dividing rise by run, then does the same for each input of a
  function of two inputs to get the gradient. Training walks against the gradient of the loss.
- **Probability.** A model answers with a distribution: one probability per option, adding up to 1.
  Softmax turns any list of numbers (logits) into such a distribution. Sampling from it many times gives
  frequencies that approach the probabilities, and `-log(p)` measures how surprising an outcome is,
  which is the loss used to train classifiers and language models.

## Go deeper

- 3Blue1Brown, _Essence of Linear Algebra_ (video series, 2016): the geometric view of matrices
  used in this lesson, in short animated episodes.
- Deisenroth, Faisal and Ong, _Mathematics for Machine Learning_ (2020), chapters 2, 3, 5 and 6:
  linear algebra, geometry, vector calculus and probability at the level the rest of the course assumes.
- Goodfellow, Bengio and Courville, _Deep Learning_ (2016), chapters 2 to 4: a compact reference
  for the notation you will meet in papers.
