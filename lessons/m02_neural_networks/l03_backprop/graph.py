"""Turn a ``Value`` expression into data a page can draw and step through.

``trace`` records the computation graph (nodes and edges), the order of the
forward pass, and every single multiplication of the backward pass, so the
site can replay backpropagation one edge at a time.

    uv run python -m lessons.m02_neural_networks.l03_backprop.graph
"""

from __future__ import annotations

from lessons.m02_neural_networks.l03_backprop.engine import Value, topological_order


def trace(root: Value) -> dict:
    """The graph under ``root`` as plain data, with a step-by-step backward pass.

    Calls ``root.backward()``, so every value's ``grad`` is filled in afterwards.
    """
    order = topological_order(root)
    ids = {id(node): index for index, node in enumerate(order)}
    root.backward()

    nodes = [
        {
            "id": ids[id(node)],
            "label": node.label,
            "op": node.op,
            "value": node.data,
            "grad": node.grad,
            "parents": [ids[id(p)] for p in node.parents],
            "local_grads": list(node.local_grads),
        }
        for node in order
    ]

    # Replay the backward pass, writing down each use of the chain rule.
    running = [0.0] * len(order)
    running[ids[id(root)]] = 1.0
    backward_steps = []
    for node in reversed(order):
        if not node.parents:
            continue  # inputs have nobody to pass a gradient to
        upstream = running[ids[id(node)]]
        pushes = []
        for parent, local_grad in zip(node.parents, node.local_grads):
            parent_id = ids[id(parent)]
            running[parent_id] += local_grad * upstream
            pushes.append(
                {
                    "to": parent_id,
                    "local": local_grad,
                    "upstream": upstream,
                    "contribution": local_grad * upstream,
                    "total": running[parent_id],
                }
            )
        backward_steps.append({"node": ids[id(node)], "pushes": pushes})

    return {
        "nodes": nodes,
        "root": ids[id(root)],
        "forward_steps": [n["id"] for n in nodes if n["parents"]],
        "backward_steps": backward_steps,
    }


# region: examples
def chain_example(w: float = 2.0, x: float = 3.0, y: float = 10.0) -> Value:
    """A one-weight model and its squared error: loss = (w * x - y)²."""
    w, x, y = Value(w, label="w"), Value(x, label="x"), Value(y, label="y")
    prediction = w * x
    prediction.label = "ŷ"
    error = prediction - y
    error.label = "e"
    loss = error**2
    loss.label = "L"
    return loss


def reuse_example(x: float = 3.0, y: float = 2.0) -> Value:
    """A value used twice: out = (x + y) * x. The gradient reaches x along two paths."""
    x, y = Value(x, label="x"), Value(y, label="y")
    s = x + y
    s.label = "s"
    out = s * x
    out.label = "L"
    return out


def neuron_example(
    x1: float = 2.0,
    x2: float = 3.0,
    w1: float = 0.5,
    w2: float = -1.0,
    b: float = 1.0,
    y: float = 1.0,
) -> Value:
    """One tanh neuron and a squared error: loss = (tanh(x1*w1 + x2*w2 + b) - y)²."""
    x1, w1 = Value(x1, label="x1"), Value(w1, label="w1")
    x2, w2 = Value(x2, label="x2"), Value(w2, label="w2")
    b, y = Value(b, label="b"), Value(y, label="y")
    p1 = x1 * w1
    p1.label = "p1"
    p2 = x2 * w2
    p2.label = "p2"
    s = p1 + p2
    s.label = "s"
    z = s + b
    z.label = "z"
    a = z.tanh()
    a.label = "a"
    error = a - y
    error.label = "e"
    loss = error**2
    loss.label = "L"
    return loss


# endregion

EXAMPLES = {"chain": chain_example, "reuse": reuse_example, "neuron": neuron_example}
# The inputs gradient descent is allowed to change in each example (the rest is data).
TRAINABLE = {"chain": ["w"], "reuse": ["x", "y"], "neuron": ["w1", "w2", "b"]}


def descend(name: str, lr: float, **inputs: float) -> dict:
    """One step of gradient descent on an example: new parameter values and the loss after."""
    loss = EXAMPLES[name](**inputs)
    graph = trace(loss)
    leaves = {n["label"]: n for n in graph["nodes"] if not n["parents"] and n["label"]}
    updated = {
        label: leaves[label]["value"] - lr * leaves[label]["grad"] for label in TRAINABLE[name]
    }
    after = EXAMPLES[name](**{**inputs, **updated})
    return {"lr": lr, "params": updated, "loss_before": loss.data, "loss_after": after.data}


def main() -> None:
    graph = trace(neuron_example())
    names = {n["id"]: n["label"] or n["op"] for n in graph["nodes"]}
    print("forward pass")
    for node_id in graph["forward_steps"]:
        node = graph["nodes"][node_id]
        inputs = ", ".join(names[p] for p in node["parents"])
        print(f"  {names[node_id]:>3s} = {node['op']:5s}({inputs}) = {node['value']:+.4f}")
    print("backward pass")
    for step in graph["backward_steps"]:
        for push in step["pushes"]:
            print(
                f"  {names[step['node']]:>3s} -> {names[push['to']]:<3s} "
                f"local {push['local']:+.4f} x upstream {push['upstream']:+.4f} "
                f"= {push['contribution']:+.4f}   (grad so far {push['total']:+.4f})"
            )
    step = descend("neuron", lr=0.1)
    print(
        f"one step of gradient descent: loss {step['loss_before']:.4f} -> {step['loss_after']:.4f}"
    )


if __name__ == "__main__":
    main()
