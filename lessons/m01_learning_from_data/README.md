# Module 1: Learning from data

Classic machine learning: models, loss, and generalization. Each lesson has runnable code here and an interactive page on the site.

| Lesson | You will understand | Page |
| --- | --- | --- |
| [l01_linear_regression](l01_linear_regression/) | A model is a function with knobs, loss measures error, and gradient descent turns the knobs. | [Linear regression](https://xfloki.github.io/ai-inside-out/learning-from-data/linear-regression/) |
| [l02_classification](l02_classification/) | Logistic regression, decision boundaries and cross-entropy. | [Classification](https://xfloki.github.io/ai-inside-out/learning-from-data/classification/) |
| [l03_generalization](l03_generalization/) | Overfitting, train/validation/test splits, bias and variance, and regularization. | [Generalization](https://xfloki.github.io/ai-inside-out/learning-from-data/generalization/) |
| [l04_classic_algorithms](l04_classic_algorithms/) | k-NN, decision trees and ensembles, k-means, PCA, and when classic ML still wins. | [Classic algorithms](https://xfloki.github.io/ai-inside-out/learning-from-data/classic-algorithms/) |
| [l05_judging_a_detector](l05_judging_a_detector/) | When the thing you look for is rare: precision, recall, and a threshold set by what each mistake costs. | [Judging a detector](https://xfloki.github.io/ai-inside-out/learning-from-data/judging-a-detector/) |

Everything later in the course is a version of this module: a model with parameters, a loss that
measures how wrong it is, and a way to lower that loss without fooling yourself. Lesson 4 shows
the classic algorithms that still win on tables of data, and lesson 5 how to judge a detector of rare things.

```bash
uv run pytest lessons/m01_learning_from_data      # every test of the module, offline
```
