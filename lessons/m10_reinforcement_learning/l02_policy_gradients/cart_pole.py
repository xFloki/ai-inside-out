"""The control task: keep a pole upright on a cart by pushing the cart left or right.

The physics is the classic cart-pole problem (Barto, Sutton and Anderson, 1983), with the same
constants and limits as the CartPole environment of the Gymnasium library.
"""

from __future__ import annotations

import math

GRAVITY = 9.8
CART_MASS = 1.0
POLE_MASS = 0.1
HALF_POLE = 0.5  # meters
PUSH = 10.0  # newtons
DT = 0.02  # seconds per move
MAX_X = 2.4  # the cart leaves the track
MAX_ANGLE = 12 * math.pi / 180  # the pole counts as fallen
MAX_STEPS = 500  # ten seconds

State = tuple[float, float, float, float]  # position, speed, angle, angular speed


def reset(rng) -> State:
    """Start almost upright: four small random numbers."""
    return tuple(0.1 * rng.random() - 0.05 for _ in range(4))


# region: step
def step(state: State, action: int) -> tuple[State, float, bool]:
    """Push for 0.02 seconds. Returns the new state, the reward, and whether the pole is lost."""
    x, x_speed, angle, angle_speed = state
    force = PUSH if action == 1 else -PUSH  # 1 pushes right, 0 pushes left
    sin, cos = math.sin(angle), math.cos(angle)
    total = CART_MASS + POLE_MASS
    push = (force + POLE_MASS * HALF_POLE * angle_speed**2 * sin) / total
    angle_acc = (GRAVITY * sin - cos * push) / (HALF_POLE * (4 / 3 - POLE_MASS * cos**2 / total))
    x_acc = push - POLE_MASS * HALF_POLE * angle_acc * cos / total
    new = (
        x + DT * x_speed,
        x_speed + DT * x_acc,
        angle + DT * angle_speed,
        angle_speed + DT * angle_acc,
    )
    lost = abs(new[0]) > MAX_X or abs(new[2]) > MAX_ANGLE
    return new, 1.0, lost  # one point for every move survived


# endregion
