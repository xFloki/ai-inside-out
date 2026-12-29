"""Train the three world models the page compares and save them under .cache/.

uv run python -m lessons.m09_generative_media.l07_video_and_world_models.train

About one minute on 4 CPU cores.
"""

from __future__ import annotations

import time

import torch

from lessons.common.data import cache_dir
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l07_video_and_world_models.model import (
    WorldModel,
    record_games,
    still_correct,
    train,
)

CHECKPOINT = "m09_l07_world_models.pt"


def main() -> None:
    rng = seed_everything(0)
    games = record_games(1500, 100, rng)
    unseen = record_games(200, 151, rng)
    models: dict[str, WorldModel] = {}
    started = time.time()

    def report(name: str, model: WorldModel) -> None:
        models[name] = model
        right = still_correct(model, unseen)
        line = "  ".join(f"{n}: {right[n - 1]:.0%}" for n in (1, 10, 50, 150))
        print(f"{name:10s} {time.time() - started:4.0f} s   still right after {line}", flush=True)

    model = WorldModel(n_frames=1)
    train(model, games, steps=4000)
    report("one_frame", model)

    model = WorldModel()
    train(model, games, steps=2000)
    report("short", model)

    model = WorldModel()
    train(model, games, steps=8000)
    report("long", model)

    torch.save({name: m.state_dict() for name, m in models.items()}, cache_dir() / CHECKPOINT)


if __name__ == "__main__":
    main()
