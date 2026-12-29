"""A tiny automatic-differentiation engine for single numbers.

A ``Value`` is a number that remembers how it was computed: which values it
came from (its parents) and how sensitive it is to each of them (the local
derivatives). Calling ``backward()`` on the final value walks that record in
reverse and applies the chain rule once per edge. That walk is backpropagation.

The design follows Andrej Karpathy's micrograd, with one change that makes the
chain rule visible: every node stores its local derivatives as plain numbers
instead of a hidden function.

Run the demo:

    uv run python -m lessons.m02_neural_networks.l03_backprop.engine
"""

from __future__ import annotations

import math


# region: value
class Value:
    """A number, the operation that produced it, and room for a gradient."""

    def __init__(self, data: float, parents: tuple[Value, ...] = (), op: str = "", label: str = ""):
        self.data = float(data)
        self.grad = 0.0  # d(final output) / d(this value), filled in by backward()
        self.parents = parents  # the values this one was computed from
        self.local_grads: tuple[float, ...] = ()  # d(this value) / d(each parent)
        self.op = op
        self.label = label

    def __repr__(self) -> str:
        return f"Value(data={self.data:.4g}, grad={self.grad:.4g})"

    # endregion

    # region: ops
    def __add__(self, other: Value | float) -> Value:
        other = as_value(other)
        out = Value(self.data + other.data, (self, other), "+")
        out.local_grads = (1.0, 1.0)  # a sum passes a nudge through unchanged
        return out

    def __mul__(self, other: Value | float) -> Value:
        other = as_value(other)
        out = Value(self.data * other.data, (self, other), "*")
        out.local_grads = (other.data, self.data)  # each side is scaled by the other
        return out

    def tanh(self) -> Value:
        t = math.tanh(self.data)
        out = Value(t, (self,), "tanh")
        out.local_grads = (1 - t**2,)
        return out

    # endregion

    def __sub__(self, other: Value | float) -> Value:
        other = as_value(other)
        out = Value(self.data - other.data, (self, other), "-")
        out.local_grads = (1.0, -1.0)
        return out

    def __truediv__(self, other: Value | float) -> Value:
        other = as_value(other)
        out = Value(self.data / other.data, (self, other), "/")
        out.local_grads = (1 / other.data, -self.data / other.data**2)
        return out

    def __pow__(self, exponent: float) -> Value:
        if not isinstance(exponent, (int, float)):
            raise TypeError("Only constant exponents are supported: write x**2, not x**y.")
        out = Value(self.data**exponent, (self,), f"**{exponent:g}")
        out.local_grads = (exponent * self.data ** (exponent - 1),)
        return out

    def __neg__(self) -> Value:
        out = Value(-self.data, (self,), "neg")
        out.local_grads = (-1.0,)
        return out

    def relu(self) -> Value:
        out = Value(max(0.0, self.data), (self,), "relu")
        out.local_grads = (1.0 if self.data > 0 else 0.0,)
        return out

    def sigmoid(self) -> Value:
        s = 1 / (1 + math.exp(-self.data))
        out = Value(s, (self,), "sigmoid")
        out.local_grads = (s * (1 - s),)
        return out

    def exp(self) -> Value:
        e = math.exp(self.data)
        out = Value(e, (self,), "exp")
        out.local_grads = (e,)
        return out

    def log(self) -> Value:
        out = Value(math.log(self.data), (self,), "log")
        out.local_grads = (1 / self.data,)
        return out

    def __radd__(self, other: float) -> Value:
        return as_value(other) + self

    def __rmul__(self, other: float) -> Value:
        return as_value(other) * self

    def __rsub__(self, other: float) -> Value:
        return as_value(other) - self

    def __rtruediv__(self, other: float) -> Value:
        return as_value(other) / self

    # region: backward
    def backward(self) -> None:
        """Fill in ``grad`` for every value this one depends on."""
        order = topological_order(self)  # parents always come before their children
        for node in order:
            node.grad = 0.0
        self.grad = 1.0  # d(self) / d(self)
        for node in reversed(order):  # from the output back towards the inputs
            for parent, local_grad in zip(node.parents, node.local_grads):
                parent.grad += local_grad * node.grad  # the chain rule, one edge at a time

    # endregion


def as_value(x: Value | float) -> Value:
    """Wrap plain numbers so they can take part in the graph as constants."""
    return x if isinstance(x, Value) else Value(x)


# region: topo
def topological_order(root: Value) -> list[Value]:
    """Every value ``root`` depends on, each one after all of its parents."""
    order: list[Value] = []
    seen: set[int] = set()

    def visit(node: Value) -> None:
        if id(node) in seen:
            return
        seen.add(id(node))
        for parent in node.parents:
            visit(parent)
        order.append(node)

    visit(root)
    return order


# endregion


def numerical_gradient(f, inputs: list[float], eps: float = 1e-6) -> list[float]:
    """Slope of ``f`` along each input, measured by nudging it. Slow, but hard to get wrong."""
    grads = []
    for i in range(len(inputs)):
        up = [*inputs[:i], inputs[i] + eps, *inputs[i + 1 :]]
        down = [*inputs[:i], inputs[i] - eps, *inputs[i + 1 :]]
        grads.append((f(*up) - f(*down)) / (2 * eps))
    return grads


def main() -> None:
    # The lesson's running example: one tanh neuron and a squared error.
    x1, x2 = Value(2.0, label="x1"), Value(3.0, label="x2")
    w1, w2, b = Value(0.5, label="w1"), Value(-1.0, label="w2"), Value(1.0, label="b")
    y = Value(1.0, label="y")

    z = x1 * w1 + x2 * w2 + b
    a = z.tanh()
    loss = (a - y) ** 2
    loss.backward()

    print(f"z = {z.data:+.4f}   a = tanh(z) = {a.data:+.4f}   loss = {loss.data:.4f}")
    for v in (w1, w2, b):
        print(f"  d loss / d {v.label} = {v.grad:+.4f}")

    def f(w1, w2, b):
        return (math.tanh(2.0 * w1 + 3.0 * w2 + b) - 1.0) ** 2

    print("  measured by nudging:", [f"{g:+.4f}" for g in numerical_gradient(f, [0.5, -1.0, 1.0])])


if __name__ == "__main__":
    main()
