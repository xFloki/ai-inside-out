# Convolutional networks

> Module 2, Neural networks · lesson 5 · [open the interactive page](https://xfloki.github.io/ai-inside-out/neural-networks/cnn/)

A filter is a small grid of weights that slides over an image and marks where its pattern occurs.
Here you write that operation by hand, then train a 9,098-parameter network built from it to read
handwritten digits.

![A pen draws a 2 and then a 7; eight feature maps light up along the strokes and the network's probability bar jumps to the right digit](../../../web/public/media/m02_neural_networks/l05_cnn/digit-lab.gif)

## What is here

| File          | What it does                                                                                     |
| ------------- | ------------------------------------------------------------------------------------------------ |
| `conv.py`     | Convolution, ReLU and max pooling in NumPy, with the loops written out, and two hand-made filters |
| `model.py`    | `SmallCNN` in PyTorch, and `forward_numpy`, which runs trained weights with the code of `conv.py` |
| `train.py`    | Trains `SmallCNN` on MNIST and saves a checkpoint under `.cache/`                                 |
| `transfer.py` | Learns five digits from a few examples, from zero or on top of a network that knows the other five |
| `export.py`   | Writes the data the page shows to `web/public/data/m02_neural_networks/l05_cnn/`                  |
| `test_cnn.py` | A patch by hand, agreement with PyTorch, and the exported weights against the exported digits     |

## Run it

```bash
uv run python -m lessons.m02_neural_networks.l05_cnn.conv     # demo: one filter on a 5x5 image
uv run python -m lessons.m02_neural_networks.l05_cnn.train    # train on MNIST (downloads 11 MB once)
uv run python -m lessons.m02_neural_networks.l05_cnn.transfer # few examples: reuse and nudging (two minutes)
uv run python -m lessons.m02_neural_networks.l05_cnn.export   # regenerate the page's data
uv run pytest lessons/m02_neural_networks/l05_cnn             # tests
```

Expected output of the `conv` demo:

```text
image (5x5): dark on the left, bright on the right
[[0. 0. 1. 1. 1.]
 [0. 0. 1. 1. 1.]
 [0. 0. 1. 1. 1.]
 [0. 0. 1. 1. 1.]
 [0. 0. 1. 1. 1.]]

vertical-edge filter
[[-1.  0.  1.]
 [-1.  0.  1.]
 [-1.  0.  1.]]

feature map (3x3): large where the filter sits on the edge
[[3. 3. 0.]
 [3. 3. 0.]
 [3. 3. 0.]]

the horizontal-edge filter finds nothing in the same image
[[0. 0. 0.]
 [0. 0. 0.]
 [0. 0. 0.]]

max pooling a 4x4 map of 0..15 keeps [[5.0, 7.0], [13.0, 15.0]]
```

`train` takes about 26 seconds on 4 CPU cores, no GPU, and ends at 98.61% test accuracy:

```text
parameters: 9,098
trained 5,628 steps in 26 s
  epoch 1: test accuracy 97.53%
  …
  epoch 6: test accuracy 98.61%
```

## How it works

A filter is laid over a 3 × 3 patch of the image, the two are multiplied cell by cell, and the nine
products are added. Doing that at every position gives a feature map:

$$
y_{i,j} = \sum_{u=0}^{2} \sum_{v=0}^{2} x_{i+u,\,j+v} \, w_{u,v} + b
$$

`correlate2d` is that formula as two loops. `conv2d` runs it for every filter and every input
channel. The same nine weights are used at every position, which is why the first layer needs 80
parameters where a fully connected layer of the same size would need 4.9 million, and why a
pattern learned in one place is found in every other place.

The network is two rounds of convolution, ReLU and 2 × 2 max pooling (8 filters, then 16), followed
by one linear layer from the 784 remaining numbers to 10 logits. PyTorch trains it with Adam and a
cosine learning-rate schedule for 6 epochs; training digits are shifted by up to 2 pixels so that
the network tolerates drawings that are a little off-center. `forward_numpy` then runs the trained
weights with the from-scratch functions, and the tests check that both give the same logits. The
page does the same arithmetic in the browser (`web/src/lessons/m02_neural_networks/l05_cnn/cnn.ts`),
tested against `reference.json`.

The network is not shift-proof: its accuracy is 97.8% with the test digits moved 2 pixels to the
right, 91.3% at 4 pixels and 57.9% at 6. `export.py` measures that.

**Data.** MNIST, 70,000 handwritten digits collected by Yann LeCun, Corinna Cortes and Christopher
Burges. The file is fetched from `storage.googleapis.com/tensorflow/tf-keras-datasets/mnist.npz`
and checked against a SHA-256. The dataset card of `ylecun/mnist` on Hugging Face lists its license
as MIT (checked in December 2026). The page ships 23 test digits and the trained weights.

## Go deeper

- Yann LeCun, Léon Bottou, Yoshua Bengio and Patrick Haffner, "Gradient-Based Learning Applied to
  Document Recognition", 1998.
- Alex Krizhevsky, Ilya Sutskever and Geoffrey Hinton, "ImageNet Classification with Deep
  Convolutional Neural Networks", 2012.
- Matthew Zeiler and Rob Fergus, "Visualizing and Understanding Convolutional Networks", 2013,
  [arXiv:1311.2901](https://arxiv.org/abs/1311.2901).
