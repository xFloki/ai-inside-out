"""The same algorithms from scikit-learn, compared on a real table.

    uv run python -m lessons.m01_learning_from_data.l05_classic_algorithms.with_sklearn

The table is the breast cancer dataset that ships with scikit-learn: 569 tumors, 30 measurements
each, benign or malignant. It is small, which is exactly the situation in question.
"""

from __future__ import annotations

import warnings

from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier


# region: models
def models() -> dict:
    """Every model with ordinary settings. The scaler matters to all but the trees."""
    return {
        "Logistic regression": make_pipeline(StandardScaler(), LogisticRegression()),
        "k-NN (k = 15)": make_pipeline(StandardScaler(), KNeighborsClassifier(15)),
        "k-NN without scaling": KNeighborsClassifier(15),
        "One decision tree": DecisionTreeClassifier(random_state=0),
        "Random forest": RandomForestClassifier(300, random_state=0),
        "Gradient boosting": HistGradientBoostingClassifier(random_state=0),
        "Neural network (64 units)": make_pipeline(
            StandardScaler(), MLPClassifier((64,), max_iter=500, random_state=0)
        ),
    }


# endregion


# region: compare
def compare(n_repeats: int = 5) -> list[dict]:
    """Accuracy on held-out fifths of the table, over several reshuffles."""
    X, y = load_breast_cancer(return_X_y=True)
    folds = RepeatedStratifiedKFold(n_splits=5, n_repeats=n_repeats, random_state=0)
    results = []
    for name, model in models().items():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            scores = cross_val_score(model, X, y, cv=folds)
        by_repeat = scores.reshape(n_repeats, 5).mean(axis=1)
        results.append(
            {
                "name": name,
                "accuracy": float(scores.mean()),
                "low": float(by_repeat.min()),
                "high": float(by_repeat.max()),
            }
        )
    return results


# endregion


def main() -> None:
    for row in compare():
        print(f"{row['name']:27s} {row['accuracy']:.3f}   ({row['low']:.3f} to {row['high']:.3f})")


if __name__ == "__main__":
    main()
