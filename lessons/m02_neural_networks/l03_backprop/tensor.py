"""The same engine for whole arrays: enough autograd to train a neural network.

``engine.Value`` tracks one number at a time, which is perfect for seeing the
chain rule and far too slow for real work. A ``Tensor`` wraps a NumPy array, so
one node of the graph stands for a whole layer. The backward pass is the same
walk; the only change is that "local derivative times upstream gradient" is now
an array expression, written once per operation.

Run the demo (trains a 2-4-4-1 network on the moons dataset, about a second):

    uv run python -m lessons.m02_neural_networks.l03_backprop.tensor
"""

from __future__ import annotations

import itertools
from collections.abc import Callable

import numpy as np

from lessons.common.data import toy_2d
from lessons.common.seeds import seed_everything


def unbroadcast(grad: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """Undo NumPy broadcasting: sum ``grad`` back down to ``shape``.

    Adding a bias of shape (4,) to a batch of shape (200, 4) copies the bias 200
    times. Each copy sends back a gradient, and a value used many times adds
    its gradients up.
    """
    while grad.ndim > len(shape):
        grad = grad.sum(axis=0)
    for axis, size in enumerate(shape):
        if size == 1 and grad.shape[axis] != 1:
            grad = grad.sum(axis=axis, keepdims=True)
    return grad


# region: tensor
class Tensor:
    """An array, the operation that produced it, and room for a gradient of the same shape."""

    def __init__(self, data, parents: tuple[Tensor, ...] = (), op: str = ""):
        self.data = np.asarray(data, dtype=np.float64)
        self.grad = np.zeros_like(self.data)
        self.parents = parents
        self.op = op
        # Given this tensor's gradient, returns the gradient for each parent.
        self.backward_fn: Callable[[np.ndarray], tuple[np.ndarray, ...]] | None = None

    def __matmul__(self, other: Tensor) -> Tensor:
        out = Tensor(self.data @ other.data, (self, other), "@")
        out.backward_fn = lambda g: (g @ other.data.T, self.data.T @ g)
        return out

    def __add__(self, other: Tensor) -> Tensor:
        out = Tensor(self.data + other.data, (self, other), "+")
        out.backward_fn = lambda g: (
            unbroadcast(g, self.data.shape),
            unbroadcast(g, other.data.shape),
        )
        return out

    def tanh(self) -> Tensor:
        t = np.tanh(self.data)
        out = Tensor(t, (self,), "tanh")
        out.backward_fn = lambda g: (g * (1 - t**2),)
        return out

    # endregion

    def __mul__(self, other: Tensor) -> Tensor:
        out = Tensor(self.data * other.data, (self, other), "*")
        out.backward_fn = lambda g: (
            unbroadcast(g * other.data, self.data.shape),
            unbroadcast(g * self.data, other.data.shape),
        )
        return out

    def __sub__(self, other: Tensor) -> Tensor:
        out = Tensor(self.data - other.data, (self, other), "-")
        out.backward_fn = lambda g: (
            unbroadcast(g, self.data.shape),
            unbroadcast(-g, other.data.shape),
        )
        return out

    @property
    def T(self) -> Tensor:
        out = Tensor(self.data.T, (self,), "T")
        out.backward_fn = lambda g: (g.T,)
        return out

    def relu(self) -> Tensor:
        out = Tensor(np.maximum(0.0, self.data), (self,), "relu")
        out.backward_fn = lambda g: (g * (self.data > 0),)
        return out

    def sigmoid(self) -> Tensor:
        s = 1 / (1 + np.exp(-self.data))
        out = Tensor(s, (self,), "sigmoid")
        out.backward_fn = lambda g: (g * s * (1 - s),)
        return out

    def softplus(self) -> Tensor:
        """log(1 + e^x), computed without overflow. Its slope is the sigmoid."""
        out = Tensor(np.logaddexp(0.0, self.data), (self,), "softplus")
        out.backward_fn = lambda g: (g / (1 + np.exp(-self.data)),)
        return out

    def sum(self) -> Tensor:
        out = Tensor(self.data.sum(), (self,), "sum")
        out.backward_fn = lambda g: (np.full_like(self.data, g),)
        return out

    def mean(self) -> Tensor:
        out = Tensor(self.data.mean(), (self,), "mean")
        out.backward_fn = lambda g: (np.full_like(self.data, g / self.data.size),)
        return out

    # region: tensor_backward
    def backward(self) -> None:
        """Same walk as ``Value.backward``: reverse topological order, chain rule per edge."""
        order: list[Tensor] = []
        seen: set[int] = set()

        def visit(node: Tensor) -> None:
            if id(node) not in seen:
                seen.add(id(node))
                for parent in node.parents:
                    visit(parent)
                order.append(node)

        visit(self)
        for node in order:
            node.grad = np.zeros_like(node.data)
        self.grad = np.ones_like(self.data)
        for node in reversed(order):
            if node.backward_fn is None:
                continue  # an input: nothing further back
            for parent, parent_grad in zip(node.parents, node.backward_fn(node.grad)):
                parent.grad = parent.grad + parent_grad

    # endregion


# One layer is its weights W, shape (n_out, n_in), and its biases b, shape (n_out,).
Layers = list[tuple[Tensor, Tensor]]


# region: tensor_mlp
def init_mlp(sizes: list[int], rng: np.random.Generator) -> Layers:
    """Random weights and zero biases for a network such as sizes = [2, 4, 4, 1]."""
    layers = []
    for n_in, n_out in itertools.pairwise(sizes):
        W = rng.normal(size=(n_out, n_in)) / np.sqrt(n_in)
        layers.append((Tensor(W), Tensor(np.zeros(n_out))))
    return layers


def mlp_loss(layers: Layers, X: Tensor, y: Tensor) -> Tensor:
    """Forward pass and cross-entropy loss, written with ordinary operators."""
    h = X
    for i, (W, b) in enumerate(layers):
        h = h @ W.T + b  # (batch, n_out)
        if i < len(layers) - 1:
            h = h.tanh()
    z = h  # (batch, 1): the output neuron's weighted sum, before its sigmoid
    # Cross-entropy of sigmoid(z) against y, rearranged so it cannot overflow.
    return (z.softplus() - y * z).mean()


def train(layers: Layers, X: np.ndarray, y: np.ndarray, *, lr: float, steps: int) -> list[float]:
    """Gradient descent where every gradient comes from ``backward()``."""
    X, y = Tensor(X), Tensor(y.reshape(-1, 1))
    losses = []
    for _ in range(steps):
        loss = mlp_loss(layers, X, y)
        loss.backward()  # no hand-written gradient formulas anywhere
        for W, b in layers:
            W.data -= lr * W.grad
            b.data -= lr * b.grad
        losses.append(float(loss.data))
    losses.append(float(mlp_loss(layers, X, y).data))
    return losses


# endregion


def moons() -> tuple[np.ndarray, np.ndarray]:
    """The two-moons toy dataset, rounded to 3 decimals: X (200, 2) and y (200,)."""
    X, y = toy_2d("moons", 200)
    return np.round(X.astype(np.float64), 3), y.astype(np.float64)


def main() -> None:
    rng = seed_everything(0)
    X, y = moons()
    layers = init_mlp([2, 4, 4, 1], rng)
    losses = train(layers, X, y, lr=0.3, steps=1500)
    print(
        f"2-4-4-1 network on moons, trained with our autograd: loss {losses[0]:.3f} -> {losses[-1]:.3f}"
    )


if __name__ == "__main__":
    main()
