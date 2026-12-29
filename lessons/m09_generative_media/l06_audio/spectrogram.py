"""From a sound wave to the picture a speech model reads, in NumPy.

uv run python -m lessons.m09_generative_media.l06_audio.spectrogram
"""

from __future__ import annotations

import numpy as np

SAMPLE_RATE = 16_000  # samples per second, the rate Whisper and most speech models use


def tone(frequency: float, seconds: float, amplitude: float = 1.0) -> np.ndarray:
    """A pure tone: a sine wave that goes up and down ``frequency`` times per second."""
    t = np.arange(round(seconds * SAMPLE_RATE)) / SAMPLE_RATE
    return amplitude * np.sin(2 * np.pi * frequency * t)


# region: match
def match(samples: np.ndarray, frequency: float) -> float:
    """How strongly a frequency is present: multiply by a wave of it, then add up."""
    t = np.arange(len(samples)) / SAMPLE_RATE
    in_step = np.sum(samples * np.cos(2 * np.pi * frequency * t))
    quarter_turn_late = np.sum(samples * np.sin(2 * np.pi * frequency * t))
    # Two probes, so that it does not matter where in its cycle the sound starts.
    return 2 * np.hypot(in_step, quarter_turn_late) / len(samples)


# endregion


# region: stft
def stft(samples: np.ndarray, window_size: int = 400, hop: int = 160) -> np.ndarray:
    """Short-time Fourier transform: the frequencies in each short slice of the sound."""
    padded = np.pad(samples, window_size // 2, mode="reflect")
    starts = range(0, len(padded) - window_size + 1, hop)
    slices = np.stack([padded[start : start + window_size] for start in starts])
    # Fade every slice in and out, so that its cut edges do not sound like clicks.
    fade = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(window_size) / window_size)
    return np.fft.rfft(slices * fade)  # (n_slices, window_size // 2 + 1), complex


# endregion


# region: mel
def hz_to_mel(hz: np.ndarray) -> np.ndarray:
    """The mel scale: even steps up to 1,000 Hz, then steps that grow with the pitch."""
    hz = np.asarray(hz, dtype=float)
    high = 15 + 27 * np.log(np.maximum(hz, 1000) / 1000) / np.log(6.4)
    return np.where(hz < 1000, 3 * hz / 200, high)


def mel_to_hz(mel: np.ndarray) -> np.ndarray:
    mel = np.asarray(mel, dtype=float)
    return np.where(mel < 15, 200 * mel / 3, 1000 * np.exp((mel - 15) * np.log(6.4) / 27))


def mel_filters(n_mels: int = 80, window_size: int = 400) -> np.ndarray:
    """Overlapping triangles, narrow for low pitches and wide for high ones."""
    bins = np.fft.rfftfreq(window_size, 1 / SAMPLE_RATE)
    edges = mel_to_hz(np.linspace(0, hz_to_mel(SAMPLE_RATE / 2), n_mels + 2))
    left, center, right = edges[:-2, None], edges[1:-1, None], edges[2:, None]
    rising = (bins - left) / (center - left)
    falling = (right - bins) / (right - center)
    triangles = np.maximum(0, np.minimum(rising, falling))
    return triangles * 2 / (right - left)  # equal area, (n_mels, n_bins)


# endregion


# region: log_mel
def log_mel(samples: np.ndarray, n_mels: int = 80) -> np.ndarray:
    """The picture Whisper reads: 80 rows of pitch, 100 columns per second."""
    power = np.abs(stft(samples)[:-1]) ** 2  # (n_slices, n_bins)
    mel = power @ mel_filters(n_mels).T  # (n_slices, n_mels)
    log = np.log10(np.maximum(mel, 1e-10))  # we hear ratios, not differences
    log = np.maximum(log, log.max() - 8)  # drop what is 80 dB below the loudest spot
    return ((log + 4) / 4).T  # (n_mels, n_slices)


# endregion


def main() -> None:
    chord = tone(440, 1.0, 0.6) + tone(660, 1.0, 0.3)
    print("a chord of 440 Hz (0.6) and 660 Hz (0.3), one second long:", chord.shape)
    for frequency in (330, 440, 550, 660):
        print(f"  match with {frequency} Hz: {match(chord, frequency):.2f}")
    print("its spectrogram:", stft(chord).shape, "(slices, frequencies)")
    print("its log-mel picture:", log_mel(chord).shape, "(mel rows, slices)")


if __name__ == "__main__":
    main()
