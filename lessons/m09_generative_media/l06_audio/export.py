"""Export the data that the "Audio" page shows.

    uv run python -m lessons.m09_generative_media.l06_audio.export

Writes to web/public/data/m09_generative_media/l06_audio/:

- sounds.bin     the clips the page can play, 16-bit samples at 16,000 per second
- whisper.json   what Whisper tiny heard in five of them, token by token
- mels.bin       the log-mel pictures of the same five, one byte per cell
- voices.json    how close each rebuilt voice is to the original spectrogram
- check.json     a few spectrogram values, so that the browser code can be tested against NumPy

The recording is utterance 1089-134686-0001 of LibriSpeech (test-clean), CC BY 4.0. Decoding it
needs ffmpeg, but only here: everything else reads the exported samples.
"""

from __future__ import annotations

import subprocess

import numpy as np
import torch

from lessons.common.data import fetch
from lessons.common.export import write_json, write_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l06_audio.griffin_lim import (
    HOP,
    WINDOW,
    griffin_lim,
    spectral_error,
)
from lessons.m09_generative_media.l06_audio.spectrogram import SAMPLE_RATE, log_mel, stft, tone

LESSON = "m09_generative_media/l06_audio"
SEED = 0
CLIP_URL = "https://huggingface.co/datasets/Narsil/asr_dummy/resolve/main/2.flac"
CLIP_SHA256 = "3fc09ec6d4cc496c530b2019b17bd8fc8ef8a43d6697090971dd1d52cc3d4d89"
SPOKEN = "Stuff it into you, his belly counselled him."
GRIFFIN_LIM_STEPS = (0, 3, 100)


def load_recording() -> np.ndarray:
    """The spoken sentence, scaled so that its loudest sample is 0.8."""
    path = fetch(CLIP_URL, "librispeech/1089-134686-0001.flac", sha256=CLIP_SHA256)
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-ar", str(SAMPLE_RATE), "-ac", "1"]
    raw = subprocess.run([*command, "-f", "s16le", "-"], capture_output=True, check=True).stdout
    samples = np.frombuffer(raw, dtype="<i2") / 32768
    return 0.8 * samples / np.abs(samples).max()


def add_noise(speech: np.ndarray, decibels: float, rng: np.random.Generator) -> np.ndarray:
    """White noise, with the speech ``decibels`` louder than the noise."""
    noise = rng.normal(size=len(speech)) * speech.std() * 10 ** (-decibels / 20)
    mixed = speech + noise
    return 0.8 * mixed / np.abs(mixed).max()


def make_tune() -> np.ndarray:
    """Eight plucked notes, no words."""
    notes = []
    for frequency in (262, 330, 392, 523, 392, 330, 262, 262):
        note = tone(frequency, 0.375, 0.5)
        notes.append(note * np.exp(-6 * np.arange(len(note)) / SAMPLE_RATE))
    return np.concatenate(notes)


def to_int16(samples: np.ndarray) -> np.ndarray:
    return np.round(np.clip(samples, -1, 1) * 32767).astype(np.int16)


def build_sounds() -> dict[str, np.ndarray]:
    rng = seed_everything(SEED)
    speech = load_recording()
    return {
        "speech": speech,
        "noisy": add_noise(speech, 0, rng),
        "very_noisy": add_noise(speech, -10, rng),
        "silence": np.zeros(2 * SAMPLE_RATE),
        "tune": make_tune(),
    }


def build_voices(speech: np.ndarray) -> tuple[dict[str, np.ndarray], list[dict]]:
    """The same sentence, rebuilt from its spectrogram in different ways."""
    from lessons.m09_generative_media.l06_audio.with_libraries import revoice

    loudness = np.abs(stft(speech, WINDOW, HOP))
    sounds, report = {}, [{"name": "speech", "steps": None, "error": 0.0}]
    for steps in GRIFFIN_LIM_STEPS:
        sound = griffin_lim(loudness, len(speech), steps, seed_everything(SEED))
        sounds[f"griffin_{steps}"] = sound
        error = spectral_error(sound, loudness)
        report.append({"name": f"griffin_{steps}", "steps": steps, "error": error})
    neural = revoice(speech.astype(np.float32))[: len(speech)]
    neural = np.pad(neural, (0, len(speech) - len(neural)))
    neural = neural * speech.std() / neural.std()
    sounds["neural"] = np.clip(neural, -1, 1)
    error = spectral_error(sounds["neural"], loudness)
    report.append({"name": "neural", "steps": None, "error": error})
    return sounds, report


def main() -> None:
    torch.set_num_threads(1)  # the neural vocoder's last digit depends on it
    from lessons.m09_generative_media.l06_audio.with_libraries import (
        WHISPER,
        transcribe_with_attention,
    )

    sounds = build_sounds()
    voices, report = build_voices(sounds["speech"])
    ints = {name: to_int16(samples) for name, samples in (sounds | voices).items()}
    write_tensors(LESSON, "sounds", ints, dtype="int16", meta={"sample_rate": SAMPLE_RATE})
    write_json(LESSON, "voices", {"voices": report}, seed=SEED, digits=3)

    heard, mels = [], {}
    for name in sounds:
        samples = (ints[name] / 32768).astype(np.float32)
        heard.append({"name": name} | transcribe_with_attention(samples))
        mel = log_mel(samples)
        low, high = mel.min(), max(mel.max(), mel.min() + 1e-6)
        mels[name] = np.round(255 * (mel - low) / (high - low)).astype(np.uint8)
    write_json(
        LESSON,
        "whisper",
        {"model": WHISPER, "spoken": SPOKEN, "clips": heard},
        seed=SEED,
        digits=3,
    )
    write_tensors(LESSON, "mels", mels, dtype="uint8")

    # Browser code uses the same conventions as `stft`, with a window of 512 samples.
    slices = np.abs(stft(ints["speech"] / 32768, WINDOW, HOP))
    write_json(
        LESSON,
        "check",
        {"window": WINDOW, "hop": HOP, "slice": 100, "loudness": slices[100][:64]},
        digits=6,
    )


if __name__ == "__main__":
    main()
