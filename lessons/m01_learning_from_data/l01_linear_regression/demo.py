"""Watch the lesson run in your terminal.

    uv run python -m lessons.m01_learning_from_data.l01_linear_regression.demo

It uses the same data, start and learning rates as the interactive page, so the
numbers you see here are the numbers the page animates.
"""

from __future__ import annotations

from lessons.common.seeds import seed_everything
from lessons.m01_learning_from_data.l01_linear_regression.data import make_dataset
from lessons.m01_learning_from_data.l01_linear_regression.export import (
    LR,
    START_B,
    START_W,
    STEPS,
    SWEEP_STEPS,
    TRUE_B,
    TRUE_W,
    sweep_learning_rates,
)
from lessons.m01_learning_from_data.l01_linear_regression.gradient_descent import (
    gradient_descent,
    stable_learning_rate_limit,
)
from lessons.m01_learning_from_data.l01_linear_regression.linear_regression import (
    fit_closed_form,
    mse_loss,
)


def main() -> None:
    rng = seed_everything(0)
    x, y = make_dataset(rng, true_w=TRUE_W, true_b=TRUE_B)
    print(f"Dataset: {len(x)} points from y = {TRUE_W}·x + {TRUE_B} plus noise")

    best_w, best_b = fit_closed_form(x, y)
    best_loss = mse_loss(x, y, best_w, best_b)
    print(f"Closed form: w = {best_w:.4f}, b = {best_b:.4f}, loss = {best_loss:.4f}")

    print(f"\nGradient descent from w = {START_W}, b = {START_B} with lr = {LR}")
    print("step        w        b      loss")
    history = gradient_descent(x, y, w0=START_W, b0=START_B, lr=LR, steps=STEPS)
    for step in range(0, STEPS + 1, 10):
        w, b, loss = history.w[step], history.b[step], history.loss[step]
        print(f"{step:4d}  {w:7.4f}  {b:7.4f}  {loss:8.4f}")

    lr_limit = stable_learning_rate_limit(x)
    print(f"\nLoss after {SWEEP_STEPS} steps (this data is stable below lr = {lr_limit:.4f})")
    for lr, label in sweep_learning_rates(lr_limit):
        history = gradient_descent(x, y, w0=START_W, b0=START_B, lr=lr, steps=SWEEP_STEPS)
        print(f"lr = {lr:.2f}  {label:<11}  loss = {history.loss[-1]:,.4f}")


if __name__ == "__main__":
    main()
