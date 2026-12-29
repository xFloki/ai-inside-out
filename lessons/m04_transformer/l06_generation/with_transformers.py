"""The same sampling pipeline, built from the parts of Hugging Face Transformers.

    uv run python -m lessons.m04_transformer.l06_generation.with_transformers

``model.generate(do_sample=True, temperature=..., top_k=..., top_p=..., repetition_penalty=...)``
turns its arguments into a list of small objects that each edit the logits. This file
builds that list by hand and checks that it gives the distribution ``sampling.py`` gives.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import torch
from transformers.generation.logits_process import (
    LogitsProcessorList,
    RepetitionPenaltyLogitsProcessor,
    TemperatureLogitsWarper,
    TopKLogitsWarper,
    TopPLogitsWarper,
)

from lessons.m04_transformer.l06_generation.examples import PROMPTS
from lessons.m04_transformer.l06_generation.sampling import SamplingConfig, next_token_probs
from lessons.m04_transformer.l06_generation.tiny_gpt import TinyGPT


# region: hf_pipeline
def hf_processors(config: SamplingConfig) -> LogitsProcessorList:
    """The list ``generate`` builds from these settings, in the order it applies them."""
    steps = LogitsProcessorList()
    if config.repetition_penalty != 1.0:
        steps.append(RepetitionPenaltyLogitsProcessor(config.repetition_penalty))
    if config.temperature != 1.0:
        steps.append(TemperatureLogitsWarper(config.temperature))
    if config.top_k > 0:
        steps.append(TopKLogitsWarper(config.top_k))
    if config.top_p < 1.0:
        steps.append(TopPLogitsWarper(config.top_p))
    return steps


# endregion


def hf_next_token_probs(
    logits: np.ndarray, previous_ids: Sequence[int], config: SamplingConfig
) -> np.ndarray:
    """The distribution Transformers would sample the next token from."""
    recent = list(previous_ids[-config.penalty_window :])
    input_ids = torch.tensor([recent], dtype=torch.long)
    scores = torch.tensor(logits, dtype=torch.float64).unsqueeze(0)
    return torch.softmax(hf_processors(config)(input_ids, scores), dim=-1)[0].numpy()


def main() -> None:
    model = TinyGPT.load()
    config = SamplingConfig(temperature=0.8, top_k=20, top_p=0.95, repetition_penalty=1.2)
    print("temperature 0.8, top-k 20, top-p 0.95, repetition penalty 1.2")
    for prompt in PROMPTS.values():
        ids = model.encode(prompt)
        logits = model.logits(ids)
        ours = next_token_probs(logits, ids, config)
        theirs = hf_next_token_probs(logits, ids, config)
        print(
            f"after {prompt[-10:]!r}: {int((ours > 0).sum())} characters in play, "
            f"largest difference from Transformers {np.abs(ours - theirs).max():.1e}"
        )


if __name__ == "__main__":
    main()
