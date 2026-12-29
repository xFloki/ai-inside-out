"""Two worked examples the lesson walks through: one distribution, many settings.

For a prompt where the model is unsure and one where it is fairly sure, apply every
sampling setting to the same logits and describe the distribution that is left: how
many characters can still be drawn, how undecided it is, and its five favorites.
"""

from __future__ import annotations

import numpy as np

from lessons.m04_transformer.l06_generation.sampling import (
    SamplingConfig,
    entropy_bits,
    next_token_probs,
)
from lessons.m04_transformer.l06_generation.tiny_gpt import TinyGPT

PROMPTS = {
    # The start of a speech: almost anything can follow.
    "unsure": "ROMEO:\n",
    # The middle of a word: a handful of letters are plausible.
    "fairly sure": "First Citizen:\nWe are accounted poor citizens, the p",
}

SETTINGS = {
    "as the model said": SamplingConfig(),
    "temperature 0.2": SamplingConfig(temperature=0.2),
    "temperature 2.0": SamplingConfig(temperature=2.0),
    "top-k 5": SamplingConfig(top_k=5),
    "top-p 0.9": SamplingConfig(top_p=0.9),
    "top-p 0.5": SamplingConfig(top_p=0.5),
    "repetition penalty 1.5": SamplingConfig(repetition_penalty=1.5),
}


def describe(model: TinyGPT, prompt: str, config: SamplingConfig) -> dict:
    """What is left of the model's distribution for ``prompt`` after ``config``."""
    ids = model.encode(prompt)
    probs = next_token_probs(model.logits(ids), ids, config)
    top = [i for i in np.argsort(-probs, kind="stable")[:5] if probs[i] > 0]
    return {
        "in_play": int((probs > 0).sum()),
        "bits": round(entropy_bits(probs), 2),
        "top": [{"char": model.vocab[i], "prob": round(float(probs[i]), 4)} for i in top],
    }


def build_examples(model: TinyGPT) -> list[dict]:
    return [
        {
            "name": name,
            "prompt": prompt,
            "settings": [
                {"setting": setting, **describe(model, prompt, config)}
                for setting, config in SETTINGS.items()
            ],
        }
        for name, prompt in PROMPTS.items()
    ]
