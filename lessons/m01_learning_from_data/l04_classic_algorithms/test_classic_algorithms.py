"""Tests a learner can check by hand, and agreement with scikit-learn."""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import pytest
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

from lessons.m01_learning_from_data.l04_classic_algorithms.data import blobs, moons
from lessons.m01_learning_from_data.l04_classic_algorithms.export import build_flowers, split_lines
from lessons.m01_learning_from_data.l04_classic_algorithms.kmeans import kmeans, random_start
from lessons.m01_learning_from_data.l04_classic_algorithms.neighbors import knn_proba
from lessons.m01_learning_from_data.l04_classic_algorithms.pca import pca
from lessons.m01_learning_from_data.l04_classic_algorithms.tree import (
    accuracy,
    best_split,
    count_leaves,
    forest_proba,
    gini,
    grow,
    grow_forest,
    tree_proba,
)


def test_gini_by_hand() -> None:
    assert gini(np.array([1, 1, 1])) == 0
    assert gini(np.array([0, 1])) == 0.5
    assert gini(np.array([0, 0, 0, 1])) == pytest.approx(0.375)


def test_best_split_on_the_page_example() -> None:
    """Six fruits: weight and class. The best question is halfway between 130 and 150 grams."""
    weight = np.array([[110.0], [120.0], [130.0], [150.0], [160.0], [170.0]])
    orange = np.array([0, 0, 0, 1, 0, 1])
    feature, threshold, impurity = best_split(weight, orange, [0])
    assert (feature, threshold) == (0, 140.0)
    assert impurity == pytest.approx(0.5 * 0 + 0.5 * 2 * (2 / 3) * (1 / 3))


def test_tree_agrees_with_sklearn() -> None:
    X_train, y_train, X_test, _ = moons()
    for depth in (1, 2, 3):
        ours = tree_proba(grow(X_train, y_train, depth), X_test)
        theirs = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(X_train, y_train)
        assert np.allclose(ours, theirs.predict_proba(X_test)[:, 1])


def test_a_deep_tree_memorizes() -> None:
    X_train, y_train, X_test, y_test = moons()
    tree = grow(X_train, y_train, 12)
    assert accuracy(tree_proba(tree, X_train), y_train) == 1.0
    assert accuracy(tree_proba(tree, X_test), y_test) < 0.85
    assert len(split_lines(tree)) == count_leaves(tree) - 1


def test_forest_beats_its_first_tree() -> None:
    X_train, y_train, X_test, y_test = moons()
    trees = grow_forest(X_train, y_train, 25, 12, seed=0)
    alone = accuracy(tree_proba(trees[0], X_test), y_test)
    assert accuracy(forest_proba(trees, X_test), y_test) > alone + 0.03


def test_knn_agrees_with_sklearn() -> None:
    X_train, y_train, X_test, _ = moons()
    theirs = KNeighborsClassifier(15).fit(X_train, y_train).predict_proba(X_test)[:, 1]
    assert np.allclose(knn_proba(X_train, y_train, X_test, 15), theirs)


def test_kmeans_never_gets_worse_and_agrees_with_sklearn() -> None:
    X = blobs()
    start = random_start(X, 4, 0)
    history = kmeans(X, start)
    scores = [state["inertia"] for state in history]
    assert all(b <= a for a, b in pairwise(scores))
    theirs = KMeans(4, init=start, n_init=1, tol=0).fit(X)
    assert scores[-1] == pytest.approx(theirs.inertia_)


def test_kmeans_depends_on_the_start() -> None:
    X = blobs()
    final = [kmeans(X, random_start(X, 4, seed))[-1]["inertia"] for seed in range(8)]
    assert max(final) > 1.4 * min(final)


def test_pca_agrees_with_sklearn() -> None:
    X = np.random.default_rng(0).normal(size=(50, 5)) @ np.diag([5, 3, 2, 1, 0.5])
    _, directions, variance = pca(X, 2)
    theirs = PCA(2).fit(X)
    assert np.allclose(np.abs(directions), np.abs(theirs.components_))
    # scikit-learn divides by n - 1, this lesson by n.
    assert np.allclose(variance[:2] * 50 / 49, theirs.explained_variance_)


def test_no_direction_keeps_more_variance_than_the_principal_one() -> None:
    flowers = build_flowers()
    X = np.stack([flowers["x"], flowers["y"]], axis=1)
    angles = np.radians(np.arange(0, 180))
    kept = [np.var(X @ [np.cos(a), np.sin(a)]) for a in angles]
    assert abs(np.argmax(kept) - flowers["angle"]) <= 0.5
    assert max(kept) <= flowers["variance"][0] + 1e-9


def test_the_exported_regions_cover_the_plane_and_answer_like_the_tree():
    from lessons.m01_learning_from_data.l04_classic_algorithms.export import EXTENT, leaf_boxes

    X, y, _, _ = moons()
    tree = grow(X, y, 4)
    boxes = np.array(leaf_boxes(tree))
    area = (boxes[:, 1] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 2])
    assert np.isclose(area.sum(), (2 * EXTENT) ** 2)
    middles = np.stack([boxes[:, :2].mean(axis=1), boxes[:, 2:4].mean(axis=1)], axis=1)
    assert np.allclose(100 * tree_proba(tree, middles), boxes[:, 4], atol=0.5)


def test_a_straight_line_gets_84_percent_of_the_new_points():
    from sklearn.linear_model import LogisticRegression

    X, y, X_test, y_test = moons()
    assert round(LogisticRegression(C=1e4).fit(X, y).score(X_test, y_test), 2) == 0.84
