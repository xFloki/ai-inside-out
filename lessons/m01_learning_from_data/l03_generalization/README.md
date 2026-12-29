# Generalization

> Module 1, Learning from data · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/learning-from-data/generalization/)

You fit polynomials of degree 0 to 14 to 15 noisy points and see why the training error cannot tell
you which one to keep, and what can.

![A polynomial fitted to 15 points as its degree rises from 0 to 14: the training error keeps falling while the validation error turns and climbs](../../../web/public/media/m01_learning_from_data/l03_generalization/fit-explorer.gif)

## What is here

| File                     | What it does                                                                                   |
| ------------------------ | ---------------------------------------------------------------------------------------------- |
| `polyfit.py`             | Polynomial regression with ridge regularization, a validation curve, and model selection       |
| `bias_variance.py`       | Refits each model on 200 replays of the training set to measure bias² and variance             |
| `with_sklearn.py`        | The same fit with `PolynomialFeatures` and `Ridge`                                             |
| `export.py`              | Writes the data the page shows to `web/public/data/m01_learning_from_data/l03_generalization/` |
| `test_generalization.py` | Hand-computed values, the shape of the curves, agreement with scikit-learn                     |

## Run it

```bash
uv run python -m lessons.m01_learning_from_data.l03_generalization.polyfit         # demo
uv run python -m lessons.m01_learning_from_data.l03_generalization.bias_variance   # bias and variance per degree
uv run python -m lessons.m01_learning_from_data.l03_generalization.with_sklearn    # compare with a library
uv run python -m lessons.m01_learning_from_data.l03_generalization.export          # regenerate the page's data
uv run pytest lessons/m01_learning_from_data/l03_generalization                    # tests
```

Expected output of the demo:

```text
degree   train MSE   validation MSE
     0      0.3278           0.4433
     1      0.1540           0.1757
     2      0.1540           0.1757
     3      0.0544           0.0452
     4      0.0541           0.0450  <- lowest validation error
     5      0.0535           0.0480
     6      0.0512           0.0503
     7      0.0483           0.0484
     8      0.0435           0.0668
     9      0.0387           0.0753
    10      0.0385           0.0751
    11      0.0332           0.4175
    12      0.0326           0.2371
    13      0.0295          22.7820
    14      0.0000         625.1427

Degree 14 with a penalty on large weights:
  lam = 0        train 0.0000   validation   625.1427   largest |w|     177483.9
  lam = 1e-06    train 0.0367   validation     0.1164   largest |w|         71.2
  lam = 0.001    train 0.0481   validation     0.0488   largest |w|          2.1
  lam = 1        train 0.0935   validation     0.1393   largest |w|          0.7
  lam = 100      train 0.3031   validation     0.4140   largest |w|          0.0

Selected on validation: degree 4, lam 0 (validation 0.0450). Test error, measured once: 0.0966. The noise alone costs 0.0625.
```

## How it works

The data are 45 noisy samples of `sin(πx)`, dealt into 15 training, 15 validation and 15 test
points. A polynomial of degree `d` has `d + 1` weights and is fitted to the training points only.

- **Overfitting.** Training error can only go down as the degree grows. At degree 14 there is one
  weight per training point, the curve passes through all of them, and the training error is 0.
  Between the points the curve swings wildly: the validation error is 625.
- **Validation.** Points the fit never saw give an honest estimate of the error on new data. The
  validation curve is U-shaped, and its lowest point picks the degree.
- **Test.** Choosing by validation error makes that number optimistic, so the selected model is
  scored once on a third set that took no part in any decision.
- **Regularization.** Ridge regression minimizes `Σ(prediction − y)² + λ Σ wⱼ²`. The penalty makes
  large weights expensive, so the degree-14 curve calms down without removing any weight. Too
  large a `λ` flattens the curve and both errors rise again.
- **Bias and variance.** `bias_variance.py` replays the experiment 200 times with fresh noise.
  Simple models give nearly the same wrong curve every time (high bias, low variance). Flexible
  models are right on average and different every time (low bias, high variance). The expected
  error on new data is `bias² + variance + noise`.

## Go deeper

- Hastie, Tibshirani and Friedman, _The Elements of Statistical Learning_ (2nd edition, 2009),
  chapter 7: model assessment and selection, with the bias-variance decomposition and
  cross-validation in full.
- Hoerl and Kennard, _Ridge Regression: Biased Estimation for Nonorthogonal Problems_ (1970): the
  penalty used in this lesson, from the paper that named it.
- Belkin et al., _Reconciling Modern Machine-Learning Practice and the Classical Bias-Variance
  Trade-Off_ (2019): where the U stops being the whole story.
