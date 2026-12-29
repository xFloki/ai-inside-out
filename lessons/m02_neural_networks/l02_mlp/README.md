# Multilayer perceptrons

> Module 2, Neural networks · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/neural-networks/mlp/)

Layers compose simple features into complex ones.

![A 2-4-4-1 network learning the two-moons dataset: the boundary bends into shape while each neuron's response sharpens and the loss falls](../../../web/public/media/m02_neural_networks/l02_mlp/mlp-playground.gif)

## What is here

| File            | What it does                                                                                    |
| --------------- | ----------------------------------------------------------------------------------------------- |
| `mlp.py`        | A multilayer perceptron in NumPy: initialization, forward pass, loss, gradients, training loop  |
| `with_torch.py` | The same network with `nn.Sequential`, trained by PyTorch's autograd and SGD                    |
| `export.py`     | Writes the data the page shows to `web/public/data/m02_neural_networks/l02_mlp/`                |
| `test_mlp.py`   | Shapes, a forward pass by hand, gradients against nudges and against PyTorch, training outcomes |

## Run it

```bash
uv run python -m lessons.m02_neural_networks.l02_mlp.mlp          # demo, about 2 seconds
uv run python -m lessons.m02_neural_networks.l02_mlp.with_torch   # the PyTorch version
uv run python -m lessons.m02_neural_networks.l02_mlp.export       # regenerate the page's data
uv run pytest lessons/m02_neural_networks/l02_mlp                 # tests
```

Expected output of the demo (seed 0, full-batch gradient descent with learning rate 0.3, CPU):

```text
dataset  layers          params  steps             loss  accuracy
blobs    2-1                  3    300   0.694 -> 0.076     99.0%
circles  2-3-1               13   1500   0.696 -> 0.096     99.0%
xor      2-4-1               17   1500   0.689 -> 0.143     94.5%
moons    2-4-4-1             37   1500   0.758 -> 0.040     98.0%
spiral   2-8-8-1            105   4000   0.713 -> 0.017    100.0%
```

## How it works

A layer is a row of neurons that all read the same inputs. With the weights of a layer stacked in
a matrix `W` (one row per neuron), the whole layer is one line: `h = tanh(x @ W.T + b)`. An MLP
feeds each layer's output to the next one and ends with a single sigmoid neuron that outputs the
probability of class 1:

$$
h_1 = \tanh(W_1 x + b_1), \quad h_2 = \tanh(W_2 h_1 + b_2), \quad p = \sigma(W_3 h_2 + b_3)
$$

Every neuron of the first layer draws one soft straight edge across the plane. Neurons of the next
layer add and subtract those edges into corners, bands and curves, and so on. On the circles
dataset three hidden neurons are enough: they place three edges around the inner cluster, and the
output neuron says "inside" only where all three agree.

Training is the loop from the linear regression lesson: forward pass, loss (cross-entropy),
gradient of the loss for every weight, small step against the gradient. `backward` computes the
gradients layer by layer from the output to the input; the next lesson derives it. The tests check
it against finite differences and against PyTorch's autograd to ten decimal places.

`export.py` also writes one reference run per dataset. The page's playground starts from the same
starting weights, and the browser implementation is tested against these losses.

It also compares width with depth on the spiral (`width_vs_depth.json`): 2-8-1 gets 83.5% of the
points right, 2-26-1 gets 91.5% and 2-8-8-1 gets 100%, the last two with the same 105 parameters.

## Go deeper

- David Rumelhart, Geoffrey Hinton and Ronald Williams,
  [_Learning representations by back-propagating errors_](https://doi.org/10.1038/323533a0)
  (1986). The paper that showed hidden layers learning useful features of their own.
- George Cybenko,
  [_Approximation by superpositions of a sigmoidal function_](https://doi.org/10.1007/BF02551274)
  (1989). One hidden layer with enough neurons can approximate any continuous function.
- Xavier Glorot and Yoshua Bengio,
  [_Understanding the difficulty of training deep feedforward neural networks_](https://proceedings.mlr.press/v9/glorot10a.html)
  (2010). Why the scale of the starting weights matters. `init_mlp` uses a simpler rule of the same
  kind.
- Smilkov et al.,
  [_Direct-Manipulation Visualization of Deep Networks_](https://arxiv.org/abs/1708.03788) (2017).
  The paper behind [TensorFlow Playground](https://playground.tensorflow.org/), the demo that made
  this kind of picture popular.
