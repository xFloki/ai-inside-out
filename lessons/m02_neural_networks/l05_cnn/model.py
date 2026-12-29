"""A small convolutional network for handwritten digits, in PyTorch and in NumPy.

`SmallCNN` is the model that gets trained (PyTorch computes the gradients).
`forward_numpy` runs the trained weights with the from-scratch functions of
`conv.py` and returns every intermediate feature map: the page's piece does
exactly the same arithmetic in the browser.

    28x28 image
      -> conv 3x3, 8 filters,  ReLU   (8, 28, 28)   strokes and edges
      -> max pool 2x2                  (8, 14, 14)
      -> conv 3x3, 16 filters, ReLU   (16, 14, 14)  corners, curves, endings
      -> max pool 2x2                  (16, 7, 7)
      -> linear                        (10,)         one logit per digit
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn

from lessons.m02_neural_networks.l05_cnn.conv import conv2d_fast, max_pool2d, relu

IMAGE_SIZE = 28
N_CLASSES = 10
CHANNELS = (8, 16)


# region: model
class SmallCNN(nn.Module):
    def __init__(self, channels: tuple[int, int] = CHANNELS) -> None:
        super().__init__()
        c1, c2 = channels
        self.conv1 = nn.Conv2d(1, c1, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(c1, c2, kernel_size=3, padding=1)
        self.pool = nn.MaxPool2d(2)
        self.fc = nn.Linear(c2 * 7 * 7, N_CLASSES)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: (batch, 1, 28, 28), values in [0, 1]. Returns logits: (batch, 10)."""
        x = self.pool(torch.relu(self.conv1(x)))  # (batch, 8, 14, 14)
        x = self.pool(torch.relu(self.conv2(x)))  # (batch, 16, 7, 7)
        return self.fc(x.flatten(1))  # (batch, 10)


# endregion


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def to_numpy_weights(model: nn.Module) -> dict[str, np.ndarray]:
    """The model's parameters as float32 arrays, named as PyTorch names them."""
    return {name: p.detach().numpy().astype(np.float32) for name, p in model.named_parameters()}


def softmax(logits: np.ndarray) -> np.ndarray:
    e = np.exp(logits - logits.max())
    return e / e.sum()


# region: forward_numpy
def forward_numpy(weights: dict[str, np.ndarray], image: np.ndarray) -> dict[str, np.ndarray]:
    """Run one 28x28 image (values in [0, 1]) through the network, keeping every step."""
    x = image[None, :, :]  # (1, 28, 28): one input channel
    conv1 = relu(conv2d_fast(x, weights["conv1.weight"], weights["conv1.bias"], padding=1))
    pool1 = max_pool2d(conv1)  # (8, 14, 14)
    conv2 = relu(conv2d_fast(pool1, weights["conv2.weight"], weights["conv2.bias"], padding=1))
    pool2 = max_pool2d(conv2)  # (16, 7, 7)
    logits = weights["fc.weight"] @ pool2.reshape(-1) + weights["fc.bias"]  # (10,)
    return {
        "conv1": conv1,
        "pool1": pool1,
        "conv2": conv2,
        "pool2": pool2,
        "logits": logits,
        "probs": softmax(logits),
    }


# endregion
