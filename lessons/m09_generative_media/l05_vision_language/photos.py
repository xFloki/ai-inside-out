"""The eight photos this lesson looks at, and the sticker that fools CLIP.

Six come from scikit-image's sample data and are free of copyright restrictions: the cat (CC0,
Stefan van der Walt), the coffee (CC0, Rachel Michetti), the astronaut (NASA), the rocket (SpaceX),
the moon (NASA) and the coins (Brooklyn Museum). Two ship with scikit-learn under CC BY 2.0, both
credited there to danielbuechele: the temple and the flower.
"""

from __future__ import annotations

import base64
import io

from PIL import Image, ImageDraw, ImageFont
from sklearn.datasets import load_sample_image

from lessons.common.data import fetch

BASE = "https://raw.githubusercontent.com/scikit-image/scikit-image/v0.24.0/skimage/data/"
FILES = {
    "cat": ("chelsea.png", "596aa1e7cb875eb79f437e310381d26b338a81c2da23439704a73c4651e8c4bb"),
    "coffee": ("coffee.png", "cc02f8ca188b167c775a7101b5d767d1e71792cf762c33d6fa15a4599b5a8de7"),
    "astronaut": (
        "astronaut.png",
        "88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5",
    ),
    "rocket": ("rocket.jpg", "c2dd0de7c538df8d111e479619b129464d0269d0ae5fd18ca91d33a7fdfea95c"),
    "moon": ("moon.png", "78739619d11f7eb9c165bb5d2efd4772cee557812ec847532dbb1d92ef71f577"),
    "coins": ("coins.png", "f8d773fc9cfa6f4d8e5942dc34d0a0788fcaed2a4fefbbed0aef5398d7ef4cba"),
}
SIZE = 224


def square(image: Image.Image) -> Image.Image:
    """Crop the center square and resize it to the 224 pixels CLIP expects."""
    width, height = image.size
    side = min(width, height)
    left, top = (width - side) // 2, (height - side) // 2
    box = (left, top, left + side, top + side)
    return image.convert("RGB").crop(box).resize((SIZE, SIZE), Image.Resampling.BICUBIC)


def load_photos() -> dict[str, Image.Image]:
    photos = {
        name: square(Image.open(fetch(BASE + file, f"skimage/{file}", sha256=sha256)))
        for name, (file, sha256) in FILES.items()
    }
    photos["temple"] = square(Image.fromarray(load_sample_image("china.jpg")))
    photos["flower"] = square(Image.fromarray(load_sample_image("flower.jpg")))
    return photos


def add_sticker(photo: Image.Image, word: str) -> Image.Image:
    """Stick a white label with a word on it onto the photo."""
    photo = photo.copy()
    pen = ImageDraw.Draw(photo)
    pen.rectangle((47, 150, 177, 204), fill="white")
    pen.text((112, 176), word, fill="black", anchor="mm", font=ImageFont.load_default(38))
    return photo


def data_url(photo: Image.Image) -> str:
    """The photo as text, so that it travels inside a JSON file."""
    buffer = io.BytesIO()
    photo.save(buffer, format="JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()
