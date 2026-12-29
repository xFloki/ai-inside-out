/**
 * The trained diffusion model of the lesson, running in the browser: a port of
 * lessons/m11_beyond_transformers/l02_text_diffusion/model.py and of `unmask` in diffusion.py.
 * engine.test.ts checks its logits against the ones Python exported.
 */
import type { Tensor } from '@core/data';
import { sampleIndex } from '@core/rng';

export const LENGTH = 44;
export const ALPHABET = ' .abcdefghijklmnopqrstuvwxyz';
export const MASK = ALPHABET.length;
const N_LAYER = 3;
const N_HEAD = 4;

export type Weights = Record<string, Tensor>;

/** '#' stands for a hidden character, and short lines are padded with spaces. */
export function encode(text: string): number[] {
  return Array.from(text.padEnd(LENGTH).slice(0, LENGTH), (ch) =>
    ch === '#' ? MASK : Math.max(0, ALPHABET.indexOf(ch)),
  );
}

export const decode = (ids: readonly number[]): string =>
  ids.map((i) => (i === MASK ? '#' : ALPHABET[i])).join('');

/** rows of x (n, dIn) times a PyTorch linear layer, whose weight is (dOut, dIn). */
function linear(x: Float32Array, w: Weights, name: string): Float32Array {
  const weight = w[`${name}.weight`];
  const bias = w[`${name}.bias`].data;
  const [dOut, dIn] = weight.shape;
  const n = x.length / dIn;
  const out = new Float32Array(n * dOut);
  for (let r = 0; r < n; r++) {
    for (let o = 0; o < dOut; o++) {
      let sum = bias[o];
      for (let i = 0; i < dIn; i++) sum += weight.data[o * dIn + i] * x[r * dIn + i];
      out[r * dOut + o] = sum;
    }
  }
  return out;
}

function layerNorm(x: Float32Array, w: Weights, name: string): Float32Array {
  const scale = w[`${name}.weight`].data;
  const shift = w[`${name}.bias`].data;
  const d = scale.length;
  const out = new Float32Array(x.length);
  for (let start = 0; start < x.length; start += d) {
    let mean = 0;
    for (let i = 0; i < d; i++) mean += x[start + i] / d;
    let variance = 0;
    for (let i = 0; i < d; i++) variance += (x[start + i] - mean) ** 2 / d;
    const inv = 1 / Math.sqrt(variance + 1e-5);
    for (let i = 0; i < d; i++) out[start + i] = (x[start + i] - mean) * inv * scale[i] + shift[i];
  }
  return out;
}

/** Self-attention in which every position sees the whole line. */
function attention(x: Float32Array, w: Weights, block: string, d: number): Float32Array {
  const n = x.length / d;
  const dHead = d / N_HEAD;
  const qkv = linear(x, w, `${block}.qkv`); // (n, 3 * d): queries, keys, values
  const mixed = new Float32Array(n * d);
  const scores = new Float64Array(n);
  for (let h = 0; h < N_HEAD; h++) {
    const at = (row: number, part: number) => row * 3 * d + part * d + h * dHead;
    for (let q = 0; q < n; q++) {
      let top = -Infinity;
      for (let k = 0; k < n; k++) {
        let s = 0;
        for (let i = 0; i < dHead; i++) s += qkv[at(q, 0) + i] * qkv[at(k, 1) + i];
        scores[k] = s / Math.sqrt(dHead);
        top = Math.max(top, scores[k]);
      }
      let total = 0;
      for (let k = 0; k < n; k++) total += scores[k] = Math.exp(scores[k] - top);
      for (let k = 0; k < n; k++) {
        const share = scores[k] / total;
        for (let i = 0; i < dHead; i++) mixed[q * d + h * dHead + i] += share * qkv[at(k, 2) + i];
      }
    }
  }
  return linear(mixed, w, `${block}.out`);
}

const addInto = (x: Float32Array, y: Float32Array) => x.forEach((v, i) => (x[i] = v + y[i]));

/** Logits (T, vocab), flattened, for one line of ids. */
export function forward(w: Weights, ids: readonly number[]): Float32Array {
  const d = w['embed.weight'].shape[1];
  const x = new Float32Array(ids.length * d);
  ids.forEach((id, t) => {
    for (let i = 0; i < d; i++) {
      x[t * d + i] = w['embed.weight'].data[id * d + i] + w.positions.data[t * d + i];
    }
  });
  for (let l = 0; l < N_LAYER; l++) {
    const block = `blocks.${l}`;
    addInto(x, attention(layerNorm(x, w, `${block}.norm1`), w, block, d));
    const wide = linear(layerNorm(x, w, `${block}.norm2`), w, `${block}.up`);
    addInto(x, linear(wide.map((v) => Math.max(v, 0)) as Float32Array, w, `${block}.down`));
  }
  return linear(layerNorm(x, w, 'norm'), w, 'unembed');
}

/** One round: guess every hidden character, then write only the surest guesses. */
export function unmaskRound(
  w: Weights,
  canvas: readonly number[],
  nWrite: number,
  rng: () => number,
): number[] {
  const logits = forward(w, canvas);
  const vocab = MASK + 1;
  const guesses = canvas.flatMap((id, t) => {
    if (id !== MASK) return [];
    const row = logits.subarray(t * vocab, t * vocab + MASK); // the mask is never an answer
    const top = Math.max(...row);
    const weights = Array.from(row, (v) => Math.exp(v - top));
    const guess = sampleIndex(rng, weights);
    return [{ t, guess, sure: weights[guess] / weights.reduce((a, b) => a + b, 0) }];
  });
  const next = [...canvas];
  guesses
    .sort((a, b) => b.sure - a.sure)
    .slice(0, nWrite)
    .forEach(({ t, guess }) => (next[t] = guess));
  return next;
}
