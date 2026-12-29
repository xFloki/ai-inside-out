/**
 * Data shapes and pure helpers for the transformer block lesson.
 * The numbers come from lessons/m04_transformer/l04_transformer_block/export.py.
 */
export const LESSON = 'm04_transformer/l04_transformer_block';

export interface StreamSentence {
  id: string;
  text: string;
  /** Tokens as the model sees them; index 0 is the start token. */
  tokens: string[];
  /** (n_layer + 1, T): length of the residual stream after the embeddings and after each block. */
  stream_norm: number[][];
  /** (n_layer, T): length of what the attention sublayer of each block adds. */
  attn_norm: number[][];
  /** (n_layer, T): length of what the MLP of each block adds. */
  mlp_norm: number[][];
  /** (n_layer + 1, T): cosine between the stream at that depth and the final stream. */
  cosine_to_final: number[][];
  /** (T): the token the full model predicts after each position. */
  answer: string[];
  /** (n_layer + 1, T): probability of that answer if the model stopped at that depth. */
  answer_prob: number[][];
  /** (n_layer + 1, T, 3): the three most likely next tokens at that depth. */
  top_tokens: string[][][];
  top_probs: number[][][];
}

export interface StreamFile {
  model: string;
  n_layer: number;
  sentences: StreamSentence[];
}

export interface BlockFile {
  d_model: number;
  n_head: number;
  n_layer: number;
  parameters: { attention: number; mlp: number; layer_norms: number; total: number };
}

/** Parameters of one block of width d_model with a 4x MLP, as in `parameter_breakdown`. */
export function blockParameters(dModel: number): BlockFile['parameters'] {
  const attention = 4 * dModel * dModel + 4 * dModel; // q, k, v and output projection, with biases
  const mlp = 8 * dModel * dModel + 5 * dModel; // d -> 4d -> d, with biases
  const layerNorms = 4 * dModel; // two LayerNorms, a gain and a bias each
  return { attention, mlp, layer_norms: layerNorms, total: attention + mlp + layerNorms };
}

/** The longest vector drawn for a sentence, ignoring the start token (its stream is about 6x longer). */
export function longest(sentence: StreamSentence): number {
  let max = 0;
  for (const table of [sentence.stream_norm, sentence.attn_norm, sentence.mlp_norm]) {
    for (const row of table) for (let t = 1; t < row.length; t++) max = Math.max(max, row[t]);
  }
  return max;
}

/** Thickness in pixels for a vector of that length: square root scale, so small writes stay visible. */
export function thickness(norm: number, max: number, maxPixels: number): number {
  return max > 0 ? maxPixels * Math.sqrt(Math.max(0, norm) / max) : 0;
}

/** Linear interpolation of a per-station series at a fractional depth. */
export function at(series: number[], depth: number): number {
  const d = Math.min(series.length - 1, Math.max(0, depth));
  const lo = Math.floor(d);
  const hi = Math.min(series.length - 1, lo + 1);
  return series[lo] + (series[hi] - series[lo]) * (d - lo);
}

/** One column of a (depth, T) table. */
export function column(table: number[][], token: number): number[] {
  return table.map((row) => row[token]);
}

/** Name of a depth: 0 is the embeddings, k is "after block k". */
export function depthName(depth: number): string {
  return depth === 0 ? 'embeddings only' : `after block ${depth}`;
}

export type Family = 'encoder' | 'decoder' | 'encoder-decoder';

export interface MaskCell {
  /** Whether the row token may read from the column token. */
  open: boolean;
  /** Which sublayer does the reading. */
  via: 'self' | 'cross' | 'none';
}

/**
 * Who can read from whom, for the three families of transformer.
 * Rows and columns are the source tokens followed by the target tokens
 * (encoder and decoder families only have one sequence, passed as `source`).
 */
export function visibility(family: Family, nSource: number, nTarget: number): MaskCell[][] {
  const n = family === 'encoder-decoder' ? nSource + nTarget : nSource;
  const cells: MaskCell[][] = [];
  for (let row = 0; row < n; row++) {
    const line: MaskCell[] = [];
    for (let col = 0; col < n; col++) {
      if (family === 'encoder') line.push({ open: true, via: 'self' });
      else if (family === 'decoder')
        line.push(col <= row ? { open: true, via: 'self' } : { open: false, via: 'none' });
      else if (row < nSource)
        line.push(col < nSource ? { open: true, via: 'self' } : { open: false, via: 'none' });
      else if (col < nSource) line.push({ open: true, via: 'cross' });
      else line.push(col <= row ? { open: true, via: 'self' } : { open: false, via: 'none' });
    }
    cells.push(line);
  }
  return cells;
}
