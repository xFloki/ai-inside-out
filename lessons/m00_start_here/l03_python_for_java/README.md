# Python for Java readers

> Module 0, Start here · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/start-here/python-for-java/)

The Python of this course for someone who writes Java: slices, broadcasting, matrix products, comprehensions, modules and backward.

## What is here

| File | What it does |
|---|---|
| `idioms.py` | Every array expression of the page, the everyday idioms, and two traps |
| `Idioms.java` | The same expressions as plain Java loops and streams |
| `module.py` | `nn.Module` and `backward()` on a model with one weight |
| `export.py` | Writes the data the page shows to `web/public/data/m00_start_here/l03_python_for_java/` |
| `test_idioms.py` | Tests. One runs the Java file and compares every result with NumPy's |

## Run it

```bash
uv run python -m lessons.m00_start_here.l03_python_for_java.idioms     # every expression and its result
java lessons/m00_start_here/l03_python_for_java/Idioms.java            # the Java loops (Java 17 or newer)
uv run python -m lessons.m00_start_here.l03_python_for_java.module     # one training step
uv run python -m lessons.m00_start_here.l03_python_for_java.export     # regenerate the page's data
uv run pytest lessons/m00_start_here/l03_python_for_java               # tests
```

Expected output of `idioms`:

```text
x[1]                           (4,)     [4, 5, 6, 7]
x[:, 1]                        (3,)     [1, 5, 9]
x[:, -2:]                      (3, 2)   [[2, 3], [6, 7], [10, 11]]
x[1:, :2]                      (2, 2)   [[4, 5], [8, 9]]
x[x > 5]                       (6,)     [6, 7, 8, 9, 10, 11]
x.sum(axis=0)                  (4,)     [12, 15, 18, 21]
x.sum(axis=1)                  (3,)     [6, 22, 38]
x.sum(axis=1, keepdims=True)   (3, 1)   [[6], [22], [38]]
x.cumsum(axis=1)               (3, 4)   [[0, 1, 3, 6], [4, 9, 15, 22], [8, 17, 27, 38]]
x.T                            (4, 3)   [[0, 4, 8], [1, 5, 9], [2, 6, 10], [3, 7, 11]]
x.reshape(4, 3)                (4, 3)   [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11]]
x + b                          (3, 4)   [[10, 21, 32, 43], [14, 25, 36, 47], [18, 29, 40, 51]]
x + c                          ValueError: operands could not be broadcast together with shapes (3,4) (3,)
x + c[:, None]                 (3, 4)   [[100, 101, 102, 103], [204, 205, 206, 207], [308, 309, 310, 311]]
c[:, None] + b                 (3, 4)   [[110, 120, 130, 140], [210, 220, 230, 240], [310, 320, 330, 340]]
m * k                          (2, 2)   [[10, 40], [90, 160]]
m @ k                          (2, 2)   [[70, 100], [150, 220]]
after writing to a slice: (99, 0)
perfect guess, wrong shape: loss 1.33, error shape (3, 3)
```

Expected output of `module`:

```text
loss 16.00, w after one step 2.24, loss with that w 10.76
grad after one backward: -24, after a second without zero_grad: -48
```

## How it works

An array expression is a set of loops that you do not see. `idioms.py` lists 17 of them, each with
the function that runs it, and `Idioms.java` writes the same loops out by hand.

To draw which input entries a result entry comes from, `sources()` does not parse the expression. It
runs an experiment: nudge one input entry, run the expression again, and note which results moved.
That works for a slice, a sum, a broadcast and a matrix product alike.

`module.py` trains one weight for one step with numbers you can check by hand. With `w = 2`, input 3
and target 10, the loss is (2 · 3 − 10)² = 16 and its slope is 2 · (6 − 10) · 3 = −24.

## Go deeper

- NumPy documentation, [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html).
- PyTorch documentation, [Modules](https://docs.pytorch.org/docs/stable/notes/modules.html).
- NumPy documentation, [Copies and views](https://numpy.org/doc/stable/user/basics.copies.html).
- Python documentation, [The Python Tutorial](https://docs.python.org/3/tutorial/), sections 4 and 5.
