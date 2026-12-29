"""Write the data the classification page shows.

    uv run python -m lessons.m01_learning_from_data.l02_classification.export

Files written to web/public/data/m01_learning_from_data/l02_classification/:

* datasets.json: the three toy datasets (points and labels).
* runs.json: every step of gradient descent on each dataset, for three learning rates.
* worked_example.json: the hand-sized example of the Intuition section.
"""

from __future__ import annotations

import numpy as np

from lessons.common.data import toy_2d
from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m01_learning_from_data.l02_classification.logistic import (
    cross_entropy,
    logits,
    sigmoid,
    train,
)

LESSON = "m01_learning_from_data/l02_classification"
SEED = 0
DATASETS = ("blobs", "moons", "circles")
N_POINTS = 120
LEARNING_RATES = (0.1, 1.0, 10.0)
STEPS = 200


def build_datasets() -> dict:
    """Points and labels of each dataset, in the order the page lists them."""
    out = {}
    for name in DATASETS:
        X, y = toy_2d(name, n=N_POINTS, seed=SEED)
        out[name] = {"x": X[:, 0], "y": X[:, 1], "label": y}
    return out


def build_runs() -> dict:
    """One training run per dataset and learning rate: the model and its scores at every step."""
    out = {}
    for name in DATASETS:
        X, y = toy_2d(name, n=N_POINTS, seed=SEED)
        out[name] = {}
        for lr in LEARNING_RATES:
            _, _, history = train(X, y, lr=lr, steps=STEPS)
            out[name][f"{lr:g}"] = {
                "lr": lr,
                "w0": [s.w[0] for s in history],
                "w1": [s.w[1] for s in history],
                "b": [s.b for s in history],
                "loss": [s.loss for s in history],
                "accuracy": [s.accuracy for s in history],
            }
    return out


def build_worked_example() -> dict:
    """Four points scored by one fixed model, small enough to follow with a calculator."""
    w = np.array([2.0, -1.0])
    b = 0.5
    X = np.array([[1.0, 1.0], [2.0, 0.5], [-1.0, 0.5], [0.5, 2.5]])
    y = np.array([1, 1, 0, 1])
    z = logits(X, w, b)
    p = sigmoid(z)
    per_point = -(y * np.log(p) + (1 - y) * np.log(1 - p))
    return {
        "w": w,
        "b": b,
        "points": [
            {"x": X[i], "label": int(y[i]), "z": z[i], "p": p[i], "loss": per_point[i]}
            for i in range(len(y))
        ],
        "mean_loss": cross_entropy(p, y),
    }


def main() -> None:
    seed_everything(SEED)
    write_json(LESSON, "datasets", build_datasets(), seed=SEED, digits=4)
    write_json(LESSON, "runs", build_runs(), seed=SEED, digits=4)
    write_json(LESSON, "worked_example", build_worked_example(), seed=SEED, digits=4)
    print(f"Wrote datasets.json, runs.json and worked_example.json for {LESSON}")


if __name__ == "__main__":
    main()
