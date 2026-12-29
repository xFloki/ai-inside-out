"""Watch a cart learn to balance a pole in your terminal.

uv run python -m lessons.m10_reinforcement_learning.l02_policy_gradients.demo
"""

from __future__ import annotations

from lessons.common.seeds import make_rng
from lessons.m10_reinforcement_learning.l02_policy_gradients.policy_gradients import train

NAMES = ("position", "speed", "angle", "angular speed", "constant")


def main() -> None:
    print("Average moves survived (500 is a perfect game)")
    print(f"{'games':>10}{'REINFORCE':>12}{'baseline':>12}{'actor-critic':>14}")
    runs = [train(m, make_rng(0), keep=(400,)) for m in ("reinforce", "baseline", "actor_critic")]
    for lo in range(0, 400, 50):
        a, b, c = (sum(run.lengths[lo : lo + 50]) / 50 for run in runs)
        print(f"{lo + 1:>5}-{lo + 50:<4}{a:>12.0f}{b:>12.0f}{c:>14.0f}")
    print("\nThe five numbers of the actor-critic policy after 400 games:")
    for name, value in zip(NAMES, runs[-1].checkpoints[400], strict=True):
        print(f"{name:>15}{value:>8.2f}")


if __name__ == "__main__":
    main()
