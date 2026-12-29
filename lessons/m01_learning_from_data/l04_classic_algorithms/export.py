"""Write the data the classic algorithms page shows.

    uv run python -m lessons.m01_learning_from_data.l04_classic_algorithms.export

Files written to web/public/data/m01_learning_from_data/l04_classic_algorithms/:

* plane.json: the training points, and for k-NN, one tree and a forest the predicted share of
  class 1 on a grid (in percent) at every setting, with training and test accuracy.
* kmeans.json: every step of k-means from eight random starts.
* flowers.json: two measurements of 150 iris flowers and their principal direction.
* comparison.json: seven models on a real table, by cross-validation (about 1 minute).
"""

from __future__ import annotations

import numpy as np
from sklearn.datasets import load_iris

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m01_learning_from_data.l04_classic_algorithms.data import blobs, moons
from lessons.m01_learning_from_data.l04_classic_algorithms.kmeans import kmeans, random_start
from lessons.m01_learning_from_data.l04_classic_algorithms.neighbors import knn_proba
from lessons.m01_learning_from_data.l04_classic_algorithms.pca import pca
from lessons.m01_learning_from_data.l04_classic_algorithms.tree import (
    Node,
    accuracy,
    count_leaves,
    forest_proba,
    grow,
    grow_forest,
    tree_proba,
)
from lessons.m01_learning_from_data.l04_classic_algorithms.with_sklearn import compare

LESSON = "m01_learning_from_data/l04_classic_algorithms"
SEED = 0
EXTENT = 1.6  # the plane is drawn from -EXTENT to EXTENT on both axes
CELLS = 64
K_VALUES = (1, 3, 5, 9, 15, 31, 51, 101, 151)
DEPTHS = (0, 1, 2, 3, 4, 5, 6, 8, 12)
FOREST_SIZES = (1, 2, 3, 5, 10, 25, 50, 75, 100)
FOREST_DEPTH = 12
N_STARTS = 8


def grid() -> np.ndarray:
    """Centers of the cells, row by row from the top left."""
    step = 2 * EXTENT / CELLS
    axis = -EXTENT + step * (np.arange(CELLS) + 0.5)
    x, y = np.meshgrid(axis, axis[::-1])
    return np.stack([x.ravel(), y.ravel()], axis=1)


def split_lines(node: Node, box=(-EXTENT, EXTENT, -EXTENT, EXTENT), depth: int = 1) -> list[dict]:
    """The line each question draws, clipped to the part of the plane that reaches it."""
    if node.left is None or node.right is None:
        return []
    x0, x1, y0, y1 = box
    t = node.threshold
    if node.feature == 0:
        line = [t, y0, t, y1]
        boxes = (x0, t, y0, y1), (t, x1, y0, y1)
    else:
        line = [x0, t, x1, t]
        boxes = (x0, x1, y0, t), (x0, x1, t, y1)
    here = {"depth": depth, "line": line, "feature": node.feature, "threshold": t}
    left = split_lines(node.left, boxes[0], depth + 1)
    return [here, *left, *split_lines(node.right, boxes[1], depth + 1)]


def leaf_boxes(node: Node, box=(-EXTENT, EXTENT, -EXTENT, EXTENT)) -> list[list[float]]:
    """Every region of the plane with its answer: x from, x to, y from, y to, percent of class 1."""
    if node.left is None or node.right is None:
        return [[*box, round(100 * node.share)]]
    x0, x1, y0, y1 = box
    t = node.threshold
    if node.feature == 0:
        boxes = (x0, t, y0, y1), (t, x1, y0, y1)
    else:
        boxes = (x0, x1, y0, t), (x0, x1, t, y1)
    return [*leaf_boxes(node.left, boxes[0]), *leaf_boxes(node.right, boxes[1])]


def build_plane() -> dict:
    X_train, y_train, X_test, y_test = moons()
    cells = grid()

    def setting(value: int, proba, **extra) -> dict:
        return {
            "value": value,
            "train": accuracy(proba(X_train), y_train),
            "test": accuracy(proba(X_test), y_test),
            "percent": np.rint(100 * proba(cells)).astype(int),
            **extra,
        }

    knn = [setting(k, lambda X, k=k: knn_proba(X_train, y_train, X, k)) for k in K_VALUES]
    grown = {depth: grow(X_train, y_train, depth) for depth in DEPTHS}
    tree = [
        setting(d, lambda X, t=t: tree_proba(t, X), leaves=count_leaves(t), boxes=leaf_boxes(t))
        for d, t in grown.items()
    ]
    forest = grow_forest(X_train, y_train, max(FOREST_SIZES), FOREST_DEPTH, SEED)
    trees = [setting(n, lambda X, n=n: forest_proba(forest[:n], X)) for n in FOREST_SIZES]
    return {
        "extent": EXTENT,
        "cells": CELLS,
        "points": {"x": X_train[:, 0], "y": X_train[:, 1], "label": y_train},
        "n_test": len(y_test),
        "models": {"tree": tree, "forest": trees, "knn": knn},
        "splits": split_lines(grown[max(DEPTHS)]),
    }


def build_kmeans() -> dict:
    X = blobs()
    return {
        "x": X[:, 0],
        "y": X[:, 1],
        "runs": [kmeans(X, random_start(X, 4, seed)) for seed in range(N_STARTS)],
    }


def build_flowers() -> dict:
    X = load_iris().data[:, [0, 2]]  # sepal length and petal length, both in centimeters
    mean, directions, variance = pca(X, 2)
    first = directions[0] * np.sign(directions[0][0])
    return {
        "x": X[:, 0],
        "y": X[:, 1],
        "mean": mean,
        "angle": float(np.degrees(np.arctan2(first[1], first[0]))),
        "variance": variance,
    }


def main() -> None:
    seed_everything(SEED)
    write_json(LESSON, "plane", build_plane(), seed=SEED)
    write_json(LESSON, "kmeans", build_kmeans(), seed=SEED)
    write_json(LESSON, "flowers", build_flowers(), seed=SEED)
    write_json(LESSON, "comparison", {"rows": compare()}, seed=SEED, digits=3)
    print(f"Wrote plane, kmeans, flowers and comparison for {LESSON}")


if __name__ == "__main__":
    main()
