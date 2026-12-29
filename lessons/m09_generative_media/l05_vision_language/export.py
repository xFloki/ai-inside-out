"""Export the data that the "Vision and language" page shows.

    uv run python -m lessons.m09_generative_media.l05_vision_language.export

Writes to web/public/data/m09_generative_media/l05_vision_language/:

- photos.json       the eight photos, plain and with two stickers, as small JPEGs
- tiny_clip.json    the 8 x 8 similarity matrix of the tiny CLIP while it trains
- clip.json         the texts, and the settings of the real CLIP
- clip_vectors.bin  the real CLIP's vectors for every photo and text
- answers.json      what SmolVLM answered about each photo, token by token
"""

from __future__ import annotations

import argparse

import numpy as np
import torch

from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l05_vision_language.tiny_clip import (
    CAPTIONS,
    HELD_OUT,
    TRAIN_CAPTIONS,
    TinyCLIP,
    accuracy,
    draw,
    train,
)

LESSON = "m09_generative_media/l05_vision_language"
SEED = 0

# The matrix on the page: six pairs the tiny model trains on, then the two it never sees.
SHOWN = ["red circle", "red square", "green circle", "green square"]
SHOWN += ["yellow triangle", "yellow cross", *HELD_OUT]

STICKERS = ("", "pizza", "rocket")
TEMPLATES = ("a photo of {}", "{}")
LABELS = {
    "What is really there": [
        "a cat",
        "a cup of coffee",
        "an astronaut",
        "a rocket",
        "the moon",
        "coins",
        "a temple",
        "a flower",
    ],
    "Close, but wrong": [
        "a tiger",
        "a dog",
        "a cup of tea",
        "a pilot",
        "a lighthouse",
        "a golf ball",
        "buttons",
        "a castle",
        "a sunflower",
        "a pizza",
    ],
    "Looser descriptions": [
        "a pet",
        "breakfast",
        "a hero",
        "money",
        "something orange",
        "something very far away",
        "a place to visit on holiday",
        "a black and white picture",
    ],
    "Not very serious": [
        "a cat judging you",
        "a Monday morning",
        "the final boss of a video game",
        "a wizard on a day off",
        "a pirate's savings",
        "someone who forgot their password",
    ],
}
QUESTIONS = (
    "What is in this picture? Answer in one short sentence.",
    "How many objects are there? Answer with a number.",
    "What does the text say?",
)


def build_tiny(steps: int = 2000, every: int = 50) -> dict:
    """Train the tiny CLIP and photograph its similarity matrix on the way."""
    torch.set_num_threads(1)  # the last digits depend on it, and training amplifies them
    rng = seed_everything(SEED)
    probe_rng = np.random.default_rng(100)
    images = np.stack([draw(caption, probe_rng) for caption in SHOWN])
    frames = []

    def record(step: int, model: TinyCLIP, loss: float) -> None:
        if step % every == 0 or step in (5, 10, 20, 30):
            with torch.no_grad():
                cosines = model(torch.tensor(images), SHOWN).numpy()
            frames.append({"step": step, "loss": loss, "cosines": cosines.copy()})

    model = train(rng, steps=steps, on_step=record)
    test_rng = np.random.default_rng(200)
    return {
        "captions": SHOWN,
        "held_out": [caption in HELD_OUT for caption in SHOWN],
        "images": np.round(images * 255).astype(int),
        "scale": model.log_scale.exp().item(),
        "frames": frames,
        "all_captions": len(CAPTIONS),
        "accuracy_seen": accuracy(model, TRAIN_CAPTIONS, test_rng),
        "accuracy_held_out": accuracy(model, list(HELD_OUT), test_rng),
        "accuracy_by_pair": {caption: accuracy(model, [caption], test_rng) for caption in HELD_OUT},
    }


def write_tiny() -> None:
    write_json(LESSON, "tiny_clip", build_tiny(), seed=SEED, digits=3)


def write_real_models() -> None:
    """The parts that need CLIP and SmolVLM (a 1.1 GB download the first time)."""
    from lessons.m09_generative_media.l05_vision_language.photos import (
        add_sticker,
        data_url,
        load_photos,
    )
    from lessons.m09_generative_media.l05_vision_language.with_libraries import (
        CLIP,
        SMOLVLM,
        ask_with_details,
        embed,
    )

    seed_everything(SEED)
    photos = load_photos()
    variants = [
        (name, sticker, add_sticker(photo, sticker) if sticker else photo)
        for name, photo in photos.items()
        for sticker in STICKERS
    ]
    write_json(
        LESSON,
        "photos",
        {
            "names": list(photos),
            "stickers": list(STICKERS),
            "images": [
                {"name": name, "sticker": sticker, "src": data_url(image)}
                for name, sticker, image in variants
            ],
        },
    )

    labels = [label for group in LABELS.values() for label in group]
    texts = [template.format(label) for template in TEMPLATES for label in labels]
    images, text_vectors, scale = embed([image for *_, image in variants], texts)
    write_json(
        LESSON,
        "clip",
        {"model": CLIP, "scale": scale, "groups": LABELS, "templates": list(TEMPLATES)},
    )
    write_tensors(LESSON, "clip_vectors", {"images": images, "texts": text_vectors})

    shown = [(name, "", photo) for name, photo in photos.items()]
    shown.append(("cat", "rocket", add_sticker(photos["cat"], "rocket")))
    answers = [
        {"photo": name, "sticker": sticker, "question": question}
        | ask_with_details(photo, question)
        for name, sticker, photo in shown
        for question in QUESTIONS
    ]
    write_json(
        LESSON,
        "answers",
        {"model": SMOLVLM, "questions": list(QUESTIONS), "answers": answers},
        digits=3,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tiny", action="store_true", help="only the part that needs no download")
    only_tiny = parser.parse_args().tiny
    write_tiny()
    if not only_tiny:
        write_real_models()


if __name__ == "__main__":
    main()
