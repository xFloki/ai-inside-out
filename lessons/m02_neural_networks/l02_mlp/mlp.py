"""A multilayer perceptron (MLP) in NumPy: layers of neurons, trained by gradient descent.

The network takes a point (x1, x2) and outputs the probability that it belongs
to class 1. The file follows the lesson in order: build the layers, run a
point through them, measure the error, work out which way to move every weight,
and repeat.

Run the demo (trains one small network per toy dataset, a few seconds):

    uv run python -m lessons.m02_neural_networks.l02_mlp.mlp
"""

from __future__ import annotations

import itertools

import numpy as np

from lessons.common.seeds import seed_everything

Params = list[dict[str, np.ndarray]]


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-z))


def relu(z: np.ndarray) -> np.ndarray:
    return np.maximum(0.0, z)


HIDDEN_ACTIVATIONS = {"tanh": np.tanh, "relu": relu}


# region: init
def init_mlp(sizes: list[int], rng: np.random.Generator, activation: str = "tanh") -> Params:
    """Random starting weights for a network such as sizes = [2, 4, 4, 1].

    Each layer holds W of shape (n_out, n_in), one row of weights per neuron,
    and b of shape (n_out,), one bias per neuron.
    """
    gain = 2.0 if activation == "relu" else 1.0  # ReLU silences half its inputs, so start larger
    params = []
    for n_in, n_out in itertools.pairwise(sizes):
        W = rng.normal(size=(n_out, n_in)) * np.sqrt(gain / n_in)
        params.append({"W": W, "b": np.zeros(n_out)})
    return params


# endregion


# region: forward
def forward(params: Params, X: np.ndarray, activation: str = "tanh") -> list[np.ndarray]:
    """Run a batch of points through the network and keep every layer's output.

    X: (batch, n_inputs). Returns [X, h1, ..., p]: the input, each hidden
    layer's activations (batch, n_neurons), and the final probabilities (batch, 1).
    """
    act = HIDDEN_ACTIVATIONS[activation]
    outputs = [X]
    for i, layer in enumerate(params):
        z = outputs[-1] @ layer["W"].T + layer["b"]  # every neuron's weighted sum: (batch, n_out)
        is_last = i == len(params) - 1
        outputs.append(sigmoid(z) if is_last else act(z))
    return outputs


def predict(params: Params, X: np.ndarray, activation: str = "tanh") -> np.ndarray:
    """Probability of class 1 for each point: (batch,)."""
    return forward(params, X, activation)[-1][:, 0]


# endregion


# region: loss
def cross_entropy(p: np.ndarray, y: np.ndarray) -> float:
    """Average surprise of the true labels y (0 or 1) under the predictions p."""
    p = np.clip(p, 1e-12, 1 - 1e-12)  # log(0) is -infinity; stay a hair away from it
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


# endregion


# region: backward
def backward(
    params: Params, outputs: list[np.ndarray], y: np.ndarray, activation: str = "tanh"
) -> Params:
    """Gradient of the loss with respect to every weight and bias.

    Works from the output back to the input, one layer at a time. The next
    lesson derives each line; here it is enough to see that it is short.
    """
    grads: Params = [{} for _ in params]
    # For a sigmoid output with cross-entropy, d loss / d z is simply (p - y) / batch.
    delta = (outputs[-1] - y[:, None]) / len(y)  # (batch, 1)
    for i in reversed(range(len(params))):
        grads[i] = {"W": delta.T @ outputs[i], "b": delta.sum(axis=0)}
        if i > 0:
            h = outputs[i]  # this hidden layer's activations: (batch, n_in)
            slope = 1 - h**2 if activation == "tanh" else (h > 0).astype(float)
            delta = (delta @ params[i]["W"]) * slope  # blame passed one layer back
    return grads


# endregion


# region: train
def gradient_step(
    params: Params, X: np.ndarray, y: np.ndarray, lr: float, activation: str = "tanh"
) -> float:
    """One step of gradient descent on the whole dataset. Returns the loss before the step."""
    outputs = forward(params, X, activation)
    loss = cross_entropy(outputs[-1][:, 0], y)
    grads = backward(params, outputs, y, activation)
    for layer, grad in zip(params, grads):
        layer["W"] -= lr * grad["W"]
        layer["b"] -= lr * grad["b"]
    return loss


def train(
    params: Params,
    X: np.ndarray,
    y: np.ndarray,
    *,
    lr: float = 0.3,
    steps: int = 1000,
    activation: str = "tanh",
) -> list[float]:
    """Train in place. Returns the loss before each step, then the final loss."""
    losses = [gradient_step(params, X, y, lr, activation) for _ in range(steps)]
    losses.append(cross_entropy(predict(params, X, activation), y))
    return losses


# endregion


def accuracy(params: Params, X: np.ndarray, y: np.ndarray, activation: str = "tanh") -> float:
    """Share of points on the right side of the 0.5 threshold."""
    return float(np.mean((predict(params, X, activation) >= 0.5) == (y == 1)))


def count_parameters(params: Params) -> int:
    return sum(layer["W"].size + layer["b"].size for layer in params)


def copy_params(params: Params) -> Params:
    return [{"W": layer["W"].copy(), "b": layer["b"].copy()} for layer in params]


# What the page shows of the input plane: the toy datasets live roughly inside [-1, 1]².
DOMAIN = (-1.3, 1.3)


def toy_dataset(name: str, n: int = 200) -> tuple[np.ndarray, np.ndarray]:
    """One of the course's toy 2D datasets, rounded to 3 decimals.

    The rounding means the page can ship the points as short text and the
    browser trains on exactly the numbers NumPy trained on.
    """
    from lessons.common.data import toy_2d

    X, y = toy_2d(name, n)
    return np.round(X.astype(np.float64), 3), y.astype(np.float64)


def grid_points(n: int) -> np.ndarray:
    """Centers of an n x n grid over DOMAIN, row by row from the top: (n * n, 2)."""
    lo, hi = DOMAIN
    centers = lo + (np.arange(n) + 0.5) * (hi - lo) / n
    x1, x2 = np.meshgrid(centers, centers[::-1])  # first row is the top of the picture
    return np.stack([x1.ravel(), x2.ravel()], axis=1)


def neuron_maps(params: Params, n: int = 32, activation: str = "tanh") -> list[np.ndarray]:
    """What every neuron computes over the whole input plane.

    Returns one array per layer (hidden layers, then the output), each of shape
    (n_neurons, n, n): a small picture per neuron. Layer 1 pictures are always
    straight edges; deeper pictures are built out of the ones before.
    """
    outputs = forward(params, grid_points(n), activation)[1:]
    return [layer.T.reshape(-1, n, n) for layer in outputs]


def main() -> None:
    demos = [
        ("blobs", [2, 1], 300),
        ("circles", [2, 3, 1], 1500),
        ("xor", [2, 4, 1], 1500),
        ("moons", [2, 4, 4, 1], 1500),
        ("spiral", [2, 8, 8, 1], 4000),
    ]
    print(
        f"{'dataset':8s} {'layers':14s} {'params':>7s} {'steps':>6s} {'loss':>16s} {'accuracy':>9s}"
    )
    for name, sizes, steps in demos:
        rng = seed_everything(0)
        X, y = toy_dataset(name)
        params = init_mlp(sizes, rng)
        losses = train(params, X, y, lr=0.3, steps=steps)
        print(
            f"{name:8s} {'-'.join(map(str, sizes)):14s} {count_parameters(params):7d} {steps:6d} "
            f"{losses[0]:7.3f} -> {losses[-1]:.3f} {accuracy(params, X, y):9.1%}"
        )


if __name__ == "__main__":
    main()
