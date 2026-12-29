"""Write the data the backpropagation lesson's page shows.

    uv run python -m lessons.m02_neural_networks.l03_backprop.export

Files, under web/public/data/m02_neural_networks/l03_backprop/:

* ``graphs.json``: three small computation graphs (a one-weight model, a value
  used twice, one neuron with a loss), each with its forward values, every
  chain-rule multiplication of the backward pass, and the result of one
  gradient-descent step. The page replays them, and its own engine is tested
  against these numbers.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m02_neural_networks.l03_backprop.graph import EXAMPLES, TRAINABLE, descend, trace

LESSON = "m02_neural_networks/l03_backprop"
SEED = 0

# Step sizes for the "now take one step downhill" part of each example.
LEARNING_RATES = {"chain": 0.01, "reuse": 0.1, "neuron": 0.1}
TITLES = {
    "chain": "One weight: L = (w·x − y)²",
    "reuse": "A value used twice: L = (x + y)·x",
    "neuron": "One neuron: L = (tanh(x1·w1 + x2·w2 + b) − y)²",
}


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


def main() -> None:
    write_json(LESSON, "graphs", graphs(), seed=SEED, digits=None)
    print(f"Wrote 1 file for {LESSON}")


if __name__ == "__main__":
    main()
