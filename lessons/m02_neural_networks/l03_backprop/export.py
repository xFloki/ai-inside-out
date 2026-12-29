"""Write the data the backpropagation lesson's page shows.

    uv run python -m lessons.m02_neural_networks.l03_backprop.export

Files, under web/public/data/m02_neural_networks/l03_backprop/:

* ``graphs.json``: three small computation graphs (a one-weight model, a value
  used twice, one neuron with a loss), each with its forward values, every
  chain-rule multiplication of the backward pass, and the result of one
  gradient-descent step. The page replays them, and its own engine is tested
  against these numbers;
* ``autograd_training.json``: the loss curve of a 2-4-4-1 network trained on
  the moons dataset with the array version of the engine.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l03_backprop.graph import EXAMPLES, TRAINABLE, descend, trace
from lessons.m02_neural_networks.l03_backprop.tensor import init_mlp, moons, train

LESSON = "m02_neural_networks/l03_backprop"
SEED = 0

# Step sizes for the "now take one step downhill" part of each example.
LEARNING_RATES = {"chain": 0.01, "reuse": 0.1, "neuron": 0.1}
TITLES = {
    "chain": "One weight: L = (w·x − y)²",
    "reuse": "A value used twice: L = (x + y)·x",
    "neuron": "One neuron: L = (tanh(x1·w1 + x2·w2 + b) − y)²",
}

MLP_SIZES = [2, 4, 4, 1]
MLP_LR = 0.3
MLP_STEPS = 1500
CURVE_EVERY = 10


def graphs() -> dict:
    out = {}
    for name, build in EXAMPLES.items():
        graph = trace(build())
        inputs = {n["label"]: n["value"] for n in graph["nodes"] if not n["parents"]}
        out[name] = {
            "title": TITLES[name],
            "inputs": inputs,
            "trainable": TRAINABLE[name],
            **graph,
            "update": descend(name, LEARNING_RATES[name]),
        }
    return {"order": list(EXAMPLES), "graphs": out}


def autograd_training() -> dict:
    rng = seed_everything(SEED)
    X, y = moons()
    layers = init_mlp(MLP_SIZES, rng)
    losses = train(layers, X, y, lr=MLP_LR, steps=MLP_STEPS)
    return {
        "dataset": "moons",
        "sizes": MLP_SIZES,
        "lr": MLP_LR,
        "steps": MLP_STEPS,
        "curve": {"every": CURVE_EVERY, "loss": losses[::CURVE_EVERY]},
        "first_loss": losses[0],
        "final_loss": losses[-1],
    }


def main() -> None:
    write_json(LESSON, "graphs", graphs(), seed=SEED, digits=None)
    write_json(LESSON, "autograd_training", autograd_training(), seed=SEED)
    print(f"Wrote 2 files for {LESSON}")


if __name__ == "__main__":
    main()
