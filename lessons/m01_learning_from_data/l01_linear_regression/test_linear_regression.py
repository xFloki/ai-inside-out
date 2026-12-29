"""Tests for the linear regression lesson. Each one checks something you could check by hand."""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pytest

from lessons.common.export import export_dir, read_json
from lessons.common.seeds import make_rng
from lessons.m01_learning_from_data.l01_linear_regression import demo, export
from lessons.m01_learning_from_data.l01_linear_regression.data import make_dataset
from lessons.m01_learning_from_data.l01_linear_regression.gradient_descent import (
    gradient_descent,
    stable_learning_rate_limit,
)
from lessons.m01_learning_from_data.l01_linear_regression.linear_regression import (
    fit_closed_form,
    gradients,
    mse_loss,
    predict,
)
from lessons.m01_learning_from_data.l01_linear_regression.with_libraries import (
    fit_pytorch,
    fit_sklearn,
)

LESSON = "m01_learning_from_data/l01_linear_regression"


@pytest.fixture
def dataset() -> tuple[np.ndarray, np.ndarray]:
    """The lesson's 20 points."""
    return make_dataset(make_rng(0))


# ------------------------------------------------------------------ model, loss, gradients


def test_hand_computed_values():
    x = np.array([0.0, 1.0, 2.0])
    y = np.array([1.0, 3.0, 6.0])
    # The line y = 2x + 1 passes through the first two points and is 1 below the third.
    np.testing.assert_allclose(predict(x, w=2.0, b=1.0), [1.0, 3.0, 5.0])
    assert mse_loss(x, y, w=2.0, b=1.0) == pytest.approx(1 / 3)  # mean of (0, 0, 1)
    grad_w, grad_b = gradients(x, y, w=2.0, b=1.0)
    assert grad_w == pytest.approx(-4 / 3)  # 2 · mean(error · x) = 2 · (-1 · 2) / 3
    assert grad_b == pytest.approx(-2 / 3)  # 2 · mean(error) = 2 · (-1) / 3


def test_gradients_match_finite_differences(dataset):
    x, y = dataset
    w, b, eps = -2.0, 2.0, 1e-5
    # Nudge one knob a little each way and measure how much the loss changes.
    numeric_w = (mse_loss(x, y, w + eps, b) - mse_loss(x, y, w - eps, b)) / (2 * eps)
    numeric_b = (mse_loss(x, y, w, b + eps) - mse_loss(x, y, w, b - eps)) / (2 * eps)
    grad_w, grad_b = gradients(x, y, w, b)
    assert grad_w == pytest.approx(numeric_w, abs=1e-6)
    assert grad_b == pytest.approx(numeric_b, abs=1e-6)


# --------------------------------------------------------------------------- closed form


def test_closed_form_matches_polyfit(dataset):
    x, y = dataset
    np.testing.assert_allclose(fit_closed_form(x, y), np.polyfit(x, y, deg=1))


def test_gradients_are_zero_at_the_closed_form(dataset):
    x, y = dataset
    w, b = fit_closed_form(x, y)
    np.testing.assert_allclose(gradients(x, y, w, b), [0.0, 0.0], atol=1e-12)


# ---------------------------------------------------------------------- gradient descent


def test_history_starts_at_the_start(dataset):
    x, y = dataset
    history = gradient_descent(x, y, w0=-2.0, b0=2.0, lr=0.1, steps=7)
    assert history.w.shape == history.b.shape == history.loss.shape == (8,)
    assert (history.w[0], history.b[0]) == (-2.0, 2.0)
    assert history.loss[0] == pytest.approx(mse_loss(x, y, -2.0, 2.0))


def test_gradient_descent_reaches_the_closed_form(dataset):
    x, y = dataset
    history = gradient_descent(x, y, w0=-2.0, b0=2.0, lr=0.1, steps=60)
    np.testing.assert_allclose([history.w[-1], history.b[-1]], fit_closed_form(x, y), atol=1e-3)
    assert np.all(np.diff(history.loss) <= 0), "with a good learning rate the loss never goes up"


def test_learning_rate_limit_separates_converging_from_diverging(dataset):
    x, y = dataset
    lr_limit = stable_learning_rate_limit(x)
    below = gradient_descent(x, y, w0=-2.0, b0=2.0, lr=0.95 * lr_limit, steps=300)
    above = gradient_descent(x, y, w0=-2.0, b0=2.0, lr=1.05 * lr_limit, steps=300)
    np.testing.assert_allclose([below.w[-1], below.b[-1]], fit_closed_form(x, y), atol=1e-3)
    assert above.loss[-1] > 1e6 * above.loss[0]
    assert np.all(np.diff(above.loss[-50:]) > 0), "above the limit the loss keeps growing"


def test_divergence_does_not_raise(dataset):
    x, y = dataset
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an overflow warning would fail the test
        history = gradient_descent(x, y, w0=-2.0, b0=2.0, lr=10.0, steps=500)
    assert history.loss.shape == (501,)
    assert not np.isfinite(history.loss[-1])


# ------------------------------------------------------------------------ with libraries


def test_sklearn_agrees_with_closed_form(dataset):
    x, y = dataset
    np.testing.assert_allclose(fit_sklearn(x, y), fit_closed_form(x, y))


def test_pytorch_agrees_with_closed_form(dataset):
    x, y = dataset
    np.testing.assert_allclose(fit_pytorch(x, y), fit_closed_form(x, y), atol=1e-2)


# ---------------------------------------------------------------------------------- data


def test_dataset_is_reproducible_and_in_range():
    x, y = make_dataset(make_rng(0))
    x_again, y_again = make_dataset(make_rng(0))
    assert x.shape == y.shape == (20,)
    assert np.all(np.abs(x) <= 2.0)
    np.testing.assert_array_equal(x, x_again)
    np.testing.assert_array_equal(y, y_again)


# -------------------------------------------------------------------------------- export


def test_export_run_schema(tmp_data_dir):
    export.main()
    run = read_json(LESSON, "run")

    assert list(run) == [
        "points",
        "true",
        "optimum",
        "start",
        "lr",
        "steps",
        "trajectory",
        "lr_limit",
        "view",
    ]
    assert np.shape(run["points"]) == (20, 2)
    assert run["true"] == {"w": 0.8, "b": 0.5}
    assert run["start"] == {"w": -2.0, "b": 2.0}
    assert (run["lr"], run["steps"]) == (0.1, 60)
    assert set(run["optimum"]) == {"w", "b", "loss"}
    for key in ("w", "b", "loss"):
        assert len(run["trajectory"][key]) == 61
        assert run["trajectory"][key][-1] == pytest.approx(run["optimum"][key], abs=1e-3)
    assert 0 < run["lr"] < run["lr_limit"]


def test_export_fits_inside_the_view(tmp_data_dir):
    export.main()
    run = read_json(LESSON, "run")
    view = run["view"]

    def inside(values, low_high) -> bool:
        low, high = low_high
        return bool(np.all((np.asarray(values) > low) & (np.asarray(values) < high)))

    points = np.array(run["points"])  # (20, 2)
    assert inside(points[:, 0], view["x"])
    assert inside(points[:, 1], view["y"])
    assert inside(run["trajectory"]["w"], view["w"])
    assert inside(run["trajectory"]["b"], view["b"])


def test_export_lr_sweep_labels_are_true(tmp_data_dir):
    export.main()
    run = read_json(LESSON, "run")
    sweep = read_json(LESSON, "lr_sweep")

    assert list(sweep) == ["steps", "start", "runs", "capped_at"]
    assert sweep["steps"] == 40
    assert sweep["start"] == run["start"]
    assert sweep["capped_at"] == 1e6
    labels = ["too small", "about right", "oscillating", "diverging"]
    assert [r["label"] for r in sweep["runs"]] == labels
    for r in sweep["runs"]:
        assert list(r) == ["lr", "label", "loss"]
        assert len(r["loss"]) == 41
        assert all(0 <= value <= sweep["capped_at"] for value in r["loss"])

    too_small, about_right, oscillating, diverging = sweep["runs"]
    start_loss = run["trajectory"]["loss"][0]
    best_loss = run["optimum"]["loss"]
    lr_limit = run["lr_limit"]

    # Too small: still going down, and still far from the best loss after 40 steps.
    assert too_small["loss"][-1] < start_loss
    assert too_small["loss"][-1] > 2 * best_loss
    # About right: there.
    assert about_right["loss"][-1] == pytest.approx(best_loss, rel=1e-3)
    # Oscillating: below the limit, so it gets there too, but every step jumps over the best w
    # and lands on its other side, a little closer than before.
    assert 0.85 * lr_limit < oscillating["lr"] < 0.95 * lr_limit
    assert oscillating["loss"][-1] == pytest.approx(best_loss, rel=1e-3)
    x, y = np.array(run["points"]).T
    start_w, start_b = run["start"]["w"], run["start"]["b"]
    history = gradient_descent(x, y, w0=start_w, b0=start_b, lr=oscillating["lr"], steps=40)
    w_error = history.w - run["optimum"]["w"]  # (41,)
    assert np.all(w_error[1:] * w_error[:-1] < 0), "w changes side on every step"
    assert np.all(np.diff(np.abs(w_error)) < 0), "and each time it is closer"
    # Diverging: above the limit, and the loss ends far above where it started.
    assert lr_limit < diverging["lr"] < 1.15 * lr_limit
    assert diverging["loss"][-1] > 1000 * start_loss


def test_export_is_deterministic(tmp_data_dir):
    export.main()
    files = sorted(export_dir(LESSON).iterdir())
    assert [f.name for f in files] == ["lr_sweep.json", "run.json"]
    first = [f.read_bytes() for f in files]
    export.main()
    assert [f.read_bytes() for f in files] == first


# ---------------------------------------------------------------------------------- demo


def test_readme_shows_what_the_demo_prints(capsys):
    demo.main()
    output = capsys.readouterr().out
    assert len(output.splitlines()) <= 25
    readme = Path(__file__).with_name("README.md").read_text(encoding="utf-8")
    assert output.strip() in readme, "paste the demo's new output into README.md"
