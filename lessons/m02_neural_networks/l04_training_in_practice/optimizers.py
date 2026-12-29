"""Four optimizers from scratch in NumPy: SGD, momentum, RMSProp and Adam.

An optimizer is a rule that turns a gradient into a step. All four share one
interface, `step(params, grads)`, which changes the parameters in place, so the
same training loop can use any of them.

Run the demo from the repository root (the four rules on one ravine):

    uv run python -m lessons.m02_neural_networks.l04_training_in_practice.optimizers
"""

from __future__ import annotations

import math

import numpy as np

Arrays = list[np.ndarray]


# region: sgd
class SGD:
    """Gradient descent: step against the gradient, scaled by the learning rate."""

    def __init__(self, lr: float) -> None:
        self.lr = lr

    def step(self, params: Arrays, grads: Arrays) -> None:
        for p, g in zip(params, grads):
            p -= self.lr * g


# endregion


# region: momentum
class Momentum:
    """SGD with a velocity: every step keeps a fraction `beta` of the previous one.

    Gradients that keep pointing the same way add up (speed along a valley);
    gradients that flip sign cancel (less bouncing across it).
    """

    def __init__(self, lr: float, beta: float = 0.9) -> None:
        self.lr, self.beta = lr, beta
        self.velocity: Arrays | None = None

    def step(self, params: Arrays, grads: Arrays) -> None:
        if self.velocity is None:
            self.velocity = [np.zeros_like(p) for p in params]
        for p, g, v in zip(params, grads, self.velocity):
            v *= self.beta
            v += g  # v = beta * v + g
            p -= self.lr * v


# endregion


# region: rmsprop
class RMSProp:
    """Give every parameter its own step size, by dividing by its recent gradient size.

    `square_avg` is a running average of g². A parameter whose gradient is
    always large takes small steps; one whose gradient is always tiny takes large ones.
    """

    def __init__(self, lr: float, beta: float = 0.99, eps: float = 1e-8) -> None:
        self.lr, self.beta, self.eps = lr, beta, eps
        self.square_avg: Arrays | None = None

    def step(self, params: Arrays, grads: Arrays) -> None:
        if self.square_avg is None:
            self.square_avg = [np.zeros_like(p) for p in params]
        for p, g, s in zip(params, grads, self.square_avg):
            s *= self.beta
            s += (1 - self.beta) * g**2
            p -= self.lr * g / (np.sqrt(s) + self.eps)


# endregion


# region: adam
class Adam:
    """Momentum and RMSProp together, with a correction for their slow start.

    m: running average of the gradient (which way, as in momentum).
    v: running average of the squared gradient (how large, as in RMSProp).
    Both start at 0, so early averages are too small. Dividing by 1 - beta^t
    fixes that.
    """

    def __init__(
        self, lr: float, beta1: float = 0.9, beta2: float = 0.999, eps: float = 1e-8
    ) -> None:
        self.lr, self.beta1, self.beta2, self.eps = lr, beta1, beta2, eps
        self.m: Arrays | None = None
        self.v: Arrays | None = None
        self.t = 0

    def step(self, params: Arrays, grads: Arrays) -> None:
        if self.m is None or self.v is None:
            self.m = [np.zeros_like(p) for p in params]
            self.v = [np.zeros_like(p) for p in params]
        self.t += 1
        for p, g, m, v in zip(params, grads, self.m, self.v):
            m *= self.beta1
            m += (1 - self.beta1) * g
            v *= self.beta2
            v += (1 - self.beta2) * g**2
            m_hat = m / (1 - self.beta1**self.t)  # bias correction
            v_hat = v / (1 - self.beta2**self.t)
            p -= self.lr * m_hat / (np.sqrt(v_hat) + self.eps)


# endregion

OPTIMIZERS = {"sgd": SGD, "momentum": Momentum, "rmsprop": RMSProp, "adam": Adam}
ADAPTIVE = ("rmsprop", "adam")  # their learning rate is a distance per step, not a multiplier


# region: schedule
def cosine_schedule(step: int, total_steps: int, base_lr: float, warmup_steps: int = 0) -> float:
    """Learning rate at `step`: a linear warm-up, then a cosine glide down to 0."""
    if step < warmup_steps:
        return base_lr * (step + 1) / warmup_steps
    progress = (step - warmup_steps) / max(1, total_steps - warmup_steps)
    return base_lr * 0.5 * (1 + math.cos(math.pi * progress))


# endregion


def main() -> None:
    # A ravine: 100 times steeper across (y) than along (x).
    def grad(p: np.ndarray) -> np.ndarray:
        return np.array([p[0], 100.0 * p[1]])

    def loss(p: np.ndarray) -> float:
        return 0.5 * (p[0] ** 2 + 100.0 * p[1] ** 2)

    settings = {"sgd": 0.015, "momentum": 0.015, "rmsprop": 0.015, "adam": 0.1}
    print("loss on the ravine 0.5 * (x² + 100 y²), starting from (-2, 0.8)")
    print(f"{'step':>10s}" + "".join(f"{name:>12s}" for name in settings))
    points = {name: [np.array([-2.0, 0.8])] for name in settings}
    optimizers = {name: OPTIMIZERS[name](lr) for name, lr in settings.items()}
    for step in range(151):
        if step in (0, 10, 25, 50, 100, 150):
            row = "".join(f"{loss(points[name][0]):12.5f}" for name in settings)
            print(f"{step:10d}{row}")
        for name, optimizer in optimizers.items():
            optimizer.step(points[name], [grad(points[name][0])])


if __name__ == "__main__":
    main()
