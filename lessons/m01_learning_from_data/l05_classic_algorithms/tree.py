"""A decision tree and a random forest from scratch.

uv run python -m lessons.m01_learning_from_data.l05_classic_algorithms.tree
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from lessons.common.seeds import make_rng
from lessons.m01_learning_from_data.l05_classic_algorithms.data import moons


@dataclass
class Node:
    """A question ``x[feature] <= threshold``, or a leaf when ``left`` is None."""

    share: float  # share of class 1 among the training points that got here: the answer of a leaf
    n: int
    feature: int = -1
    threshold: float = 0.0
    left: Node | None = None
    right: Node | None = None


# region: gini
def gini(y: np.ndarray) -> float:
    """Chance that two random draws from ``y`` differ: 0 when pure, 0.5 for an even mix of two."""
    p = np.mean(y)
    return float(2 * p * (1 - p))


# endregion


# region: split
def best_split(X: np.ndarray, y: np.ndarray, features) -> tuple[int, float, float] | None:
    """Try every feature and every gap between neighboring values. Keep the purest result."""
    best = None
    for feature in features:
        values = np.unique(X[:, feature])
        for threshold in (values[:-1] + values[1:]) / 2:  # halfway between neighbors
            goes_left = X[:, feature] <= threshold
            share_left = goes_left.mean()
            impurity = share_left * gini(y[goes_left]) + (1 - share_left) * gini(y[~goes_left])
            if best is None or impurity < best[2] - 1e-12:
                best = (int(feature), float(threshold), impurity)
    return best


# endregion


# region: grow
def grow(
    X: np.ndarray,
    y: np.ndarray,
    max_depth: int,
    rng: np.random.Generator | None = None,
) -> Node:
    """Split, then grow each side the same way. With ``rng``, each split sees one random feature."""
    node = Node(share=float(np.mean(y)), n=len(y))
    if max_depth == 0 or gini(y) == 0:
        return node
    features = range(X.shape[1]) if rng is None else rng.choice(X.shape[1], size=1)
    split = best_split(X, y, features)
    if split is None:  # every point has the same value: nothing to ask
        return node
    node.feature, node.threshold, _ = split
    goes_left = X[:, node.feature] <= node.threshold
    node.left = grow(X[goes_left], y[goes_left], max_depth - 1, rng)
    node.right = grow(X[~goes_left], y[~goes_left], max_depth - 1, rng)
    return node


# endregion


def tree_proba(node: Node, X: np.ndarray) -> np.ndarray:
    """Send every row down the tree and return the share of class 1 in the leaf it reaches."""
    if node.left is None or node.right is None:
        return np.full(len(X), node.share)
    goes_left = X[:, node.feature] <= node.threshold
    out = np.empty(len(X))
    out[goes_left] = tree_proba(node.left, X[goes_left])
    out[~goes_left] = tree_proba(node.right, X[~goes_left])
    return out


def count_leaves(node: Node) -> int:
    if node.left is None or node.right is None:
        return 1
    return count_leaves(node.left) + count_leaves(node.right)


# region: forest
def grow_forest(
    X: np.ndarray, y: np.ndarray, n_trees: int, max_depth: int, seed: int
) -> list[Node]:
    """Each tree studies a resampled copy of the data, so each one is wrong in its own way."""
    rng = make_rng(seed)
    trees = []
    for _ in range(n_trees):
        rows = rng.integers(0, len(X), size=len(X))  # draw with replacement: some rows repeat
        trees.append(grow(X[rows], y[rows], max_depth, rng))
    return trees


def forest_proba(trees: list[Node], X: np.ndarray) -> np.ndarray:
    return np.mean([tree_proba(tree, X) for tree in trees], axis=0)


# endregion


def accuracy(proba: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((proba > 0.5) == y))


def main() -> None:
    X_train, y_train, X_test, y_test = moons()
    print("depth  leaves  training   test")
    for depth in (0, 1, 2, 3, 4, 6, 8, 12):
        tree = grow(X_train, y_train, depth)
        scores = [
            accuracy(tree_proba(tree, X), y) for X, y in ((X_train, y_train), (X_test, y_test))
        ]
        print(f"{depth:5d}  {count_leaves(tree):6d}     {scores[0]:.3f}  {scores[1]:.3f}")
    print("\ntrees  training   test   (each grown to depth 12)")
    trees = grow_forest(X_train, y_train, 100, 12, seed=0)
    for n in (1, 5, 25, 100):
        scores = [
            accuracy(forest_proba(trees[:n], X), y)
            for X, y in ((X_train, y_train), (X_test, y_test))
        ]
        print(f"{n:5d}     {scores[0]:.3f}  {scores[1]:.3f}")


if __name__ == "__main__":
    main()
