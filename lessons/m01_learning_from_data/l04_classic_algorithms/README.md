# Classic algorithms

> Module 1, Learning from data · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/learning-from-data/classic-algorithms/)

You write k-NN, a decision tree, a random forest, k-means and PCA from scratch, check them against
scikit-learn, and compare seven models on a real table, where one of the simplest comes first.

## What is here

| File                         | What it does                                                                                        |
| ---------------------------- | --------------------------------------------------------------------------------------------------- |
| `data.py`                    | Two noisy moons for the classifiers, four unlabeled groups for k-means                              |
| `neighbors.py`               | k-nearest neighbors in four lines                                                                   |
| `tree.py`                    | Gini impurity, the best split, a recursive tree, and a random forest                                |
| `kmeans.py`                  | The two steps of k-means, recording every state                                                     |
| `pca.py`                     | PCA through the singular value decomposition, tried on 8 × 8 digits                                 |
| `with_sklearn.py`            | Seven models on the breast cancer table that ships with scikit-learn                                |
| `export.py`                  | Writes the data the page shows to `web/public/data/m01_learning_from_data/l04_classic_algorithms/`   |
| `test_classic_algorithms.py` | Hand-computed values, agreement with scikit-learn, and the claims the page makes                    |

## Run it

```bash
uv run python -m lessons.m01_learning_from_data.l04_classic_algorithms.tree           # tree and forest
uv run python -m lessons.m01_learning_from_data.l04_classic_algorithms.neighbors      # k-NN
uv run python -m lessons.m01_learning_from_data.l04_classic_algorithms.kmeans         # eight random starts
uv run python -m lessons.m01_learning_from_data.l04_classic_algorithms.pca            # digits, compressed
uv run python -m lessons.m01_learning_from_data.l04_classic_algorithms.with_sklearn   # the comparison
uv run python -m lessons.m01_learning_from_data.l04_classic_algorithms.export         # regenerate the page's data (under a minute)
uv run pytest lessons/m01_learning_from_data/l04_classic_algorithms                   # tests
```

Expected output of `tree`:

```text
depth  leaves  training   test
    0       1     0.500  0.500
    1       2     0.760  0.696
    2       4     0.865  0.818
    3       8     0.880  0.803
    4      12     0.940  0.854
    6      19     0.950  0.821
    8      26     0.980  0.816
   12      29     1.000  0.811

trees  training   test   (each grown to depth 12)
    1     0.950  0.807
    5     0.985  0.851
   25     0.995  0.873
  100     1.000  0.875
```

## How it works

- **k-NN** stores the training points. To classify a new one it sorts them by distance and lets the
  `k` closest vote. `k = 1` memorizes (100% on the training points, 83.5% on new ones), `k = 151`
  hears almost everybody (74.1%), and `k = 15` is in between (89.8%).
- **A decision tree** scores a question `x[feature] <= threshold` by the weighted Gini impurity
  `2 p (1 − p)` of the two sides, tries every feature and every threshold, keeps the best, and
  repeats on each side. Depth controls overfitting.
- **A random forest** grows each tree on rows drawn with repeats and offers each split one random
  feature. The trees disagree, so averaging removes part of their errors.
- **k-means** alternates two steps: assign each point to the closest center, move each center to
  the mean of its points. Neither step can raise the sum of squared distances, so it settles, but
  five of the eight random starts here settle in a worse grouping.
- **PCA** centers the data and takes its right singular vectors: the directions of largest
  variance. The digits keep 90% of their variance in 21 of 64 numbers.

On the 569-row breast cancer table, logistic regression (97.7%) and a small neural network (97.4%)
lead gradient boosting, k-NN and the random forest by one or two points, over five times repeated
5-fold cross-validation. One small table does not rank methods; it shows why to try the simple one
first.

## Go deeper

- Leo Breiman, _Random Forests_ (2001): why a forest needs trees that are strong and disagree.
- Léo Grinsztajn, Edouard Oyallon and Gaël Varoquaux, _Why do tree-based models still outperform
  deep learning on tabular data?_ (2022): a benchmark on medium-sized tables.
- Noah Hollmann et al., _Accurate predictions on small data with a tabular foundation model_ (2025):
  a challenge to that result on small tables.
