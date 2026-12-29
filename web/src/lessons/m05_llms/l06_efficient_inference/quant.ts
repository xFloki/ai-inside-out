/**
 * The quantizer of lessons/m05_llms/l06_efficient_inference/quantize.py, ported so the page can
 * quantize real weights live, and the types of that lesson's exports. quant.test.ts checks the
 * port against codes computed in Python (check.json).
 */

export const LESSON = 'm05_llms/l06_efficient_inference';

/** Weights per block in the "block" and "mixed" schemes. */
export const BLOCK = 32;

export type Scheme = 'tensor' | 'row' | 'block' | 'mixed';

/** One setting of the whole model (drift.json). */
export interface Setting {
  bits: number;
  size_mb: number;
  bits_per_weight: number;
  perplexity: number;
  kl_bits: number;
  top1_agreement: number;
}

export interface Drift {
  model: string;
  n_parameters: number;
  n_eval_tokens: number;
  bits: number[];
  original: Omit<Setting, 'bits' | 'bits_per_weight'>;
  settings: Record<Scheme, Setting[]>;
  prompts: {
    id: string;
    text: string;
    top_tokens: string[];
    original: { probs: number[]; continuation: string };
    quantized: Record<
      Scheme,
      { probs: number[]; top_token: string; top_prob: number; continuation: string }[]
    >;
  }[];
}

/** matrices.json */
export interface Matrices {
  bits: number[];
  embedding_bits: number;
  matrices: {
    key: string;
    label: string;
    is_embedding: boolean;
    shape: [number, number];
    max_abs: number;
  }[];
}

/** NumPy rounds halves to the even neighbor; Math.round rounds them up. */
function roundHalfEven(x: number): number {
  const r = Math.round(x);
  return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
}

/** The largest code: 127 for 8 bits, 7 for 4 bits, 1 for 2 bits. */
export const qMax = (bits: number) => 2 ** (bits - 1) - 1;

/** Distance between two levels, for weights whose largest size is `maxAbs`. */
export const scaleFor = (maxAbs: number, bits: number) => (maxAbs === 0 ? 1 : maxAbs / qMax(bits));

export function maxAbs(w: ArrayLike<number>): number {
  let m = 0;
  for (let i = 0; i < w.length; i++) m = Math.max(m, Math.abs(w[i]));
  return m;
}

/** The nearest level of each weight, as an integer code. */
export function quantize(w: ArrayLike<number>, bits: number, scale: number): number[] {
  const q = qMax(bits);
  return Array.from(w, (v) => Math.min(q, Math.max(-q, roundHalfEven(v / scale))));
}

/** Bits a matrix really gets: "mixed" keeps the embedding tables at 8 bits. */
export function effectiveBits(
  bits: number,
  scheme: Scheme,
  isEmbedding: boolean,
  embeddingBits: number,
): number {
  return scheme === 'mixed' && isEmbedding ? Math.max(bits, embeddingBits) : bits;
}

export interface Grid {
  /** First weight this scale applies to, and one past the last. */
  from: number;
  to: number;
  scale: number;
  bits: number;
}

/** The scales that apply to the first `n` weights of a row, and the weights after the round trip. */
export function roundTrip(
  row: ArrayLike<number>,
  n: number,
  bits: number,
  scheme: Scheme,
  tensorMaxAbs: number,
): { restored: number[]; grids: Grid[] } {
  const all = Array.from(row);
  const grids: Grid[] = [];
  if (scheme === 'tensor' || scheme === 'row') {
    const m = scheme === 'tensor' ? tensorMaxAbs : maxAbs(all);
    grids.push({ from: 0, to: n, scale: scaleFor(m, bits), bits });
  } else {
    for (let from = 0; from < n; from += BLOCK) {
      const block = all.slice(from, from + BLOCK);
      grids.push({
        from,
        to: Math.min(n, from + BLOCK),
        scale: scaleFor(maxAbs(block), bits),
        bits,
      });
    }
  }
  const restored = grids.flatMap((g) =>
    quantize(all.slice(g.from, g.to), g.bits, g.scale).map((c) => c * g.scale),
  );
  return { restored, grids };
}

/** The levels of one grid that fall inside [-range, range]. */
export function levelsWithin(grid: Grid, range: number): number[] {
  const reach = Math.min(qMax(grid.bits), Math.floor(range / grid.scale + 1e-9));
  return Array.from({ length: 2 * reach + 1 }, (_, i) => (i - reach) * grid.scale);
}
