"""One artificial neuron in NumPy: a weighted sum, then an activation.

The file follows the lesson in order:

1. activations: the small functions that bend the weighted sum;
2. the neuron itself, two lines long;
3. the perceptron rule, which lets a single neuron learn any pattern one
   straight line can separate (AND, OR) and never the ones it cannot (XOR);
4. why the activation matters: stacked linear layers collapse into one;
5. XOR solved by hand with three neurons, and broken again by removing the
   activation from the hidden layer.

Run the demo:

    uv run python -m lessons.m02_neural_networks.l01_neuron.neuron
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

Activation = Callable[[np.ndarray], np.ndarray]


# region: activations
def step(z: np.ndarray) -> np.ndarray:
    """All or nothing: 1 when the weighted sum reaches 0, otherwise 0."""
    return np.where(np.asarray(z) >= 0, 1.0, 0.0)


def sigmoid(z: np.ndarray) -> np.ndarray:
    """A smooth step from 0 to 1. Reads as "how strongly yes"."""
    return 1.0 / (1.0 + np.exp(-np.asarray(z, dtype=float)))


def tanh(z: np.ndarray) -> np.ndarray:
    """Like the sigmoid, but from -1 to 1 and centered on 0."""
    return np.tanh(z)


def relu(z: np.ndarray) -> np.ndarray:
    """Rectified linear unit: pass positive values through, clip the rest to 0."""
    return np.maximum(0.0, z)


def identity(z: np.ndarray) -> np.ndarray:
    """No activation at all. Kept to show what goes wrong without one."""
    return np.asarray(z, dtype=float)


ACTIVATIONS: dict[str, Activation] = {
    "step": step,
    "sigmoid": sigmoid,
    "tanh": tanh,
    "relu": relu,
    "identity": identity,
}
# endregion


# region: neuron
def neuron(
    x: np.ndarray,
    w: np.ndarray,
    b: float,
    activation: Activation = sigmoid,
) -> np.ndarray:
    """Output of one neuron for one input vector or for a batch of them.

    x: (n_inputs,) or (batch, n_inputs)    w: (n_inputs,)    b: a single number
    """
    z = x @ w + b  # weighted sum, one number per input row: () or (batch,)
    return activation(z)  # bend it


# endregion


def decision_line(w: np.ndarray, b: float) -> tuple[float, float] | None:
    """Where a two-input neuron is undecided: the line w1*x1 + w2*x2 + b = 0.

    Returned as (slope, intercept) of x2 = slope * x1 + intercept, or None when
    w2 is 0 and the line is vertical (or does not exist).
    """
    if w[1] == 0:
        return None
    return float(-w[0] / w[1]), float(-b / w[1])


# region: perceptron
def train_perceptron(
    X: np.ndarray, y: np.ndarray, *, lr: float = 1.0, max_epochs: int = 25
) -> tuple[np.ndarray, float, list[dict]]:
    """Rosenblatt's perceptron rule: nudge the line toward every point it gets wrong.

    X: (n, n_inputs)    y: (n,) of 0s and 1s
    Returns the weights, the bias and one history entry per pass over the data.
    With ``lr=1`` and 0/1 inputs every weight stays a whole number, so the
    arithmetic is exact and easy to follow by hand.
    """
    w = np.zeros(X.shape[1])
    b = 0.0
    history = []
    for epoch in range(1, max_epochs + 1):
        mistakes = 0
        for x_i, y_i in zip(X, y):
            error = y_i - neuron(x_i, w, b, step)  # 0 if right, +1 or -1 if wrong
            w = w + lr * error * x_i  # move the line toward (or away from) x_i
            b = b + lr * error
            mistakes += int(error != 0)
        history.append({"epoch": epoch, "w": w.copy(), "b": b, "mistakes": mistakes})
        if mistakes == 0:  # a full pass with no mistake: the line separates the data
            break
    return w, b, history


# endregion


# region: collapse
def two_linear_layers(
    x: np.ndarray, W1: np.ndarray, b1: np.ndarray, W2: np.ndarray, b2: np.ndarray
) -> np.ndarray:
    """Two layers of neurons with no activation in between."""
    h = x @ W1.T + b1  # (batch, n_hidden)
    return h @ W2.T + b2  # (batch, n_out)


def collapse(
    W1: np.ndarray, b1: np.ndarray, W2: np.ndarray, b2: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The single linear layer that computes exactly the same thing.

    W2 (W1 x + b1) + b2  =  (W2 W1) x + (W2 b1 + b2)
    """
    return W2 @ W1, W2 @ b1 + b2


# endregion


# region: xor
# Hidden neuron 1 is an OR gate, hidden neuron 2 is a NAND gate.
XOR_HIDDEN_W = np.array([[1.0, 1.0], [-1.0, -1.0]])  # (n_hidden=2, n_inputs=2)
XOR_HIDDEN_B = np.array([-0.5, 1.5])  # (n_hidden,)
# The output neuron is an AND gate over the two hidden neurons.
XOR_OUT_W = np.array([1.0, 1.0])  # (n_hidden,)
XOR_OUT_B = -1.5


def xor_network(x: np.ndarray, hidden_activation: Activation = step) -> np.ndarray:
    """XOR from three neurons: (x1 OR x2) AND NOT (x1 AND x2).

    x: (batch, 2). Pass ``hidden_activation=identity`` to see it stop working.
    """
    h = hidden_activation(x @ XOR_HIDDEN_W.T + XOR_HIDDEN_B)  # (batch, 2)
    return step(h @ XOR_OUT_W + XOR_OUT_B)  # (batch,)


# endregion

GATE_INPUTS = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])  # (4, 2)
GATE_TARGETS = {
    "and": np.array([0.0, 0.0, 0.0, 1.0]),
    "or": np.array([0.0, 1.0, 1.0, 1.0]),
    "xor": np.array([0.0, 1.0, 1.0, 0.0]),
}


def main() -> None:
    np.set_printoptions(precision=3, suppress=True)

    x = np.array([2.0, 3.0])
    w = np.array([0.5, -1.0])
    b = 1.0
    print("One neuron, x = [2, 3], w = [0.5, -1], b = 1")
    print(f"  weighted sum z = {x @ w + b:+.1f}")
    for name in ("step", "sigmoid", "tanh", "relu"):
        print(f"  {name:8s} -> {float(neuron(x, w, b, ACTIVATIONS[name])):.4f}")

    print("\nPerceptron rule on the logic gates")
    for gate, y in GATE_TARGETS.items():
        w, b, history = train_perceptron(GATE_INPUTS, y)
        last = history[-1]
        verdict = "learned" if last["mistakes"] == 0 else "never settles"
        print(
            f"  {gate.upper():3s}: {verdict} after {last['epoch']:2d} passes, "
            f"w = {w}, b = {b:+.1f}, mistakes in last pass = {last['mistakes']}"
        )

    print("\nXOR with three neurons")
    print(f"  with a step in the hidden layer:  {xor_network(GATE_INPUTS)}")
    print(f"  with no activation in the middle: {xor_network(GATE_INPUTS, identity)}")
    W, bias = collapse(XOR_HIDDEN_W, XOR_HIDDEN_B, XOR_OUT_W[None, :], np.array([XOR_OUT_B]))
    print(f"  ...because the three neurons collapse into one: w = {W[0]}, b = {bias[0]:+.1f}")


if __name__ == "__main__":
    main()
