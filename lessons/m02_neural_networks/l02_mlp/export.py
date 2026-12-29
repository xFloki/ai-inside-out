"""Write the data the MLP lesson's page shows.

    uv run python -m lessons.m02_neural_networks.l02_mlp.export

Files, under web/public/data/m02_neural_networks/l02_mlp/:

* ``datasets.json``: the five toy datasets the playground trains on;
* ``reference_runs.json``: one NumPy training run per dataset (the playground's
  presets): starting weights at full precision, the loss at fixed steps, and the
  whole loss curve. The browser starts from the same weights, and its training
  code is tested against these losses;
* ``circle_features.json``: a trained 2-3-1 network on the circles dataset, with
  a picture of what each of its neurons computes and two points worked through
  by hand (the lesson's Intuition section);
* ``width_vs_depth.json``: three networks on the spiral, one of them wide and
  one deep with the same number of parameters (the lesson's "How wide, how deep").
"""

from __future__ import annotations

import numpy as np

from lessons.common.data import TOY_2D_DATASETS
from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l02_mlp.mlp import (
    DOMAIN,
    accuracy,
    copy_params,
    count_parameters,
    forward,
    init_mlp,
    neuron_maps,
    toy_dataset,
    train,
)

LESSON = "m02_neural_networks/l02_mlp"
SEED = 0
ACTIVATION = "tanh"
LEARNING_RATE = 0.3

# One preset per dataset: the smallest network that solves it comfortably.
PRESETS = [
    {"dataset": "blobs", "sizes": [2, 1], "steps": 300},
    {"dataset": "circles", "sizes": [2, 3, 1], "steps": 1500},
    {"dataset": "xor", "sizes": [2, 4, 1], "steps": 1500},
    {"dataset": "moons", "sizes": [2, 4, 4, 1], "steps": 1500},
    {"dataset": "spiral", "sizes": [2, 8, 8, 1], "steps": 4000},
]
CHECK_STEPS = [0, 1, 2, 5, 10, 20, 50, 100, 200, 300]  # where the browser code is compared
CURVE_EVERY = 10
# The Intuition figure: the circles preset trained for longer, so its three edges are crisp.
FEATURE_SIZES = [2, 3, 1]
FEATURE_STEPS = 3000
MAP_SIZE = 40
PROBES = {"inside": [0.1, 0.2], "outside": [0.8, 0.5]}
# Width against depth on the spiral: 2-26-1 and 2-8-8-1 both have 105 parameters.
SHAPES = [[2, 8, 1], [2, 26, 1], [2, 8, 8, 1]]
SHAPE_STEPS = 4000


def datasets() -> dict:
    out = {}
    for name in TOY_2D_DATASETS:
        X, y = toy_dataset(name)
        out[name] = {"x": X, "y": y.astype(int)}
    return {"domain": DOMAIN, "datasets": out}


def reference_run(dataset: str, sizes: list[int], steps: int) -> dict:
    rng = seed_everything(SEED)
    X, y = toy_dataset(dataset)
    params = init_mlp(sizes, rng, ACTIVATION)
    init = copy_params(params)
    losses = train(params, X, y, lr=LEARNING_RATE, steps=steps, activation=ACTIVATION)
    return {
        "dataset": dataset,
        "sizes": sizes,
        "activation": ACTIVATION,
        "lr": LEARNING_RATE,
        "steps": steps,
        "n_parameters": count_parameters(params),
        "init": init,
        "check": {"steps": CHECK_STEPS, "loss": [losses[s] for s in CHECK_STEPS]},
        "curve": {
            "every": CURVE_EVERY,
            "loss": [float(f"{loss:.5g}") for loss in losses[::CURVE_EVERY]],
        },
        "final": {"loss": losses[-1], "accuracy": accuracy(params, X, y, ACTIVATION)},
    }


def circle_features() -> dict:
    rng = seed_everything(SEED)
    X, y = toy_dataset("circles")
    params = init_mlp(FEATURE_SIZES, rng, ACTIVATION)
    losses = train(params, X, y, lr=LEARNING_RATE, steps=FEATURE_STEPS, activation=ACTIVATION)
    hidden_maps, output_map = neuron_maps(params, MAP_SIZE, ACTIVATION)
    probes = {}
    for label, point in PROBES.items():
        _, hidden, p = forward(params, np.array([point]), ACTIVATION)
        z_out = hidden[0] @ params[1]["W"][0] + params[1]["b"][0]
        probes[label] = {"x": point, "hidden": hidden[0], "z": z_out, "p": p[0, 0]}
    return {
        "sizes": FEATURE_SIZES,
        "steps": FEATURE_STEPS,
        "lr": LEARNING_RATE,
        "loss": losses[-1],
        "accuracy": accuracy(params, X, y, ACTIVATION),
        "params": params,
        "map_size": MAP_SIZE,
        "hidden_maps": hidden_maps,
        "output_map": output_map[0],
        "probes": probes,
    }


def width_vs_depth() -> dict:
    """The same data, seed, learning rate and number of steps; only the shape changes."""
    X, y = toy_dataset("spiral")
    runs = []
    for sizes in SHAPES:
        rng = seed_everything(SEED)
        params = init_mlp(sizes, rng, ACTIVATION)
        losses = train(params, X, y, lr=LEARNING_RATE, steps=SHAPE_STEPS, activation=ACTIVATION)
        runs.append(
            {
                "sizes": sizes,
                "n_parameters": count_parameters(params),
                "loss": losses[-1],
                "accuracy": accuracy(params, X, y, ACTIVATION),
            }
        )
    return {"dataset": "spiral", "lr": LEARNING_RATE, "steps": SHAPE_STEPS, "runs": runs}


def main() -> None:
    write_json(LESSON, "datasets", datasets(), seed=SEED)
    runs = {p["dataset"]: reference_run(**p) for p in PRESETS}
    write_json(LESSON, "reference_runs", {"runs": runs}, seed=SEED, digits=None)
    write_json(LESSON, "circle_features", circle_features(), seed=SEED, digits=3)
    write_json(LESSON, "width_vs_depth", width_vs_depth(), seed=SEED, digits=4)
    print(f"Wrote 4 files for {LESSON}")
    for name, run in runs.items():
        print(
            f"  {name:8s} {'-'.join(map(str, run['sizes'])):8s} "
            f"loss {run['final']['loss']:.3f}  accuracy {run['final']['accuracy']:.1%}"
        )


if __name__ == "__main__":
    main()
