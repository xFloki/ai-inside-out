"""CLIP as two functions: photos to vectors, and sentences to vectors, in the same space.

The model is CLIP ViT-B/32 (Radford et al., 2021), 151 million parameters, about 600 MB the first
time. Everything else in this lesson works on the vectors it returns.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np

MODEL = "openai/clip-vit-base-patch32"
REVISION = "3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268"


def normalize(x: np.ndarray) -> np.ndarray:
    """Make every row one unit long, so that a dot product is a cosine similarity."""
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def open_photo(path: Path):
    """Open a photo the way it was taken: phones store it rotated, with a note saying how."""
    from PIL import Image, ImageOps

    with Image.open(path) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


# region: encoder
class ClipEncoder:
    def __init__(self) -> None:
        from transformers import CLIPModel, CLIPProcessor

        self.model = CLIPModel.from_pretrained(MODEL, revision=REVISION).eval()
        self.processor = CLIPProcessor.from_pretrained(MODEL, revision=REVISION)

    def photos(self, paths: Sequence[Path], batch: int = 16) -> np.ndarray:
        """One row of 512 numbers per photo."""
        import torch

        rows = []
        for start in range(0, len(paths), batch):
            images = [open_photo(p) for p in paths[start : start + batch]]
            inputs = self.processor(images=images, return_tensors="pt")  # 224 x 224 pixels
            with torch.no_grad():
                pooled = self.model.vision_model(**inputs).pooler_output  # (batch, 768)
                rows.append(self.model.visual_projection(pooled).numpy())  # (batch, 512)
        return normalize(np.concatenate(rows))

    def texts(self, sentences: Sequence[str]) -> np.ndarray:
        """One row of 512 numbers per sentence."""
        import torch

        inputs = self.processor(text=list(sentences), return_tensors="pt", padding=True)
        with torch.no_grad():
            pooled = self.model.text_model(**inputs).pooler_output  # (batch, 512)
            return normalize(self.model.text_projection(pooled).numpy())


# endregion
