"""Export the data that the "Training in practice" page shows.

    uv run python -m lessons.m02_neural_networks.l04_training_in_practice.export

Writes to web/public/data/m02_neural_networks/l04_training_in_practice/:

* ``surfaces.json``: the loss surfaces of the optimizer race (domains, starting
  points, default learning rates, and the 64 points of the line fit);
* ``reference_runs.json``: the paths the NumPy optimizers take on every surface,
  at full precision. The browser runs its own copy of the optimizers so that you
  can drag the start and the learning rate; that copy is tested against these paths;
* ``experiments.json``: the five experiments of `experiments.py`.

Running it twice gives identical files.
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l04_training_in_practice import experiments
from lessons.m02_neural_networks.l04_training_in_practice.surfaces import (
    RACERS,
    RAVINE_STEEPNESS,
    STEPS,
    SURFACES,
    default_lr,
    race,
    regression_data,
    steps_to_reach,
)

LESSON = "m02_neural_networks/l04_training_in_practice"
SEED = 0
CHECK_STEPS = [0, 1, 2, 3, 5, 10, 20, 50, 100, 150]
BATCH_SIZE = 4


def surfaces() -> dict:
    out = {}
    for surface in SURFACES.values():
        out[surface.name] = {
            "title": surface.title,
            "domain": surface.domain,
            "start": surface.start,
            "minima": surface.minima,
            "min_loss": min(surface.loss(np.array(m)) for m in surface.minima),
            "lr": surface.lr,
            "lr_adaptive": surface.lr_adaptive,
        }
    x_raw, y = regression_data()
    x_std, _ = regression_data(standardize=True)
    return {
        "steps": STEPS,
        "racers": RACERS,
        "ravine_steepness": RAVINE_STEEPNESS,
        "surfaces": out,
        "regression": {"x": x_raw, "x_standardized": x_std, "y": y},
    }


def reference_runs() -> dict:
    """Paths at the default settings, with a decaying learning rate, and with mini-batches."""
    rng = seed_everything(SEED)
    batches = np.array(
        [
            rng.choice(len(regression_data()[0]), size=BATCH_SIZE, replace=False)
            for _ in range(STEPS)
        ]
    )
    runs = []
    for surface in SURFACES.values():
        variants = [{"decay": False, "batches": None}, {"decay": True, "batches": None}]
        if surface.name.startswith("regression"):
            variants.append({"decay": False, "batches": batches})
        for variant in variants:
            for name in RACERS:
                lr = default_lr(surface, name)
                path = race(surface, name, lr, **variant)
                runs.append(
                    {
                        "surface": surface.name,
                        "optimizer": name,
                        "lr": lr,
                        "decay": variant["decay"],
                        "minibatch": variant["batches"] is not None,
                        "steps": CHECK_STEPS,
                        "path": path[CHECK_STEPS],
                        "final_loss": surface.loss(path[-1]),
                        "steps_to_reach": steps_to_reach(surface, path),
                    }
                )
    return {"runs": runs, "batch_size": BATCH_SIZE, "batches": batches}


def build() -> dict:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    return {
        "surfaces": surfaces(),
        "reference_runs": reference_runs(),
        "experiments": {
            "initialization": experiments.initialization(),
            "optimizers": experiments.optimizers_on_a_network(),
            "batch_size": experiments.batch_size(),
            "schedule": experiments.schedule(),
            "normalization": experiments.normalization(),
            "dropout": experiments.dropout(),
        },
    }


def main() -> None:
    out = build()
    write_json(LESSON, "surfaces", out["surfaces"], seed=SEED, digits=None)
    write_json(LESSON, "reference_runs", out["reference_runs"], seed=SEED, digits=None)
    write_json(LESSON, "experiments", out["experiments"], seed=SEED, digits=4)
    print(f"wrote 3 files for {LESSON}")
    for run in out["reference_runs"]["runs"]:
        if not run["decay"] and not run["minibatch"]:
            print(
                f"  {run['surface']:24s} {run['optimizer']:9s} reaches the minimum at step {run['steps_to_reach']}"
            )


if __name__ == "__main__":
    main()
