/**
 * Data shapes and small helpers for the attention pieces of this lesson.
 * The files are written by lessons/m04_transformer/l01_attention_intuition/export.py.
 */
import type { Tensor } from '@core/data';

export const LESSON = 'm04_transformer/l01_attention_intuition';

export interface Sentence {
  id: string;
  text: string;
  note: string;
  tokens: string[];
  next: { token: string; prob: number }[];
}

export interface Preset {
  id: string;
  sentence: string;
  layer: number;
  head: number;
  /** Position of the token that asks. */
  source: number;
  /** Position of the token it looks at most. */
  target: number;
  weight: number;
  title: string;
  note: string;
}

export interface SentencesFile {
  model: { model: string; n_layer: number; n_head: number; start_token: string };
  sentences: Sentence[];
  presets: Preset[];
}

export interface Toy {
  tokens: string[];
  query_token: string;
  key_dims: string[];
  value_dims: string[];
  query: number[];
  keys: number[][];
  values: number[][];
  dot_products: number[];
  scores: number[];
  weights: number[];
  output: number[];
  hard_output: number[];
  /** Other questions the same token could ask, with the weights Python computed for each. */
  queries: { label: string; query: number[]; weights: number[] }[];
}

/**
 * Titles of the six presets, in order. The scene needs them before the data arrives; a test
 * checks that they match the exported presets.
 */
export const TOUR = [
  'A pronoun finds its noun',
  'One step back',
  'Who gets the drink?',
  'A verb finds its subject',
  'What came next last time?',
  'Nothing to find',
] as const;

/** A head is called parked when it puts at least this much weight on the start token. */
export const PARKED = 0.8;

/** Attention weights are stored as bytes: weight = byte / SCALE. */
export const SCALE = 255;

/**
 * The weights one token puts on every token, in one head.
 * `attention` has shape (layer, head, from, to).
 */
export function attentionRow(
  attention: Tensor,
  layer: number,
  head: number,
  from: number,
): number[] {
  const [, nHead, nTokens] = attention.shape;
  const start = ((layer * nHead + head) * nTokens + from) * nTokens;
  const row = new Array<number>(nTokens);
  for (let to = 0; to < nTokens; to++) row[to] = attention.data[start + to] / SCALE;
  return row;
}

/**
 * How strongly each head points at a real token: for every (layer, head), the largest weight
 * that `from` puts on any token other than the start token (position 0). With `from` null,
 * the average over all tokens after the start token. Returns [layer][head].
 */
export function headFocus(attention: Tensor, from: number | null): number[][] {
  const [nLayer, nHead, nTokens] = attention.shape;
  const sources = from === null ? Array.from({ length: nTokens - 1 }, (_, i) => i + 1) : [from];
  const out: number[][] = [];
  for (let layer = 0; layer < nLayer; layer++) {
    const rowOut: number[] = [];
    for (let head = 0; head < nHead; head++) {
      let total = 0;
      for (const source of sources) {
        const row = attentionRow(attention, layer, head, source);
        let best = 0;
        for (let to = 1; to < nTokens; to++) best = Math.max(best, row[to]);
        total += best;
      }
      rowOut.push(total / sources.length);
    }
    out.push(rowOut);
  }
  return out;
}

/**
 * Attention over the toy keys for one query, multiplied by `sharpness`. The same four steps as
 * attention() in attention.py: score, scale, softmax, blend.
 */
export function softLookup(
  toy: Toy,
  query: readonly number[],
  sharpness: number,
): { dots: number[]; scores: number[]; weights: number[]; output: number[] } {
  const dots = toy.keys.map((key) => key.reduce((acc, k, i) => acc + k * query[i] * sharpness, 0));
  const scores = dots.map((d) => d / Math.sqrt(query.length));
  const top = Math.max(...scores);
  const exps = scores.map((s) => Math.exp(s - top));
  const total = exps.reduce((a, b) => a + b, 0);
  const weights = exps.map((e) => e / total);
  const output = toy.values[0].map((_, d) =>
    weights.reduce((acc, w, j) => acc + w * toy.values[j][d], 0),
  );
  return { dots, scores, weights, output };
}
