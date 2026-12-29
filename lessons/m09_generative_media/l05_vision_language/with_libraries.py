"""The real models: OpenAI's CLIP, and SmolVLM, a small model that chats about pictures.

uv run python -m lessons.m09_generative_media.l05_vision_language.with_libraries

Downloads about 1.1 GB from Hugging Face the first time and needs no GPU.
"""

from __future__ import annotations

from functools import cache

import numpy as np
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor, CLIPModel, CLIPProcessor

from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l05_vision_language.photos import add_sticker, load_photos

CLIP = "openai/clip-vit-base-patch32"
SMOLVLM = "HuggingFaceTB/SmolVLM-256M-Instruct"


@cache
def load_clip() -> tuple[CLIPModel, CLIPProcessor]:
    return CLIPModel.from_pretrained(CLIP).eval(), CLIPProcessor.from_pretrained(CLIP)


@cache
def load_smolvlm():
    model = AutoModelForImageTextToText.from_pretrained(SMOLVLM, dtype=torch.float32)
    return model.eval(), AutoProcessor.from_pretrained(SMOLVLM)


# region: zero_shot
@torch.no_grad()
def zero_shot(image: Image.Image, labels: list[str]) -> dict[str, float]:
    """Classify a photo into labels made up on the spot."""
    model, processor = load_clip()
    captions = [f"a photo of {label}" for label in labels]
    inputs = processor(text=captions, images=image, return_tensors="pt", padding=True)
    logits = model(**inputs).logits_per_image[0]  # 100 x cosine similarity
    return dict(zip(labels, logits.softmax(-1).tolist(), strict=True))


# endregion


@torch.no_grad()
def embed(images: list[Image.Image], texts: list[str]) -> tuple[np.ndarray, np.ndarray, float]:
    """Unit-length CLIP vectors for images and texts, and CLIP's learned logit scale."""
    model, processor = load_clip()
    out = model(**processor(text=texts, images=images, return_tensors="pt", padding=True))
    return out.image_embeds.numpy(), out.text_embeds.numpy(), model.logit_scale.exp().item()


# region: ask
@torch.no_grad()
def ask(image: Image.Image, question: str) -> str:
    """Ask a vision-language model about a photo."""
    model, processor = load_smolvlm()
    content = [{"type": "image"}, {"type": "text", "text": question}]
    messages = [{"role": "user", "content": content}]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=prompt, images=[image], do_image_splitting=False, return_tensors="pt")
    output = model.generate(**inputs, max_new_tokens=40, do_sample=False)
    answer = output[0, inputs["input_ids"].shape[1] :]
    return processor.decode(answer, skip_special_tokens=True).strip()


# endregion


@torch.no_grad()
def ask_with_details(image: Image.Image, question: str) -> dict:
    """The same call, but returning the token sequence and the probability of each answer token."""
    model, processor = load_smolvlm()
    messages = [
        {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": question}]}
    ]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=prompt, images=[image], do_image_splitting=False, return_tensors="pt")
    out = model.generate(
        **inputs,
        max_new_tokens=40,
        do_sample=False,
        return_dict_in_generate=True,
        output_scores=True,
    )
    ids = inputs["input_ids"][0].tolist()
    is_image = [i == model.config.image_token_id for i in ids]
    first = is_image.index(True)
    last = len(ids) - is_image[::-1].index(True)
    decode = processor.tokenizer.decode
    answer = []
    for token, scores in zip(out.sequences[0, len(ids) :].tolist(), out.scores, strict=True):
        if token in processor.tokenizer.all_special_ids:
            break
        answer.append({"text": decode([token]), "p": scores[0].softmax(-1)[token].item()})
    return {
        "before": [decode([i]) for i in ids[:first]],
        "image_tokens": sum(is_image),
        "after": [decode([i]) for i in ids[last:]],
        "answer": answer,
    }


def main() -> None:
    seed_everything(0)
    photos = load_photos()
    labels = ["a cat", "a tiger", "a rocket", "breakfast"]
    for name, photo in {
        "the cat": photos["cat"],
        "the cat with a sticker that says rocket": add_sticker(photos["cat"], "rocket"),
    }.items():
        print(name)
        for label, p in zero_shot(photo, labels).items():
            print(f"  {label:10s} {p:.3f}")
    question = "What is in this picture? Answer in one short sentence."
    print("SmolVLM on the astronaut:", ask(photos["astronaut"], question))


if __name__ == "__main__":
    main()
