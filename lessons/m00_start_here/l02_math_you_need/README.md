# The math you need

> Module 0, Start here · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/start-here/math-you-need/)

Three ideas and almost no formulas: a list of numbers can stand for a thing, a slope says which way is down, and probabilities share out one whole.

## What is here

| File | What it does |
| --- | --- |
| `vectors.py` | Dot product (by hand and with NumPy), length, cosine similarity, angle, projection |
| `slopes.py` | The slope at a point, one step down, and a walk to the bottom of a valley |
| `probability.py` | Softmax, sampling, and the share of the draws that each option gets |
| `export.py` | Writes the data the page shows to `web/public/data/m00_start_here/l02_math_you_need/` |
| `test_math.py` | Every function checked against a value you can compute by hand |

## Run it

```bash
uv run python -m lessons.m00_start_here.l02_math_you_need.vectors       # demo, one per topic
uv run python -m lessons.m00_start_here.l02_math_you_need.slopes
uv run python -m lessons.m00_start_here.l02_math_you_need.probability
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

- **Vectors and the dot product.** A vector is a list of numbers. The dot product multiplies
  matching entries and adds them up. It is large when two vectors point the same way, zero when they
  are at right angles and negative when they oppose. Dividing by both lengths gives the cosine
  similarity, which only looks at the direction.
- **Slopes.** `slope` looks a little to both sides of a point and compares the heights. `step_down`
  moves against the slope, which is what training does with every number of a model.
- **Probabilities.** Softmax turns a list of numbers into shares that add up to 1. Drawing from them
  many times gives frequencies that approach those shares.

Matrices, derivatives with their formula and softmax in detail are in
[The math in depth](../l04_math_in_depth/).

## Go deeper

- 3Blue1Brown, _Essence of Linear Algebra_ (video series, 2016): vectors and matrices as pictures
  that move, in short episodes.
