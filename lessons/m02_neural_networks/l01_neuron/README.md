# The neuron

> Module 2, Neural networks · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/neural-networks/neuron/)

You will see how a neuron turns a weighted sum into a decision, why that decision is always one
straight line, and why a nonlinear activation is what makes stacking neurons worthwhile.

## What is here

| File             | What it does                                                                                  |
| ---------------- | --------------------------------------------------------------------------------------------- |
| `neuron.py`      | Activations, the neuron, the perceptron learning rule, the linear-collapse proof, XOR by hand |
| `with_torch.py`  | The same neuron as `nn.Linear` followed by `nn.Sigmoid`                                       |
| `export.py`      | Writes the data the page shows to `web/public/data/m02_neural_networks/l01_neuron/`           |
| `test_neuron.py` | Hand-computed values, agreement with PyTorch, AND and OR are learned, XOR never is            |

## Run it

```bash
uv run python -m lessons.m02_neural_networks.l01_neuron.neuron       # demo
uv run python -m lessons.m02_neural_networks.l01_neuron.with_torch   # the PyTorch version
uv run python -m lessons.m02_neural_networks.l01_neuron.export       # regenerate the page's data
uv run pytest lessons/m02_neural_networks/l01_neuron                 # tests
```

Expected output of the demo:

```text
One neuron, x = [2, 3], w = [0.5, -1], b = 1
  weighted sum z = -1.0
  step     -> 0.0000
  sigmoid  -> 0.2689
  tanh     -> -0.7616
  relu     -> 0.0000

Perceptron rule on the logic gates
  AND: learned after  6 passes, w = [2. 1.], b = -3.0, mistakes in last pass = 0
  OR : learned after  4 passes, w = [1. 1.], b = -1.0, mistakes in last pass = 0
  XOR: never settles after 25 passes, w = [-1.  0.], b = +0.0, mistakes in last pass = 4

XOR with three neurons
  with a step in the hidden layer:  [0. 1. 1. 0.]
  with no activation in the middle: [0. 0. 0. 0.]
  ...because the three neurons collapse into one: w = [0. 0.], b = -0.5
```

## How it works

A neuron multiplies each input by a weight, adds the products and a bias, and passes the result
through an activation function:

$$
z = w_1 x_1 + \dots + w_n x_n + b, \qquad a = f(z)
$$

In code that is `activation(x @ w + b)`. The weighted sum `z` is zero along a straight line (a
plane in more dimensions), so a single neuron always splits its input space in two with one
straight cut. The weights set the direction of the cut and the bias slides it.

`train_perceptron` is Rosenblatt's rule: for every point the neuron gets wrong, push
the weighted sum at that point the right way, up if it said 0 and down if it said 1. It finds a line for AND and for OR within a handful of passes. It never settles on XOR,
because no straight line separates XOR's two classes.

Three neurons solve XOR: an OR neuron and a NAND neuron feed an AND neuron. `collapse` shows why
the activation between the layers is essential. Without it, two layers compute
$W_2 (W_1 x + b_1) + b_2 = (W_2 W_1) x + (W_2 b_1 + b_2)$, which is one layer again. For the XOR
network the collapsed neuron has weights `[0, 0]` and bias `-0.5`: it answers 0 to everything.

## Go deeper

- Frank Rosenblatt,
  [_The Perceptron: A Probabilistic Model for Information Storage and Organization in the Brain_](https://pubmed.ncbi.nlm.nih.gov/13602029/)
  (1958).
- Marvin Minsky and Seymour Papert, "Perceptrons: An Introduction to Computational Geometry", 1969.
  The book that made the XOR limit famous.
