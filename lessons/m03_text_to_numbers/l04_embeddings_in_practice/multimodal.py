"""Text and images in one embedding space, with CLIP.

CLIP (Radford et al., 2021) is two encoders trained together on 400 million captioned
images: one turns an image into a vector, the other turns a text into a vector, and
training pulls each image toward its own caption. Afterwards you can search images
with words, with the same cosine similarity as in every other lesson of this module.

To keep the demo free of photo licenses, the "photos" here are 16 colored shapes drawn
by this script. The model is real: ``openai/clip-vit-base-patch32`` (MIT license).

    uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.multimodal

The first run downloads the model from the Hugging Face Hub (605 MB, cached).
"""

from __future__ import annotations

import math

import numpy as np
import torch
from PIL import Image, ImageDraw
from transformers import CLIPModel, CLIPProcessor

CLIP = "openai/clip-vit-base-patch32"
SIZE = 224  # CLIP's input is 224 x 224 pixels

COLORS = {"red": (214, 40, 40), "green": (46, 160, 67), "blue": (38, 99, 235), "yellow": (250, 204, 21)}  # fmt: skip
SHAPES = ["circle", "square", "triangle", "star"]


def shape_points(shape: str) -> list[tuple[float, float]]:
    """Corner points of a shape inside the unit square (the circle is drawn separately)."""
    if shape == "square":
        return [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]
    if shape == "triangle":
        return [(0.5, 0.15), (0.85, 0.8), (0.15, 0.8)]
    points = []  # star: 5 outer and 5 inner corners
    for i in range(10):
        radius = 0.38 if i % 2 == 0 else 0.16
        angle = -math.pi / 2 + i * math.pi / 5
        points.append((0.5 + radius * math.cos(angle), 0.5 + radius * math.sin(angle)))
    return points


def draw(shape: str, color: str) -> Image.Image:
    """One colored shape on a white background."""
    image = Image.new("RGB", (SIZE, SIZE), "white")
    pen = ImageDraw.Draw(image)
    if shape == "circle":
        pen.ellipse([0.2 * SIZE, 0.2 * SIZE, 0.8 * SIZE, 0.8 * SIZE], fill=COLORS[color])
    else:
        pen.polygon([(x * SIZE, y * SIZE) for x, y in shape_points(shape)], fill=COLORS[color])
    return image


# region: clip
def embed_images_and_texts(images: list[Image.Image], texts: list[str]):
    """Unit vectors for images and for texts, in the same 512-dimensional space."""
    model = CLIPModel.from_pretrained(CLIP).eval()
    processor = CLIPProcessor.from_pretrained(CLIP)
    batch = processor(text=texts, images=images, return_tensors="pt", padding=True)
    with torch.no_grad():
        output = model(**batch)
    image_vectors = output.image_embeds.numpy()  # (images, 512)
    text_vectors = output.text_embeds.numpy()  # (texts, 512)
    # Scale to length 1 (recent versions of the library already do; doing it twice is harmless).
    image_vectors /= np.linalg.norm(image_vectors, axis=1, keepdims=True)
    text_vectors /= np.linalg.norm(text_vectors, axis=1, keepdims=True)
    return image_vectors, text_vectors


# endregion


def main() -> None:
    specs = [(shape, color) for shape in SHAPES for color in COLORS]
    images = [draw(shape, color) for shape, color in specs]
    texts = ["a red circle", "a blue star", "the sun", "a tomato", "a slice of cheese", "grass"]
    image_vectors, text_vectors = embed_images_and_texts(images, texts)
    similarity = text_vectors @ image_vectors.T  # (texts, images)
    for text, row in zip(texts, similarity):
        best = np.argsort(-row)[:2]
        found = ", ".join(f"{specs[i][1]} {specs[i][0]} ({row[i]:.2f})" for i in best)
        print(f"{text:20s} -> {found}")


if __name__ == "__main__":
    main()
