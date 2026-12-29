"""LSTM and GRU steps from scratch in NumPy.

Both replace the plain RNN's "overwrite the memory at every step" with gates:
numbers between 0 and 1, computed from the input and the memory, that decide
how much to keep, how much to write and how much to show.

The parameters are laid out as PyTorch lays them out (`weight_ih`, `weight_hh`,
`bias_ih`, `bias_hh`, gates stacked along the first axis), so the tests can copy
weights from `torch.nn.LSTMCell` and `torch.nn.GRUCell` and compare.

    uv run python -m lessons.m02_neural_networks.l06_sequences.gates
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything

Params = dict[str, np.ndarray]


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-z))


def init_cell(n_gates: int, input_size: int, hidden_size: int, rng: np.random.Generator) -> Params:
    """Random parameters for a cell with n_gates blocks (4 for an LSTM, 3 for a GRU)."""
    scale = 1.0 / np.sqrt(hidden_size)
    return {
        "weight_ih": rng.uniform(-scale, scale, size=(n_gates * hidden_size, input_size)),
        "weight_hh": rng.uniform(-scale, scale, size=(n_gates * hidden_size, hidden_size)),
        "bias_ih": rng.uniform(-scale, scale, size=n_gates * hidden_size),
        "bias_hh": rng.uniform(-scale, scale, size=n_gates * hidden_size),
    }


# region: lstm
def lstm_step(
    p: Params, x: np.ndarray, h: np.ndarray, c: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """One LSTM step. h is what the cell shows, c is what it remembers (the cell state)."""
    z = p["weight_ih"] @ x + p["bias_ih"] + p["weight_hh"] @ h + p["bias_hh"]  # (4 * hidden,)
    zi, zf, zg, zo = np.split(z, 4)
    i = sigmoid(zi)  # input gate: how much of the new candidate to write
    f = sigmoid(zf)  # forget gate: how much of the old memory to keep
    g = np.tanh(zg)  # the candidate: what could be written
    o = sigmoid(zo)  # output gate: how much of the memory to show
    c_new = f * c + i * g  # keep some, add some: no weight matrix, no tanh in the way
    h_new = o * np.tanh(c_new)
    return h_new, c_new


# endregion


# region: gru
def gru_step(p: Params, x: np.ndarray, h: np.ndarray) -> np.ndarray:
    """One GRU step: an LSTM's idea with two gates and a single state vector."""
    zi = p["weight_ih"] @ x + p["bias_ih"]  # (3 * hidden,)
    zh = p["weight_hh"] @ h + p["bias_hh"]
    ir, iz, in_ = np.split(zi, 3)
    hr, hz, hn = np.split(zh, 3)
    r = sigmoid(ir + hr)  # reset gate: how much of the old memory the candidate may look at
    z = sigmoid(iz + hz)  # update gate: how much of the old memory to keep
    n = np.tanh(in_ + r * hn)  # the candidate
    return (1.0 - z) * n + z * h  # blend: z = 1 copies the old memory unchanged


# endregion


def main() -> None:
    rng = seed_everything(0)
    hidden_size, input_size = 4, 3
    x = rng.normal(size=input_size)
    lstm = init_cell(4, input_size, hidden_size, rng)
    h, c = lstm_step(lstm, x, np.zeros(hidden_size), np.zeros(hidden_size))
    print("LSTM  h:", np.round(h, 3), " c:", np.round(c, 3))
    gru = init_cell(3, input_size, hidden_size, rng)
    print("GRU   h:", np.round(gru_step(gru, x, np.zeros(hidden_size)), 3))

    # The point of the gates: with the forget gate open and the input gate shut,
    # the cell state passes through a step unchanged.
    lstm["bias_ih"][hidden_size : 2 * hidden_size] = 20.0  # forget gate -> 1
    lstm["bias_ih"][:hidden_size] = -20.0  # input gate -> 0
    c0 = np.array([0.5, -0.25, 1.0, 0.0])
    _, c1 = lstm_step(lstm, x, np.zeros(hidden_size), c0)
    print("cell state before:", c0, " after one step with f=1, i=0:", np.round(c1, 3))


if __name__ == "__main__":
    main()
