# Classification

> Module 1, Learning from data · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/learning-from-data/classification/)

You train a classifier on 2D points from scratch and see why a confident wrong answer costs so much,
and why a straight boundary cannot separate a ring from its center.

## What is here

| File               | What it does                                                                                   |
| ------------------ | ---------------------------------------------------------------------------------------------- |
| `logistic.py`      | Logistic regression from scratch: sigmoid, cross-entropy, its gradient, and gradient descent   |
| `with_sklearn.py`  | The same model with scikit-learn, to compare the weights                                       |
| `export.py`        | Writes the data the page shows to `web/public/data/m01_learning_from_data/l02_classification/` |
| `test_logistic.py` | Hand-computed values, a finite-difference gradient check, agreement with scikit-learn          |

## Run it

```bash
uv run python -m lessons.m01_learning_from_data.l02_classification.logistic       # demo
uv run python -m lessons.m01_learning_from_data.l02_classification.with_sklearn   # compare with a library
uv run python -m lessons.m01_learning_from_data.l02_classification.export         # regenerate the page's data
uv run pytest lessons/m01_learning_from_data/l02_classification                   # tests
```

Expected output of the demo:

```text
blobs    loss 0.693 -> 0.066   accuracy 50% -> 98%   w = [+5.17, +5.64], b = +0.21
moons    loss 0.693 -> 0.293   accuracy 50% -> 85%   w = [+1.94, -5.44], b = -0.08
circles  loss 0.693 -> 0.676   accuracy 50% -> 59%   w = [+0.50, -0.65], b = -0.08
```

## How it works

A classifier answers a yes/no question about each point. Logistic regression does it in three steps.

1. **Logit.** Compute the logit `z = w·x + b`, the same weighted sum as linear regression. The
   points where `z = 0` form a straight line, the decision boundary. `z` is positive on one side
   and negative on the other, and grows with the distance from the line.
2. **Squash.** The sigmoid `σ(z) = 1 / (1 + e^(-z))` turns the logit into a probability between 0
   and 1. On the boundary it is exactly 0.5.
3. **Learn.** The loss is the cross-entropy, the average of `-log(p of the true class)`. A
   confident right answer costs almost nothing, and a confident wrong answer costs a lot. Its
   gradient is as simple as the one of linear regression: `Xᵀ(p - y) / n` for the weights and
   `mean(p - y)` for the bias. Gradient descent starts at `w = 0`, where every prediction is 0.5
   and the loss is `log 2 ≈ 0.693`, and walks downhill.

The demo trains on three toy datasets. Two blobs are almost separable, so the line ends up between
them. Two interleaved moons are only partly separable: a straight line gets 85% of the points. One
ring inside another cannot be split by any straight line, and the model stays near a coin flip.
That failure is the reason the next module stacks many of these units into a neural network.

`cross_entropy_from_logits` computes the same loss without ever forming `p`, which is how
libraries avoid `log(0)`.

## Go deeper

- Cox, _The Regression Analysis of Binary Sequences_ (1958): an early and influential statistical
  treatment of this model. Berkson had introduced the logit model in 1944.
- Murphy, _Probabilistic Machine Learning: An Introduction_ (2022), chapter 10: the full
  treatment, including more than two classes, where the sigmoid becomes the softmax.
- Guo et al., _On Calibration of Modern Neural Networks_ (2017): what it means for a predicted
  probability to be trustworthy, and how to measure it.
