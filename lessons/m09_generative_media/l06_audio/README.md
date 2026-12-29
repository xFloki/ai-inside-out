# Audio

Module 09, Generative media · Lesson 6 of 7 · **[Open the interactive lesson](https://xfloki.github.io/ai-inside-out/generative-media/audio/)**

After this lesson you will understand how a sound becomes a picture of pitch over time, how
Whisper turns that picture into text, and how a voice is made from such a picture.

## What is here

| File                | What it does                                                                 |
| ------------------- | ---------------------------------------------------------------------------- |
| `spectrogram.py`    | Matching one pitch, the short-time Fourier transform, the mel scale, log-mel |
| `griffin_lim.py`    | From a spectrogram back to a sound, by repairing the phase step by step      |
| `with_libraries.py` | Whisper tiny (speech to text) and HiFi-GAN (mel picture to voice)            |
| `export.py`         | Makes the clips, runs both models and writes the data the page shows         |

## How it works

1. **One pitch.** Multiply the sound by a cosine and a sine of that pitch and add up. Only a pitch
   that is in the sound adds up to something. Doing this for all pitches is the Fourier transform.
2. **Slices.** Cut the sound into overlapping slices (25 ms every 10 ms for Whisper), fade each one
   in and out, and transform it. Side by side, the results are the spectrogram.
3. **Mel and logarithm.** 201 frequencies become 80 rows, narrow for low pitches and wide for high
   ones, and power becomes its logarithm. `log_mel` agrees with Whisper's own feature extractor.
4. **Whisper** is an encoder that reads the picture and a decoder that writes tokens while
   attending to it.
5. **Synthesis** goes the other way. The spectrogram has lost the phase, so a vocoder has to
   supply it: Griffin-Lim by iteration, HiFi-GAN by having learned voices.

## Run it

```bash
uv run python -m lessons.m09_generative_media.l06_audio.spectrogram
uv run python -m lessons.m09_generative_media.l06_audio.griffin_lim
uv run python -m lessons.m09_generative_media.l06_audio.with_libraries   # 200 MB download
uv run pytest lessons/m09_generative_media/l06_audio
```

`spectrogram` prints:

```
a chord of 440 Hz (0.6) and 660 Hz (0.3), one second long: (16000,)
  match with 330 Hz: 0.00
  match with 440 Hz: 0.60
  match with 550 Hz: 0.00
  match with 660 Hz: 0.30
its spectrogram: (101, 201) (slices, frequencies)
its log-mel picture: (80, 100) (mel rows, slices)
```

`griffin_lim` prints:

```
  0 steps: spectral error 0.646
  1 steps: spectral error 0.359
 10 steps: spectral error 0.203
100 steps: spectral error 0.115
```

`with_libraries` transcribes the clips of the page. Only the first three contain speech:

```
the actor said:  Stuff it into you, his belly counselled him.
speech       ->  Stuffed into you, his belly couched him.
noisy        ->  Stuff it into you. It's fairly powerful, then.
very_noisy   ->  That's the door.
silence      ->  you
tune         ->  you
```

`export.py` also needs `ffmpeg`, to decode the original recording.

## Recording

The sentence is utterance 1089-134686-0001 of [LibriSpeech](https://www.openslr.org/12)
(Panayotov and others, 2015), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The text
is from James Joyce, _A Portrait of the Artist as a Young Man_ (1916). We changed its volume, added
noise to two copies, and rebuilt four from their spectrograms. The other sounds are synthetic.

## Go deeper

- Alec Radford and others, _Robust Speech Recognition via Large-Scale Weak Supervision_ (2022),
  [arXiv:2212.04356](https://arxiv.org/abs/2212.04356)
- Allison Koenecke and others, _Careless Whisper: Speech-to-Text Hallucination Harms_ (2024),
  [arXiv:2402.08021](https://arxiv.org/abs/2402.08021)
- Jungil Kong and others, _HiFi-GAN_ (2020), [arXiv:2010.05646](https://arxiv.org/abs/2010.05646)
- Chengyi Wang and others, _Neural Codec Language Models are Zero-Shot Text to Speech Synthesizers_
  (2023), [arXiv:2301.02111](https://arxiv.org/abs/2301.02111)
