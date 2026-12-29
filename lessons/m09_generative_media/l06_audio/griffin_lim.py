"""Back from a spectrogram to a sound: the Griffin-Lim algorithm, in NumPy.

uv run python -m lessons.m09_generative_media.l06_audio.griffin_lim
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l06_audio.spectrogram import stft, tone

WINDOW = 512
HOP = 128


# region: istft
def istft(slices: np.ndarray, length: int, window_size: int = WINDOW, hop: int = HOP):
    """Turn every slice back into a piece of sound and add the overlapping pieces up."""
    fade = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(window_size) / window_size)
    pieces = np.fft.irfft(slices, n=window_size) * fade
    total = np.zeros(window_size + hop * (len(slices) - 1))
    weight = np.zeros_like(total)
    for i, piece in enumerate(pieces):
        total[i * hop : i * hop + window_size] += piece
        weight[i * hop : i * hop + window_size] += fade**2
    sound = total / np.maximum(weight, 1e-8)
    return sound[window_size // 2 : window_size // 2 + length]


# endregion


# region: griffin_lim
def griffin_lim(
    loudness: np.ndarray, length: int, steps: int, rng: np.random.Generator
) -> np.ndarray:
    """Find a sound whose spectrogram has this loudness, starting from random timing."""
    phase = np.exp(2j * np.pi * rng.random(loudness.shape))
    sound = istft(loudness * phase, length)
    for _ in range(steps):
        slices = stft(sound, WINDOW, HOP)  # what timing would this sound really have?
        phase = slices / np.maximum(np.abs(slices), 1e-8)
        sound = istft(loudness * phase, length)  # keep that timing, restore the loudness
    return sound


# endregion


def spectral_error(sound: np.ndarray, loudness: np.ndarray) -> float:
    """How far the spectrogram of ``sound`` is from the one we wanted, as a fraction."""
    difference = np.abs(stft(sound, WINDOW, HOP)) - loudness
    return float(np.linalg.norm(difference) / np.linalg.norm(loudness))


def main() -> None:
    chord = tone(440, 1.0, 0.6) + tone(660, 1.0, 0.3)
    loudness = np.abs(stft(chord, WINDOW, HOP))
    for steps in (0, 1, 10, 100):
        sound = griffin_lim(loudness, len(chord), steps, seed_everything(0))
        print(f"{steps:3d} steps: spectral error {spectral_error(sound, loudness):.3f}")


if __name__ == "__main__":
    main()
