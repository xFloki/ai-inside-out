"""The toy world: a ball, a paddle and 256 pixels.

uv run python -m lessons.m09_generative_media.l07_video_and_world_models.world
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from lessons.common.seeds import seed_everything

SIZE = 16  # the screen is 16 x 16 pixels
PADDLE = 4  # how many pixels wide the paddle is
ACTIONS = (-1, 0, 1)  # paddle left, stay, right


# region: world
@dataclass(frozen=True)
class State:
    """Everything that is true in the world. The model never gets to see this."""

    x: int
    y: int
    vx: int
    vy: int
    paddle: int  # its leftmost pixel


def step(state: State, action: int) -> State:
    """The rules of the game. This is what the model has to discover from pixels."""
    paddle = min(max(state.paddle + action, 0), SIZE - PADDLE)
    vx = -state.vx if not 0 <= state.x + state.vx < SIZE else state.vx
    vy = -state.vy if state.y + state.vy < 0 else state.vy
    x, y = state.x + vx, state.y + vy
    if y == SIZE - 1:  # the ball reached the paddle's row
        hit = x - paddle
        if not 0 <= hit < PADDLE:
            return State(x=SIZE // 2, y=0, vx=1, vy=1, paddle=paddle)  # missed: a new ball
        vx, vy, y = (-1 if hit < PADDLE // 2 else 1), -1, SIZE - 2  # caught: it bounces
    return State(x, y, vx, vy, paddle)


def render(state: State) -> np.ndarray:
    """What the world looks like. This is all the model gets."""
    frame = np.zeros((SIZE, SIZE), dtype=np.float32)
    frame[state.y, state.x] = 1
    frame[SIZE - 1, state.paddle : state.paddle + PADDLE] = 1
    return frame


# endregion


def random_state(rng: np.random.Generator) -> State:
    return State(
        x=int(rng.integers(SIZE)),
        y=int(rng.integers(SIZE - 1)),
        vx=int(rng.choice([-1, 1])),
        vy=int(rng.choice([-1, 1])),
        paddle=int(rng.integers(SIZE - PADDLE + 1)),
    )


def follow_ball(state: State, rng: np.random.Generator, attention: float = 0.7) -> int:
    """A player who usually moves towards the ball and sometimes does something else."""
    if rng.random() > attention:
        return int(rng.choice(ACTIONS))
    return int(np.sign(state.x - (state.paddle + PADDLE // 2 - 1)))


def play(
    steps: int, rng: np.random.Generator, start: State | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """One game: ``steps + 1`` frames and the action taken after each frame but the last."""
    state = start or random_state(rng)
    frames, actions = [render(state)], []
    for _ in range(steps):
        action = follow_ball(state, rng)
        state = step(state, action)
        actions.append(action)
        frames.append(render(state))
    return np.stack(frames), np.array(actions)


def show(frame: np.ndarray) -> str:
    return "\n".join("".join("█" if v > 0.5 else "·" for v in row) for row in frame)


def main() -> None:
    rng = seed_everything(0)
    state = replace(random_state(rng), x=5, y=12, vx=1, vy=1, paddle=7)
    for _ in range(3):
        print(show(render(state)[10:]), "\n")
        state = step(state, 0)


if __name__ == "__main__":
    main()
