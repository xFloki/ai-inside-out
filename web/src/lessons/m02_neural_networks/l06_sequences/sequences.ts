/**
 * Helpers for the sequences lesson. The three models were trained and read by
 * `lessons/m02_neural_networks/l06_sequences/` (train.py, export.py); the page
 * only slices what they exported.
 */

export const LESSON = 'm02_neural_networks/l06_sequences';

export type Cell = 'rnn' | 'gru' | 'lstm';
export const CELLS: readonly Cell[] = ['rnn', 'gru', 'lstm'];

export interface SpaceUnit {
  unit: number;
  correlation: number;
  mean_after_space: number;
  mean_elsewhere: number;
  n_chars: number;
  /** Units whose correlation with "just read a space" is beyond 0.5 and whose mean changes sign. */
  n_tracking: number;
}

export interface CellSummary {
  name: string;
  n_parameters: number;
  val_loss: number;
  curve: { step: number[]; val_loss: number[] };
  sample: string;
  space_unit: SpaceUnit;
}

export interface Predictions {
  /** The three most likely next characters after each character read. */
  top_chars: string[][];
  top_probs: number[][];
  /** Probability given to the character that really came next (none after the last one). */
  p_next: number[];
}

export interface Preset {
  text: string;
  length: number;
  predictions: Record<Cell, Predictions>;
}

export interface Models {
  chars: string[];
  hidden_size: number;
  steps: number;
  cells: Record<Cell, CellSummary>;
  presets: Preset[];
}

export interface Fading {
  windows: number;
  length: number;
  distance: number[];
  rnn: number[];
  gru: number[];
  lstm: number[];
}

/**
 * How much each character read so far still matters for the prediction made
 * after character `t`, as a share of the one that matters most.
 *
 * `g` is the exported influence matrix, (T - 1) rows of T values: g[t][k] is the
 * length of the gradient of the loss at position t with respect to the input at k.
 * Returns t + 1 values in 0..1.
 */
export function influenceShares(g: ArrayLike<number>, T: number, t: number): number[] {
  const row = Array.from({ length: t + 1 }, (_, k) => g[t * T + k]);
  const top = Math.max(...row);
  return top > 0 ? row.map((value) => value / top) : row.map(() => 0);
}

/** How many of the characters read so far have at least `share` of the strongest influence. */
export function stillCounting(shares: readonly number[], share = 0.1): number {
  return shares.filter((value) => value >= share).length;
}

/**
 * The hidden states as a matrix for a heatmap: one row per hidden unit, one
 * column per character of the line. Columns after `upTo` are NaN (not read yet).
 *
 * `h` is the exported int8 tensor, T rows of `hidden` values scaled by `scale`.
 */
export function hiddenColumns(
  h: ArrayLike<number>,
  T: number,
  hidden: number,
  upTo: number,
  scale = 127,
): number[][] {
  return Array.from({ length: hidden }, (_, unit) =>
    Array.from({ length: T }, (_, t) => (t <= upTo ? h[t * hidden + unit] / scale : NaN)),
  );
}

/** Mean cross-entropy, in nats per character, of the predictions made after characters 0..upTo. */
export function meanLoss(pNext: readonly number[], upTo: number): number {
  const n = Math.min(upTo + 1, pNext.length);
  let sum = 0;
  for (let t = 0; t < n; t++) sum -= Math.log(pNext[t]);
  return n > 0 ? sum / n : NaN;
}

/** The first distance at which the average influence has dropped below `share`, or null. */
export function reach(influence: readonly number[], share: number): number | null {
  const d = influence.findIndex((value) => value < share);
  return d === -1 ? null : d;
}
