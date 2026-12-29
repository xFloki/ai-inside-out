# Module 2: Neural networks

From one neuron to networks that see and remember. Each lesson has runnable code here and an
interactive page on the site.

| Lesson                                           | What you build                                                         | Page                                                                                  |
| ------------------------------------------------ | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| [l01_neuron](l01_neuron/)                        | One neuron in NumPy, the perceptron rule, XOR by hand                  | [The neuron](https://xfloki.github.io/ai-inside-out/neural-networks/neuron/)          |
| [l02_mlp](l02_mlp/)                              | A multilayer perceptron with forward pass, gradients and training loop | [Multilayer perceptrons](https://xfloki.github.io/ai-inside-out/neural-networks/mlp/) |
| [l03_backprop](l03_backprop/)                    | A tiny autograd engine, first for numbers, then for arrays             | [Backpropagation](https://xfloki.github.io/ai-inside-out/neural-networks/backprop/)   |
| l04_training_in_practice, l05_cnn, l06_sequences | Optimisers, convolutional networks, recurrent networks                 | see the course map                                                                    |

The three lessons above tell one story. A neuron is a weighted sum followed by an activation, and
on its own it can only split the plane with one straight line. Layers of neurons combine those
lines into any shape, as long as an activation sits between the layers. Backpropagation is how
the network finds its own weights: the chain rule, applied once per edge of the computation.

```bash
uv run pytest lessons/m02_neural_networks      # every test of the module, a few seconds
```
