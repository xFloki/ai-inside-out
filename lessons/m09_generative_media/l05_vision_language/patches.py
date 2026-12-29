"""From pixels to tokens: the first layer of a vision transformer, in NumPy.

uv run python -m lessons.m09_generative_media.l05_vision_language.patches
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything


# region: patchify
def patchify(image: np.ndarray, size: int) -> np.ndarray:
    """Cut an image into square patches and flatten each one into a list of numbers."""
    height, width, channels = image.shape
    rows, cols = height // size, width // size
    grid = image.reshape(rows, size, cols, size, channels)  # split both sides
    grid = grid.transpose(0, 2, 1, 3, 4)  # (rows, cols, size, size, channels)
    return grid.reshape(rows * cols, size * size * channels)  # one row per patch


# endregion


# region: embed
def embed_patches(
    patches: np.ndarray, projection: np.ndarray, class_token: np.ndarray, positions: np.ndarray
) -> np.ndarray:
    """Turn flat patches into the token vectors a transformer reads."""
    tokens = patches @ projection  # (n_patches, d_model)
    tokens = np.vstack([class_token, tokens])  # one extra token to summarize the image
    return tokens + positions  # without this, the order of the patches is lost


# endregion


def token_count(image_size: int, patch_size: int) -> int:
    """How many patch tokens a square image becomes (the class token is not counted)."""
    return (image_size // patch_size) ** 2


def main() -> None:
    rng = seed_everything(0)
    image = np.arange(16).reshape(4, 4, 1)
    print("a 4 x 4 image:\n", image[..., 0])
    print("its four 2 x 2 patches, one per row:\n", patchify(image, 2))

    photo = rng.random((224, 224, 3))
    patches = patchify(photo, 32)
    d_model = 768
    tokens = embed_patches(
        patches,
        projection=rng.normal(size=(patches.shape[1], d_model)),
        class_token=rng.normal(size=d_model),
        positions=rng.normal(size=(len(patches) + 1, d_model)),
    )
    print("a 224 x 224 photo:", patches.shape, "patches ->", tokens.shape, "tokens")


if __name__ == "__main__":
    main()
