/**
 * Data shapes and helpers for the position pieces.
 * The files are written by lessons/m04_transformer/l03_position/export.py.
 */
export const LESSON = 'm04_transformer/l03_position';

export interface SinusoidalFile {
  n_positions: number;
  d_model: number;
  /** Radians per position, one per pair of dimensions. */
  frequencies: number[];
  /** [position][dimension]; even dimensions are sines, odd ones cosines. */
  encoding: number[][];
}

export interface RopeFile {
  n_positions: number;
  d_head: number;
  base: number;
  frequencies: number[];
  q: number[];
  k: number[];
  /** [position][dimension]: the query and the key after rotation to that position. */
  q_rotated: number[][];
  k_rotated: number[][];
  /** [query position][key position][pair]: what each pair adds to the score. */
  pair_scores: number[][][];
  /** [query position][key position] */
  scores: number[][];
}

export interface SimilarityFile {
  n_positions: number;
  d_model: number;
  model: string;
  sinusoidal: number[][];
  learned: number[][];
}

export interface ExperimentFile {
  task: string;
  n_tokens: number;
  vocab: number;
  d_model: number;
  runs: { scheme: string; steps: number[]; accuracy: number[] }[];
}

/** How many positions it takes a pair to turn once: 2π / frequency. */
export function period(frequency: number): number {
  return (2 * Math.PI) / frequency;
}

/**
 * The RoPE score as a function of offset (query position minus key position), read from the
 * exported table. Works because the score depends only on the offset.
 */
export function scoreByOffset(
  scores: readonly (readonly number[])[],
): { offset: number; score: number }[] {
  const n = scores.length;
  const out: { offset: number; score: number }[] = [];
  for (let offset = -(n - 1); offset <= n - 1; offset++) {
    out.push({ offset, score: offset >= 0 ? scores[offset][0] : scores[0][-offset] });
  }
  return out;
}

/** Parses "#rrggbb" or "rgb(r g b)" as written in the design tokens. */
export function parseColor(text: string): [number, number, number] {
  const value = text.trim();
  const hex = /^#([0-9a-f]{6})$/i.exec(value);
  if (hex) {
    const n = parseInt(hex[1], 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  const parts = value.match(/[\d.]+/g);
  if (parts && parts.length >= 3) return [Number(parts[0]), Number(parts[1]), Number(parts[2])];
  return [128, 128, 128];
}

/** Linear mix of two colors: t = 0 gives a, t = 1 gives b. */
export function mixColor(
  a: readonly number[],
  b: readonly number[],
  t: number,
): [number, number, number] {
  const u = Math.min(1, Math.max(0, t));
  return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
}
