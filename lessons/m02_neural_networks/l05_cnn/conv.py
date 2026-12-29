"""Convolution, ReLU and max pooling from scratch in NumPy.

These three functions are everything a small convolutional network does to an
image before its last layer. The loops are written out so that every
multiplication is visible; `model.py` uses them to run a trained network.

Run the demo from the repository root:

    uv run python -m lessons.m02_neural_networks.l05_cnn.conv
"""

from __future__ import annotations

import numpy as np

# Two filters written by hand, to see what a filter does before any training.
# Each one answers a question about a 3x3 patch: "is it brighter on the right
# than on the left?" and "is it brighter at the bottom than at the top?".
VERTICAL_EDGE = np.array([[-1.0, 0.0, 1.0], [-1.0, 0.0, 1.0], [-1.0, 0.0, 1.0]])
HORIZONTAL_EDGE = VERTICAL_EDGE.T.copy()


# region: correlate
def correlate2d(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Slide one filter over one image: (H, W) and (k, k) -> (H - k + 1, W - k + 1).

    At every position the filter is laid over a k x k patch, the two are
    multiplied cell by cell, and the products are added up. One patch in, one
    number out: how strongly the patch matches the filter.
    """
    k = kernel.shape[0]
    out_h, out_w = image.shape[0] - k + 1, image.shape[1] - k + 1
    out = np.zeros((out_h, out_w))
    for i in range(out_h):
        for j in range(out_w):
            patch = image[i : i + k, j : j + k]  # (k, k)
            out[i, j] = np.sum(patch * kernel)
    return out


# endregion


# region: conv2d
def conv2d(x: np.ndarray, weight: np.ndarray, bias: np.ndarray, padding: int = 0) -> np.ndarray:
    """A convolutional layer.

    x:      (in_channels, H, W)                 a stack of images, or of feature maps
    weight: (out_channels, in_channels, k, k)   one filter per output channel
    bias:   (out_channels,)
    Returns (out_channels, H', W'): one feature map per filter.

    A filter spans every input channel: it has one k x k slice per channel, and
    the results of the slices are added into a single map.
    """
    if padding:
        # Add a border of zeros around every channel.
        x = np.pad(x, ((0, 0), (padding, padding), (padding, padding)))
    out_channels, in_channels, k, _ = weight.shape
    out_h, out_w = x.shape[1] - k + 1, x.shape[2] - k + 1
    out = np.zeros((out_channels, out_h, out_w))
    for o in range(out_channels):
        for c in range(in_channels):
            out[o] += correlate2d(x[c], weight[o, c])
        out[o] += bias[o]
    return out


# endregion


def conv2d_fast(
    x: np.ndarray, weight: np.ndarray, bias: np.ndarray, padding: int = 0
) -> np.ndarray:
    """The same layer without Python loops (used for speed, never shown on the page)."""
    if padding:
        x = np.pad(x, ((0, 0), (padding, padding), (padding, padding)))
    k = weight.shape[-1]
    patches = np.lib.stride_tricks.sliding_window_view(x, (k, k), axis=(1, 2))  # (c, H', W', k, k)
    return np.einsum("chwij,ocij->ohw", patches, weight) + bias[:, None, None]


# region: relu_pool
def relu(x: np.ndarray) -> np.ndarray:
    """Keep matches, drop mismatches: negative values become 0."""
    return np.maximum(0.0, x)


def max_pool2d(x: np.ndarray, size: int = 2) -> np.ndarray:
    """Shrink each map by keeping the largest value of every size x size block.

    (channels, H, W) -> (channels, H // size, W // size). The map answers "was
    the pattern found somewhere in this block?", and forgets exactly where.
    """
    channels, h, w = x.shape
    h, w = h - h % size, w - w % size  # drop a ragged last row or column
    blocks = x[:, :h, :w].reshape(channels, h // size, size, w // size, size)
    return blocks.max(axis=(2, 4))


# endregion


def output_size(size: int, kernel: int, padding: int = 0, stride: int = 1) -> int:
    """Width (or height) of a feature map: (size + 2 * padding - kernel) // stride + 1."""
    return (size + 2 * padding - kernel) // stride + 1


def edge_example() -> dict[str, np.ndarray]:
    """The lesson's small example: a 5x5 image, dark on the left and bright on the right."""
    image = np.array(
        [
            [0.0, 0.0, 1.0, 1.0, 1.0],
            [0.0, 0.0, 1.0, 1.0, 1.0],
            [0.0, 0.0, 1.0, 1.0, 1.0],
            [0.0, 0.0, 1.0, 1.0, 1.0],
            [0.0, 0.0, 1.0, 1.0, 1.0],
        ]
    )
    return {
        "image": image,
        "vertical": correlate2d(image, VERTICAL_EDGE),
        "horizontal": correlate2d(image, HORIZONTAL_EDGE),
    }


def main() -> None:
    example = edge_example()
    np.set_printoptions(precision=1, suppress=True)
    print("image (5x5): dark on the left, bright on the right")
    print(example["image"])
    print("\nvertical-edge filter")
    print(VERTICAL_EDGE)
    print("\nfeature map (3x3): large where the filter sits on the edge")
    print(example["vertical"])
    print("\nthe horizontal-edge filter finds nothing in the same image")
    print(example["horizontal"])
    pooled = max_pool2d(np.arange(16.0).reshape(1, 4, 4))
    print("\nmax pooling a 4x4 map of 0..15 keeps", pooled[0].tolist())


if __name__ == "__main__":
    main()
