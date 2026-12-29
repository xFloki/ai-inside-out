"""A tiny CLIP, trained from scratch on drawings of colored shapes.

uv run python -m lessons.m09_generative_media.l05_vision_language.tiny_clip

An image encoder (a two-layer vision transformer) and a text encoder learn to put a drawing and
its caption in the same place. Training takes about half a minute on a laptop CPU.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from lessons.common.seeds import seed_everything

COLORS = {"red": (0.9, 0.2, 0.2), "green": (0.2, 0.75, 0.3), "blue": (0.25, 0.4, 0.95)}
COLORS["yellow"] = (0.95, 0.85, 0.2)
SHAPES = ("circle", "square", "triangle", "cross")
WORDS = (*COLORS, *SHAPES)
CAPTIONS = [f"{color} {shape}" for color in COLORS for shape in SHAPES]
# Never shown in training. The model has seen both words, but never together.
HELD_OUT = ("green triangle", "blue cross")
TRAIN_CAPTIONS = [caption for caption in CAPTIONS if caption not in HELD_OUT]

IMAGE_SIZE = 24
PATCH_SIZE = 6


# ------------------------------------------------------------------------ the data


def draw(caption: str, rng: np.random.Generator) -> np.ndarray:
    """A 24 x 24 drawing of the caption, with a random place, size and a little noise."""
    color, shape = caption.split()
    radius = rng.uniform(5, 8)
    cx, cy = rng.uniform(radius, IMAGE_SIZE - radius, size=2)
    y, x = np.mgrid[0:IMAGE_SIZE, 0:IMAGE_SIZE] + 0.5
    dx, dy = np.abs(x - cx), y - cy
    if shape == "circle":
        inside = dx**2 + dy**2 < radius**2
    elif shape == "square":
        inside = np.maximum(dx, np.abs(dy)) < radius * 0.85
    elif shape == "triangle":
        inside = (np.abs(dy) < radius) & (dx < (dy + radius) / 2)
    else:
        arm = radius * 0.35
        inside = (np.minimum(dx, np.abs(dy)) < arm) & (np.maximum(dx, np.abs(dy)) < radius)
    image = np.full((IMAGE_SIZE, IMAGE_SIZE, 3), 0.1)
    image[inside] = COLORS[color]
    noise = rng.normal(scale=0.03, size=image.shape)
    return np.clip(image + noise, 0, 1).astype(np.float32)


def word_ids(captions: list[str]) -> torch.Tensor:
    return torch.tensor([[WORDS.index(word) for word in caption.split()] for caption in captions])


# ------------------------------------------------------------------------ the model


# region: encoders
class ImageEncoder(nn.Module):
    """A small vision transformer: patches in, one vector out."""

    def __init__(self, d_model: int = 64, d_shared: int = 32):
        super().__init__()
        n_patches = (IMAGE_SIZE // PATCH_SIZE) ** 2
        # A convolution whose stride equals its size cuts patches and projects them in one go.
        self.patch_embedding = nn.Conv2d(3, d_model, PATCH_SIZE, stride=PATCH_SIZE)
        self.class_token = nn.Parameter(torch.zeros(1, 1, d_model))
        self.positions = nn.Parameter(torch.randn(1, n_patches + 1, d_model) * 0.02)
        block = nn.TransformerEncoderLayer(d_model, 4, 2 * d_model, 0.0, batch_first=True)
        self.blocks = nn.TransformerEncoder(block, 2)
        self.project = nn.Linear(d_model, d_shared)

    def forward(self, images: torch.Tensor) -> torch.Tensor:  # (batch, 24, 24, 3)
        x = self.patch_embedding(images.permute(0, 3, 1, 2))  # (batch, d_model, 4, 4)
        x = x.flatten(2).transpose(1, 2)  # (batch, 16, d_model)
        x = torch.cat([self.class_token.expand(len(x), -1, -1), x], dim=1)
        x = self.blocks(x + self.positions)
        return self.project(x[:, 0])  # the class token has read the whole image


class TextEncoder(nn.Module):
    """Two words in, one vector out. Real CLIP uses a transformer here."""

    def __init__(self, d_model: int = 64, d_shared: int = 32):
        super().__init__()
        self.embedding = nn.Embedding(len(WORDS), d_model)
        self.mlp = nn.Sequential(nn.Linear(2 * d_model, d_model), nn.GELU())
        self.project = nn.Linear(d_model, d_shared)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:  # (batch, 2)
        return self.project(self.mlp(self.embedding(ids).flatten(1)))


# endregion


# region: similarity
def similarity(image_vectors: torch.Tensor, text_vectors: torch.Tensor) -> torch.Tensor:
    """Cosine similarity of every image (rows) with every caption (columns)."""
    image_vectors = F.normalize(image_vectors, dim=-1)
    text_vectors = F.normalize(text_vectors, dim=-1)
    return image_vectors @ text_vectors.T  # (n_images, n_captions)


# endregion


# region: clip_loss
def clip_loss(cosines: torch.Tensor, scale: torch.Tensor | float) -> torch.Tensor:
    """Row i must pick caption i, and column i must pick image i."""
    logits = scale * cosines
    matches = torch.arange(len(logits))  # the right answers sit on the diagonal
    image_to_text = F.cross_entropy(logits, matches)
    text_to_image = F.cross_entropy(logits.T, matches)
    return (image_to_text + text_to_image) / 2


# endregion


class TinyCLIP(nn.Module):
    def __init__(self):
        super().__init__()
        self.image_encoder = ImageEncoder()
        self.text_encoder = TextEncoder()
        self.log_scale = nn.Parameter(torch.tensor(np.log(1 / 0.07), dtype=torch.float32))

    def forward(self, images: torch.Tensor, captions: list[str]) -> torch.Tensor:
        return similarity(self.image_encoder(images), self.text_encoder(word_ids(captions)))


# region: train
def train(
    rng: np.random.Generator,
    steps: int = 2000,
    on_step: Callable[[int, TinyCLIP, float], None] | None = None,
) -> TinyCLIP:
    model = TinyCLIP()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps + 1)
    for step in range(steps + 1):
        # One drawing of each caption, so every wrong pair in the batch is really wrong.
        images = torch.tensor(np.stack([draw(c, rng) for c in TRAIN_CAPTIONS]))
        loss = clip_loss(model(images, TRAIN_CAPTIONS), model.log_scale.exp())
        if on_step:
            on_step(step, model, loss.item())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()
    return model


# endregion


@torch.no_grad()
def accuracy(
    model: TinyCLIP, captions: list[str], rng: np.random.Generator, per_caption: int = 500
) -> float:
    """Zero-shot accuracy: does each new drawing pick its own caption out of all sixteen?"""
    images = torch.tensor(np.stack([draw(c, rng) for c in captions for _ in range(per_caption)]))
    answers = np.repeat([CAPTIONS.index(c) for c in captions], per_caption)
    return float((model(images, CAPTIONS).argmax(1).numpy() == answers).mean())


def main() -> None:
    torch.set_num_threads(1)  # the same numbers on every machine, and no slower at this size
    rng = seed_everything(0)

    def report(step: int, model: TinyCLIP, loss: float) -> None:
        if step % 500 == 0:
            print(f"step {step:4d}  loss {loss:.3f}")

    model = train(rng, on_step=report)
    print(
        f"{len(TRAIN_CAPTIONS)} captions seen in training:  {accuracy(model, TRAIN_CAPTIONS, rng):.0%}"
    )
    for caption in HELD_OUT:
        print(f"never seen, {caption}:  {accuracy(model, [caption], rng):.0%}")


if __name__ == "__main__":
    main()
