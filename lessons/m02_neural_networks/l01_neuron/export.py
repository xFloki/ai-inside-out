"""Write the data the neuron lesson's page shows.

    uv run python -m lessons.m02_neural_networks.l01_neuron.export

Files, under web/public/data/m02_neural_networks/l01_neuron/:

* ``activations.json``: each activation sampled on a grid of weighted sums (the
  curves on the page, and the reference the browser code is tested against);
* ``gates.json``: the AND, OR and XOR truth tables and what the perceptron rule
  does on each, pass by pass;
* ``xor_network.json``: the hand-built three-neuron XOR network, its outputs
  with and without the hidden activation, and the single neuron it collapses to;
* ``points.json``: a small two-cluster dataset for the playground, plus the
  neuron's output on a few reference inputs.
"""

from __future__ import annotations

import numpy as np

from lessons.common.data import toy_2d
from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m02_neural_networks.l01_neuron.neuron import (
    ACTIVATIONS,
    GATE_INPUTS,
    GATE_TARGETS,
    XOR_HIDDEN_B,
    XOR_HIDDEN_W,
    XOR_OUT_B,
    XOR_OUT_W,
    collapse,
    identity,
    neuron,
    step,
    train_perceptron,
    xor_network,
)

LESSON = "m02_neural_networks/l01_neuron"
SEED = 0
CURVE_NAMES = ("step", "sigmoid", "tanh", "relu")


def activation_curves() -> dict:
    z = np.round(np.linspace(-6.0, 6.0, 121), 1)  # every 0.1 from -6 to 6
    return {"z": z, "curves": {name: ACTIVATIONS[name](z) for name in CURVE_NAMES}}


def gates() -> dict:
    out = {"inputs": GATE_INPUTS.astype(int), "gates": {}}
    for name, y in GATE_TARGETS.items():
        w, b, history = train_perceptron(GATE_INPUTS, y)
        out["gates"][name] = {
            "targets": y.astype(int),
            "learned": history[-1]["mistakes"] == 0,
            "w": w,
            "b": b,
            "history": history,
        }
    return out


def xor_by_hand() -> dict:
    hidden_pre = GATE_INPUTS @ XOR_HIDDEN_W.T + XOR_HIDDEN_B  # (4, 2)
    W, b = collapse(XOR_HIDDEN_W, XOR_HIDDEN_B, XOR_OUT_W[None, :], np.array([XOR_OUT_B]))
    return {
        "inputs": GATE_INPUTS.astype(int),
        "hidden": {"w": XOR_HIDDEN_W, "b": XOR_HIDDEN_B},
        "out": {"w": XOR_OUT_W, "b": XOR_OUT_B},
        "with_step": {
            "hidden": step(hidden_pre),
            "output": xor_network(GATE_INPUTS).astype(int),
        },
        "without_activation": {
            "hidden": hidden_pre,
            "output": xor_network(GATE_INPUTS, identity).astype(int),
            "collapsed": {"w": W[0], "b": b[0]},
        },
    }


def playground_points() -> dict:
    X, y = toy_2d("blobs", 40, noise=0.05, seed=SEED)
    # Reference outputs: the browser's neuron must reproduce these numbers.
    w, b = np.array([0.5, -1.0]), 1.0
    probes = np.array([[2.0, 3.0], [0.0, 0.0], [-1.0, 0.5], [0.8, -0.4]])
    return {
        "points": {"x": X, "y": y},
        "reference": {
            "w": w,
            "b": b,
            "inputs": probes,
            "z": probes @ w + b,
            "outputs": {name: neuron(probes, w, b, ACTIVATIONS[name]) for name in CURVE_NAMES},
        },
    }


def main() -> None:
    seed_everything(SEED)
    write_json(LESSON, "activations", activation_curves(), seed=SEED)
    write_json(LESSON, "gates", gates(), seed=SEED)
    write_json(LESSON, "xor_network", xor_by_hand(), seed=SEED)
    write_json(LESSON, "points", playground_points(), seed=SEED)
    print(f"Wrote 4 files for {LESSON}")


if __name__ == "__main__":
    main()
