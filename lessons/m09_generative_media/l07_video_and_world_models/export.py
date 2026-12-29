"""Export the data that the "Video and world models" page shows.

    uv run python -m lessons.m09_generative_media.l07_video_and_world_models.train    # once
    uv run python -m lessons.m09_generative_media.l07_video_and_world_models.export

Writes to web/public/data/m09_generative_media/l07_video_and_world_models/:

- weights.bin    three trained world models, which the page runs in the browser
- drift.json     how often each model's dream is still exactly right, step by step
- check.json     one real game and one dream, so that the browser code can be tested
"""

from __future__ import annotations

import numpy as np
import torch

from lessons.common.data import cache_dir
from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l07_video_and_world_models.model import (
    WorldModel,
    dream,
    one_step_accuracy,
    record_games,
    still_correct,
)
from lessons.m09_generative_media.l07_video_and_world_models.train import CHECKPOINT
from lessons.m09_generative_media.l07_video_and_world_models.world import State, play

LESSON = "m09_generative_media/l07_video_and_world_models"
SEED = 0
GAMES_SEED = 1  # training starts from seed 0; another seed gives games no network has seen
MODELS = {"one_frame": 1, "short": 2, "long": 2}
START = State(x=3, y=2, vx=1, vy=1, paddle=6)


def load_models() -> dict[str, WorldModel]:
    states = torch.load(cache_dir() / CHECKPOINT, weights_only=True)
    models = {}
    for name, n_frames in MODELS.items():
        models[name] = WorldModel(n_frames)
        models[name].load_state_dict(states[name])
    return models


def build_check(model: WorldModel) -> dict:
    frames, actions = play(40, seed_everything(SEED), start=START)
    pixels = torch.tensor(frames).flatten(1)
    imagined = dream(model, pixels[0], pixels[1], torch.tensor(actions[1:]))
    return {
        "start": vars(START),
        "actions": actions,
        "ball": [divmod(int(f[:-1].argmax()), 16) for f in frames],
        "paddle": [int(f[-1].argmax()) for f in frames],
        "dream_last": imagined[-1].numpy(),
    }


def main() -> None:
    models = load_models()
    weights = {}
    for name, model in models.items():
        for key, value in model.state_dict().items():
            _, index, kind = key.split(".")  # "layers.2.weight": the third layer's matrix
            weights[f"{name}.{int(index) // 2}.{kind}"] = value
    write_tensors(LESSON, "weights", weights, seed=SEED)

    games = record_games(1000, 151, seed_everything(GAMES_SEED))
    single = {name: one_step_accuracy(model, games) for name, model in models.items()}
    drift = {name: still_correct(model, games) for name, model in models.items()}
    drift["long_rounded"] = still_correct(models["long"], games, rounded=True)
    # The same games, joined at step 100: no unfamiliar opening position.
    midway = (games[0][:, 100:], games[1][:, 100:])
    write_json(
        LESSON,
        "drift",
        {
            "games": 1000,
            "parameters": sum(p.numel() for p in models["long"].parameters()),
            "one_step": {k: float(v.mean()) for k, v in single.items()},
            "one_step_opening": {k: float(v[0]) for k, v in single.items()},
            "midway": {
                "one_step": float(one_step_accuracy(models["short"], midway).mean()),
                "after_10": float(still_correct(models["short"], midway)[9]),
            },
            "one_step_late": {k: float(v[-1]) for k, v in single.items()},
            "still_correct": {k: np.asarray(v, dtype=float) for k, v in drift.items()},
        },
        seed=SEED,
        digits=4,
    )
    write_json(LESSON, "check", build_check(models["long"]), seed=SEED)


if __name__ == "__main__":
    main()
