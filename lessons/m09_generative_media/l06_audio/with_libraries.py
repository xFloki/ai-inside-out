"""Whisper listens, and a neural vocoder speaks.

uv run python -m lessons.m09_generative_media.l06_audio.with_libraries

Downloads about 200 MB from Hugging Face the first time and needs no GPU.
"""

from __future__ import annotations

from functools import cache

import numpy as np
import torch
from transformers import (
    SpeechT5FeatureExtractor,
    SpeechT5HifiGan,
    WhisperForConditionalGeneration,
    WhisperProcessor,
)

from lessons.common.export import read_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l06_audio.spectrogram import SAMPLE_RATE

LESSON = "m09_generative_media/l06_audio"
WHISPER = "openai/whisper-tiny"
VOCODER = "microsoft/speecht5_hifigan"


def load_clip(name: str = "speech") -> np.ndarray:
    """One of the short recordings the page uses, as numbers between -1 and 1."""
    return read_tensors(LESSON, "sounds")[name].astype(np.float32) / 32768


@cache
def load_whisper() -> tuple[WhisperForConditionalGeneration, WhisperProcessor]:
    # "eager" attention, because the page also shows where the model looks.
    model = WhisperForConditionalGeneration.from_pretrained(WHISPER, attn_implementation="eager")
    return model.eval(), WhisperProcessor.from_pretrained(WHISPER)


# region: transcribe
@torch.no_grad()
def transcribe(samples: np.ndarray) -> str:
    """Speech in, text out."""
    model, processor = load_whisper()
    inputs = processor(samples, sampling_rate=SAMPLE_RATE, return_tensors="pt")
    ids = model.generate(inputs.input_features, language="en", task="transcribe")
    return processor.batch_decode(ids, skip_special_tokens=True)[0].strip()


# endregion


@torch.no_grad()
def transcribe_with_attention(samples: np.ndarray) -> dict:
    """The transcript token by token: how likely each token was, and where the model looked.

    The attention is the mean over the decoder heads that OpenAI found to follow the audio
    ("alignment heads"), cut to the length of the clip. One column is 20 ms.
    """
    model, processor = load_whisper()
    features = processor(samples, sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features
    text = transcribe(samples)
    tokenizer = processor.tokenizer
    start = tokenizer.convert_tokens_to_ids(
        ["<|startoftranscript|>", "<|en|>", "<|transcribe|>", "<|notimestamps|>"]
    )
    words = tokenizer(" " + text, add_special_tokens=False).input_ids
    end = [tokenizer.eos_token_id]
    ids = torch.tensor([start + words + end])
    out = model(input_features=features, decoder_input_ids=ids, output_attentions=True)
    probabilities = out.logits[0].softmax(-1)
    heads = model.generation_config.alignment_heads
    looks = torch.stack([out.cross_attentions[layer][0, head] for layer, head in heads]).mean(0)
    n_columns = int(np.ceil(len(samples) / SAMPLE_RATE * 50))
    silent = tokenizer.convert_tokens_to_ids("<|nocaptions|>")  # Whisper's "nobody speaks"
    tokens = []
    for i, token in enumerate(words):
        # The position before a token is the one that predicts it.
        at = len(start) + i - 1
        row = looks[at, :n_columns]
        tokens.append(
            {
                "text": tokenizer.decode([token]),
                "p": probabilities[at, token].item(),
                "attention": (row / row.max()).numpy(),
            }
        )
    # The library forbids brackets, so "(upbeat music)" cannot be written unless we lift the ban.
    free = model.generate(
        features, language="en", task="transcribe", suppress_tokens=None, begin_suppress_tokens=None
    )
    return {
        "text": text,
        "text_without_bans": processor.batch_decode(free, skip_special_tokens=True)[0].strip(),
        "no_speech": probabilities[0, silent].item(),  # read right after <|startoftranscript|>
        "tokens": tokens,
    }


# region: vocoder
@torch.no_grad()
def revoice(samples: np.ndarray) -> np.ndarray:
    """Reduce speech to a mel spectrogram, then let a neural vocoder speak it again."""
    extractor = SpeechT5FeatureExtractor()
    mel = extractor(audio_target=samples, sampling_rate=SAMPLE_RATE, return_tensors="pt")
    vocoder = SpeechT5HifiGan.from_pretrained(VOCODER).eval()
    return vocoder(mel.input_values[0]).numpy()


# endregion


def main() -> None:
    seed_everything(0)
    print("the actor said:  Stuff it into you, his belly counselled him.")
    for name in ("speech", "noisy", "very_noisy", "silence", "tune"):
        print(f"{name:12s} ->  {transcribe(load_clip(name))}")


if __name__ == "__main__":
    main()
