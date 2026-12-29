# Training in practice

> Module 2, Neural networks · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/neural-networks/training-in-practice/)

Backpropagation gives the gradient. What you do with it decides whether a network trains in a
hundred steps, in ten thousand, or not at all. Here SGD, momentum, RMSProp and Adam are a few lines
of NumPy each, raced on surfaces where you can see every step, and six short experiments show what
initialization, batch size, schedules, normalization and dropout change.

![Three optimizers start from the same point of a narrow valley: SGD crawls along the floor, momentum swings across it, Adam curves in, and their loss curves separate](../../../web/public/media/m02_neural_networks/l04_training_in_practice/optimizer-race.gif)

## What is here

| File               | What it does                                                                                      |
| ------------------ | ------------------------------------------------------------------------------------------------- |
| `optimizers.py`    | SGD, momentum, RMSProp and Adam as update rules on a NumPy vector, and a cosine schedule           |
| `surfaces.py`      | Five loss surfaces with exact gradients, and `race`, which runs the optimizers on one of them      |
| `network.py`       | A small NumPy MLP with mini-batches and dropout, trained by any of the optimizers                  |
| `experiments.py`   | Six experiments: initialization, optimizers on a network, batch size, schedule, scaling, dropout   |
| `with_torch.py`    | The same updates through `torch.optim`, to check the from-scratch ones step by step                |
| `export.py`        | Writes the data the page shows to `web/public/data/m02_neural_networks/l04_training_in_practice/` |
| `test_training.py` | One step of each optimizer by hand, agreement with PyTorch, and the claims the page makes          |

## Run it

```bash
uv run python -m lessons.m02_neural_networks.l04_training_in_practice.optimizers   # demo: four optimizers on a ravine
uv run python -m lessons.m02_neural_networks.l04_training_in_practice.export       # regenerate the page's data
uv run pytest lessons/m02_neural_networks/l04_training_in_practice                 # tests
```

Expected output of the demo:

```text
loss on the ravine 0.5 * (x² + 100 y²), starting from (-2, 0.8)
      step         sgd    momentum     rmsprop        adam
         0    34.00000    34.00000    34.00000    34.00000
        10     1.47830     0.56853     3.17154     0.86687
        25     0.93938     3.70107     0.47091     0.07253
        50     0.44122     0.19240     0.11453     0.11667
       100     0.09734     0.00004     0.00805     0.00022
       150     0.02147     0.00001     0.00028     0.00000
```

Neither momentum nor Adam goes down at every step: momentum's loss is higher at step 25 than at
step 10, and Adam's is higher at step 50 than at step 25. Both overshoot and come back. SGD never
goes up and is still the last one after 150 steps.

## How it works

Every optimizer takes the gradient $g$ and returns a step. SGD's step is the gradient times the
learning rate $\eta$. On a ravine that is 100 times steeper across than along, the steep direction
limits the learning rate (above 0.02 the steps across grow instead of shrinking), and at that
learning rate the flat direction barely moves.

Momentum keeps a running sum of past gradients, $v \leftarrow \beta v + g$, and steps along $v$:
gradients that keep their sign add up, gradients that flip sign cancel. Adam keeps two running
averages, of the gradient ($m$) and of its square ($v$), corrects both for starting at zero, and
divides one by the root of the other:

$$
\theta \leftarrow \theta - \eta \, \frac{\hat{m}}{\sqrt{\hat{v}} + \epsilon}
$$

so the scale of a parameter's gradient cancels: while the gradient keeps its sign, each parameter
moves about $\eta$ per step, and less when the sign keeps changing.
The code follows PyTorch's conventions, and the tests compare 150 steps of each optimizer with
`torch.optim`.

`surfaces.py` holds the surfaces of the race: the ravine, a saddle, a curved valley, and the loss
of a line fit before and after standardizing its input. `steps_to_reach` counts the first step from
which the loss stays within 0.01 of the minimum; on the ravine SGD never gets there in 150 steps,
momentum does at step 79 and Adam at step 69. After standardizing the line fit, plain SGD arrives
first (28 steps against 51 and 47): no optimizer wins everywhere.

`experiments.py` trains small networks to measure the rest. With weights drawn with a variance four times
too small, the signal of a 10-layer tanh network shrinks to a standard deviation of 0.0008; with
the variance $1/n$ ($n$ is the width of the layer) it stays at 0.23. On noisy two-class data, a 4,417-parameter network without dropout reaches
a training loss of 0.001 and a validation loss of 2.99; with dropout 0.5, 0.158 and 0.86. The page
runs the race in the browser (`web/src/lessons/m02_neural_networks/l04_training_in_practice/optimizers.ts`),
tested against 36 runs exported from Python.

## Go deeper

- Gabriel Goh, "Why Momentum Really Works", Distill, 2017,
  [distill.pub/2017/momentum](https://distill.pub/2017/momentum/).
- Diederik Kingma and Jimmy Ba, "Adam: A Method for Stochastic Optimization", 2014,
  [arXiv:1412.6980](https://arxiv.org/abs/1412.6980).
- Kaiming He, Xiangyu Zhang, Shaoqing Ren and Jian Sun, "Delving Deep into Rectifiers", 2015,
  [arXiv:1502.01852](https://arxiv.org/abs/1502.01852).
- Nitish Srivastava, Geoffrey Hinton, Alex Krizhevsky, Ilya Sutskever and Ruslan Salakhutdinov,
  "Dropout: A Simple Way to Prevent Neural Networks from Overfitting", 2014.
- Sergey Ioffe and Christian Szegedy, "Batch Normalization: Accelerating Deep Network Training by
  Reducing Internal Covariate Shift", 2015, [arXiv:1502.03167](https://arxiv.org/abs/1502.03167).
