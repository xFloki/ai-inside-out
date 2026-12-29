# Backpropagation

> Module 2, Neural networks · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/neural-networks/backprop/)

The chain rule on a computation graph, and how autograd automates it.

![The computation graph of one neuron: values fill in from left to right, then gradients flow back from the loss to every weight](../../../web/public/media/m02_neural_networks/l03_backprop/backprop-graph.gif)

## What is here

| File               | What it does                                                                                    |
| ------------------ | ----------------------------------------------------------------------------------------------- |
| `engine.py`        | `Value`: automatic differentiation for single numbers, about 100 lines                          |
| `graph.py`         | The three example expressions of the page, and `trace`, which records every step of both passes |
| `tensor.py`        | `Tensor`: the same engine for NumPy arrays, and an MLP trained with it                          |
| `with_torch.py`    | The running example with PyTorch's autograd                                                     |
| `export.py`        | Writes the data the page shows to `web/public/data/m02_neural_networks/l03_backprop/`           |
| `test_backprop.py` | Gradients by hand, against nudges and against PyTorch, for both engines                         |

## Run it

```bash
uv run python -m lessons.m02_neural_networks.l03_backprop.engine      # demo: one neuron's gradients
uv run python -m lessons.m02_neural_networks.l03_backprop.graph       # both passes, step by step
uv run python -m lessons.m02_neural_networks.l03_backprop.tensor      # train an MLP with the array engine
uv run python -m lessons.m02_neural_networks.l03_backprop.with_torch  # the PyTorch version
uv run python -m lessons.m02_neural_networks.l03_backprop.export      # regenerate the page's data
uv run pytest lessons/m02_neural_networks/l03_backprop                # tests
```

Expected output of the `engine` demo:

```text
z = -1.0000   a = tanh(z) = -0.7616   loss = 3.1032
  d loss / d w1 = -2.9593
  d loss / d w2 = -4.4389
  d loss / d b = -1.4796
  measured by nudging: ['-2.9593', '-4.4389', '-1.4796']
```

The `tensor` demo trains a 2-4-4-1 network on the moons dataset in about a second on a CPU and
prints `loss 0.758 -> 0.040`.

## How it works

Any formula is a graph of small operations. During the forward pass every `Value` stores its
result, its parents, and the local derivative with respect to each parent (for `a * b` those are
`b` and `a`). The backward pass visits the graph in reverse order and applies the chain rule once
per edge:

$$
\frac{\partial L}{\partial \text{parent}} \mathrel{+}= \frac{\partial \text{node}}{\partial \text{parent}} \cdot \frac{\partial L}{\partial \text{node}}
$$

That single line, inside two loops, is all of `Value.backward`. The `+=` matters: a value used in
two places receives a gradient from each, and they add up.

`Tensor` repeats the idea with arrays. Each operation knows how to turn the gradient of its output
into gradients for its inputs (for `A @ B` those are `g @ B.T` and `A.T @ g`), and broadcasting is
undone by summing. With it, the MLP of the previous lesson trains without a single hand-written
gradient formula, and its gradients match PyTorch's to twelve decimal places.

The design follows Andrej Karpathy's [micrograd](https://github.com/karpathy/micrograd), with local
derivatives stored as plain numbers so the page can show every multiplication.

## Go deeper

- David Rumelhart, Geoffrey Hinton and Ronald Williams, "Learning representations by
  back-propagating errors", 1986.
- Atılım Güneş Baydin, Barak Pearlmutter, Alexey Radul and Jeffrey Siskind, "Automatic
  differentiation in machine learning: a survey", 2018.
