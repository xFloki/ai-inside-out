/** Shapes of the files written by lessons/m09_generative_media/l06_audio/export.py. */
export const LESSON = 'm09_generative_media/l06_audio';
export const SAMPLE_RATE = 16_000;

export interface HeardToken {
  text: string;
  p: number;
  /** Where the model looked, one value per 20 ms of sound, the largest is 1. */
  attention: number[];
}

export interface Whisper {
  model: string;
  spoken: string;
  clips: {
    name: string;
    text: string;
    /** What it writes when the library's list of forbidden tokens is lifted. */
    text_without_bans: string;
    /** Whisper's own estimate that nobody speaks in the clip. */
    no_speech: number;
    tokens: HeardToken[];
  }[];
}

export interface Voices {
  voices: { name: string; steps: number | null; error: number }[];
}

/** 16-bit samples to the -1..1 range Web Audio and the math use. */
export function toFloat(samples: ArrayLike<number>): Float32Array {
  return Float32Array.from(samples, (s) => s / 32768);
}
