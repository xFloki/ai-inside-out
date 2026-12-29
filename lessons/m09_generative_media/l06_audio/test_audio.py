"""Tests for m09_generative_media/l06_audio. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import pytest
from transformers import WhisperFeatureExtractor

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l06_audio import export
from lessons.m09_generative_media.l06_audio.griffin_lim import (
    HOP,
    WINDOW,
    griffin_lim,
    istft,
    spectral_error,
)
from lessons.m09_generative_media.l06_audio.spectrogram import (
    hz_to_mel,
    log_mel,
    match,
    mel_filters,
    mel_to_hz,
    stft,
    tone,
)


def test_match_finds_the_amplitude_of_each_tone():
    chord = tone(440, 1.0, 0.6) + tone(660, 1.0, 0.3)
    assert match(chord, 440) == pytest.approx(0.6, abs=1e-6)
    assert match(chord, 660) == pytest.approx(0.3, abs=1e-6)
    assert match(chord, 550) == pytest.approx(0, abs=1e-6)


def test_stft_puts_a_tone_in_the_right_bin():
    slices = np.abs(stft(tone(1000, 0.5)))
    assert slices.shape == (51, 201)  # 0.5 s every 10 ms, 400 / 2 + 1 frequencies
    assert slices[25].argmax() == 1000 / (16_000 / 400)


def test_mel_scale_round_trip_and_spacing():
    hz = np.array([0, 200, 1000, 4000, 8000])
    assert np.allclose(mel_to_hz(hz_to_mel(hz)), hz)
    assert hz_to_mel(1000) == 15
    filters = mel_filters()
    assert filters.shape == (80, 201)
    assert (filters[70] > 0).sum() > (filters[5] > 0).sum()  # high rows are wider


def test_log_mel_agrees_with_whispers_own_feature_extractor():
    rng = seed_everything(0)
    sound = (0.3 * tone(300, 1.0) + 0.05 * rng.normal(size=16_000)).astype(np.float32)
    padded = np.pad(sound, (0, 29 * 16_000))
    theirs = WhisperFeatureExtractor()(sound, sampling_rate=16_000).input_features[0]
    assert np.allclose(log_mel(padded), theirs, atol=1e-3)


def test_istft_undoes_stft():
    sound = seed_everything(0).normal(size=4000)
    assert np.allclose(istft(stft(sound, WINDOW, HOP), 4000), sound, atol=1e-6)


def test_griffin_lim_gets_closer_with_more_steps():
    sound = tone(440, 0.5, 0.6) + tone(660, 0.5, 0.3)
    loudness = np.abs(stft(sound, WINDOW, HOP))
    errors = [
        spectral_error(griffin_lim(loudness, len(sound), steps, seed_everything(0)), loudness)
        for steps in (0, 5, 30)
    ]
    assert errors[0] > errors[1] > errors[2]


def test_exported_sounds_and_transcripts_belong_together():
    sounds = read_tensors(export.LESSON, "sounds")
    mels = read_tensors(export.LESSON, "mels")
    whisper = read_json(export.LESSON, "whisper")
    assert len(sounds["speech"]) == pytest.approx(3.275 * 16_000)
    for clip in whisper["clips"]:
        assert mels[clip["name"]].shape == (80, len(sounds[clip["name"]]) // 160)
        joined = "".join(token["text"] for token in clip["tokens"]).strip()
        assert joined == clip["text"]


def test_what_whisper_says_when_nobody_speaks():
    clips = {clip["name"]: clip for clip in read_json(export.LESSON, "whisper")["clips"]}
    assert clips["silence"]["text"] == "you"
    assert clips["silence"]["no_speech"] == pytest.approx(0.935, abs=0.001)
    assert clips["speech"]["no_speech"] < 0.01
    assert clips["tune"]["text"] == "you"
    assert clips["tune"]["text_without_bans"] == "(upbeat music)"
