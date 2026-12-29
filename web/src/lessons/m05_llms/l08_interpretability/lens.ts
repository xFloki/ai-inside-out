/** Types of the l08_interpretability exports, and small helpers the pieces share. */

export const LESSON = 'm05_llms/l08_interpretability';

export interface Sentence {
  id: string;
  text: string;
  tokens: string[];
  /** For every position: the first depth from which the final answer stays the top guess. */
  first_layer: number[];
  answer: string[];
  /** All of these are [depth][position]; depth 0 is the embeddings, depth l is after block l. */
  answer_prob: number[][];
  answer_rank: number[][];
  entropy_bits: number[][];
  top_tokens: string[][][];
  top_probs: number[][][];
}

export interface LensData {
  model: string;
  n_layer: number;
  sentences: Sentence[];
}

export interface ProbeData {
  n_train: number;
  n_test: number;
  real: number[];
  control: number[];
}

export interface Feature {
  id: number;
  frequency: number;
  examples: { before: string; token: string; after: string; activation: number }[];
}

export interface SaeData {
  layer: number;
  n_tokens: number;
  d_model: number;
  report: {
    variance_explained: number;
    active_per_token: number;
    dead_features: number;
    n_features: number;
  };
  /** The same report on tokens the dictionary was not trained on. */
  held_out: { variance_explained: number; active_per_token: number };
  features: Feature[];
}

export const depthName = (depth: number) => (depth === 0 ? 'embeddings' : `block ${depth}`);

/** The positions to draw when only `max` columns fit: always the last ones, never the start token. */
export function visiblePositions(nTokens: number, max: number): number[] {
  const all = Array.from({ length: nTokens - 1 }, (_, i) => i + 1);
  return all.slice(-Math.max(1, max));
}

/** The first depth from which the final answer stays on top, computed from the ranks. */
export function settlesAt(ranks: readonly number[]): number {
  let depth = ranks.length;
  while (depth > 0 && ranks[depth - 1] === 0) depth--;
  return depth;
}
