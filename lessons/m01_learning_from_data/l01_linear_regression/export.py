"""Write the data the lesson page shows.

    uv run python -m lessons.m01_learning_from_data.l01_linear_regression.export

Two files land in ``web/public/data/m01_learning_from_data/l01_linear_regression/``:

* ``run.json``: the points, the exact answer, and one gradient descent run step by step.
* ``lr_sweep.json``: the loss curve of four runs that differ only in their learning rate.
"""

from __future__ import annotations

import numpy as np

from lessons.common.data import lesson_id_of
from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m01_learning_from_data.l01_linear_regression.data import make_dataset
from lessons.m01_learning_from_data.l01_linear_regression.gradient_descent import (
    gradient_descent,
    stable_learning_rate_limit,
)
from lessons.m01_learning_from_data.l01_linear_regression.linear_regression import (
    fit_closed_form,
    mse_loss,
)

LESSON = lesson_id_of(__file__)  # "m01_learning_from_data/l01_linear_regression"
SEED = 0

TRUE_W, TRUE_B = 0.8, 0.5  # the line that generates the data
START_W, START_B = -2.0, 2.0  # a deliberately bad first guess, so there is a journey to watch
LR, STEPS = 0.1, 60  # the main run
SWEEP_STEPS = 40  # the learning-rate comparison
LOSS_CAP = 1e6  # JSON cannot hold inf, and a chart cannot show it either

# Axis ranges the page draws. Every point and the whole main run fit inside (the tests check).
VIEW = {"w": [-3, 3], "b": [-3, 3], "x": [-2.5, 2.5], "y": [-2.5, 3.5]}


def sweep_learning_rates(lr_limit: float) -> list[tuple[float, str]]:
    """Four learning rates that show the four behaviours, for a dataset whose limit is ``lr_limit``.

    The first three are fixed numbers chosen for this lesson's dataset (limit 0.6025):
    0.55 is 91% of the limit, close enough to overshoot on every step and still settle.
    The last one is placed 8% above the limit, where no run can converge.
    """
    return [
        (0.02, "too small"),
        (0.1, "about right"),
        (0.55, "oscillating"),
        (round(1.08 * lr_limit, 2), "diverging"),
    ]


def build_run(x: np.ndarray, y: np.ndarray) -> dict:
    """Payload of ``run.json``: the dataset, the optimum and the main gradient descent run."""
    best_w, best_b = fit_closed_form(x, y)
    history = gradient_descent(x, y, w0=START_W, b0=START_B, lr=LR, steps=STEPS)
    return {
        "points": np.column_stack([x, y]),  # (n, 2)
        "true": {"w": TRUE_W, "b": TRUE_B},
        "optimum": {"w": best_w, "b": best_b, "loss": mse_loss(x, y, best_w, best_b)},
        "start": {"w": START_W, "b": START_B},
        "lr": LR,
        "steps": STEPS,
        "trajectory": {"w": history.w, "b": history.b, "loss": history.loss},  # (steps + 1,) each
        "lr_limit": stable_learning_rate_limit(x),
        "view": VIEW,
    }


def build_lr_sweep(x: np.ndarray, y: np.ndarray) -> dict:
    """Payload of ``lr_sweep.json``: the same start, four learning rates, four loss curves."""
    runs = []
    for lr, label in sweep_learning_rates(stable_learning_rate_limit(x)):
        history = gradient_descent(x, y, w0=START_W, b0=START_B, lr=lr, steps=SWEEP_STEPS)
        # Keep finite losses below the cap; replace everything else (huge, inf, nan) with the cap.
        loss = np.where(history.loss < LOSS_CAP, history.loss, LOSS_CAP)  # (steps + 1,)
        runs.append({"lr": lr, "label": label, "loss": loss})
    return {
        "steps": SWEEP_STEPS,
        "start": {"w": START_W, "b": START_B},
        "runs": runs,
        "capped_at": LOSS_CAP,
    }


def main() -> None:
    rng = seed_everything(SEED)
    x, y = make_dataset(rng, true_w=TRUE_W, true_b=TRUE_B)

    for name, payload in [("run", build_run(x, y)), ("lr_sweep", build_lr_sweep(x, y))]:
        path = write_json(LESSON, name, payload, seed=SEED, digits=6)
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
