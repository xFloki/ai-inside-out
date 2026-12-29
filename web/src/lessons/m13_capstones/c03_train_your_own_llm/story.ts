/**
 * The story model in the browser: a port of tokenizer.py and inference.py, tested against numbers
 * exported from Python. It reads the trained int8 weights and writes one token at a time, keeping
 * the keys and values of the tokens already read (a KV cache).
 */
import { loadTensors } from '@core/data';

export const LESSON = 'm13_capstones/c03_train_your_own_llm';

export interface ModelInfo {
  config: {
    vocab_size: number;
    block_size: number;
    n_layer: number;
    n_head: number;
    d_model: number;
  };
  checkpoints: number[];
  alphabet: string;
  merges: [string, string][];
  reference: { prompt: string; ids: number[]; logits: number[]; greedy: string };
}

// ── Tokenizer ────────────────────────────────────────────────────────────────

const WORD = / ?[A-Za-z]+| ?[0-9]+| ?[^\sA-Za-z0-9]+|\s+/g;
export const END = '<|endoftext|>';

export class Tokenizer {
  readonly vocab: string[];
  private rank = new Map<string, number>();
  private id = new Map<string, number>();

  constructor(alphabet: string, merges: [string, string][]) {
    this.vocab = [END, ...alphabet, ...merges.map(([a, b]) => a + b)];
    merges.forEach(([a, b], i) => this.rank.set(`${a}\u0000${b}`, i));
    this.vocab.forEach((token, i) => {
      if (!this.id.has(token)) this.id.set(token, i);
    });
  }

  /** Apply the learned merges to one word, earliest first. */
  private encodeWord(word: string): number[] {
    let symbols = [...word];
    for (;;) {
      let best = Infinity;
      let pair: [string, string] | null = null;
      for (let i = 0; i + 1 < symbols.length; i++) {
        const rank = this.rank.get(`${symbols[i]}\u0000${symbols[i + 1]}`);
        if (rank !== undefined && rank < best) {
          best = rank;
          pair = [symbols[i], symbols[i + 1]];
        }
      }
      if (!pair) break;
      const merged: string[] = [];
      for (let i = 0; i < symbols.length; i++) {
        if (symbols[i] === pair[0] && symbols[i + 1] === pair[1]) {
          merged.push(symbols[i] + symbols[i + 1]);
          i++;
        } else {
          merged.push(symbols[i]);
        }
      }
      symbols = merged;
    }
    // A character that never appeared in the training stories has no token: leave it out.
    return symbols.flatMap((s) => this.id.get(s) ?? []);
  }

  encode(text: string): number[] {
    return (text.match(WORD) ?? []).flatMap((word) => this.encodeWord(word));
  }

  decode(ids: Iterable<number>): string {
    return Array.from(ids, (i) => this.vocab[i]).join('');
  }
}

// ── Model ────────────────────────────────────────────────────────────────────

export type Weights = Record<string, Float32Array>;

/** Whole numbers from -127 to 127 times the scale of their row. */
export function dequantize(ints: ArrayLike<number>, scales: ArrayLike<number>): Float32Array {
  const width = ints.length / scales.length;
  return Float32Array.from({ length: ints.length }, (_, i) => ints[i] * scales[(i / width) | 0]);
}

export async function loadWeights(step: number): Promise<Weights> {
  const name = `step_${String(step).padStart(5, '0')}`;
  const [ints, scales] = await Promise.all([
    loadTensors(LESSON, name),
    loadTensors(LESSON, `${name}_scales`),
  ]);
  return Object.fromEntries(
    Object.keys(ints).map((key) => [key, dequantize(ints[key].data, scales[key].data)]),
  );
}

/** W x + b, with W stored row by row. */
function linear(x: Float32Array, W: Float32Array, b?: Float32Array): Float32Array {
  const rows = W.length / x.length;
  const out = new Float32Array(rows);
  for (let r = 0, w = 0; r < rows; r++) {
    let sum = b ? b[r] : 0;
    for (let c = 0; c < x.length; c++) sum += W[w++] * x[c];
    out[r] = sum;
  }
  return out;
}

function layerNorm(x: Float32Array, scale: Float32Array, shift: Float32Array): Float32Array {
  let mean = 0;
  for (const v of x) mean += v / x.length;
  let variance = 0;
  for (const v of x) variance += (v - mean) ** 2 / x.length;
  const size = Math.sqrt(variance + 1e-5);
  return x.map((v, i) => ((v - mean) / size) * scale[i] + shift[i]);
}

const gelu = (x: number) =>
  0.5 * x * (1 + Math.tanh(Math.sqrt(2 / Math.PI) * (x + 0.044715 * x ** 3)));

export function softmax(x: ArrayLike<number>): Float64Array {
  let max = -Infinity;
  for (let i = 0; i < x.length; i++) max = Math.max(max, x[i]);
  const out = Float64Array.from(x as ArrayLike<number>, (v: number) => Math.exp(v - max));
  let sum = 0;
  for (const v of out) sum += v;
  return out.map((v) => v / sum);
}

/** One text being read and written, token by token. */
export class Session {
  position = 0;
  private keys: Float32Array[][];
  private values: Float32Array[][];

  constructor(
    private weights: Weights,
    private config: ModelInfo['config'],
  ) {
    this.keys = Array.from({ length: config.n_layer }, () => []);
    this.values = Array.from({ length: config.n_layer }, () => []);
  }

  /** Read one token and return the logits of the next one. */
  step(token: number): Float32Array {
    const { d_model: d, n_head: heads, n_layer } = this.config;
    const w = this.weights;
    const size = d / heads;
    let x = new Float32Array(d);
    for (let i = 0; i < d; i++) {
      x[i] = w['wte.weight'][token * d + i] + w['wpe.weight'][this.position * d + i];
    }
    for (let layer = 0; layer < n_layer; layer++) {
      const p = (name: string) => w[`blocks.${layer}.${name}`];
      const qkv = linear(
        layerNorm(x, p('ln1.weight'), p('ln1.bias')),
        p('attn.qkv.weight'),
        p('attn.qkv.bias'),
      );
      const keys = this.keys[layer];
      const values = this.values[layer];
      keys.push(qkv.slice(d, 2 * d));
      values.push(qkv.slice(2 * d));
      const mixed = new Float32Array(d);
      for (let h = 0; h < heads; h++) {
        const scores = keys.map((k) => {
          let dot = 0;
          for (let i = h * size; i < (h + 1) * size; i++) dot += qkv[i] * k[i];
          return dot / Math.sqrt(size);
        });
        softmax(scores).forEach((a, t) => {
          for (let i = h * size; i < (h + 1) * size; i++) mixed[i] += a * values[t][i];
        });
      }
      const heard = linear(mixed, p('attn.proj.weight'), p('attn.proj.bias'));
      x = x.map((v, i) => v + heard[i]);
      const hidden = linear(
        layerNorm(x, p('ln2.weight'), p('ln2.bias')),
        p('fc.weight'),
        p('fc.bias'),
      ).map(gelu);
      const thought = linear(hidden, p('proj.weight'), p('proj.bias'));
      x = x.map((v, i) => v + thought[i]);
    }
    this.position++;
    return linear(layerNorm(x, w['ln_f.weight'], w['ln_f.bias']), w['wte.weight']);
  }
}

// ── Sampling ─────────────────────────────────────────────────────────────────

export interface Choice {
  id: number;
  p: number;
}

/**
 * The tokens the sampler may choose from, most likely first: the smallest group whose
 * probabilities reach `topP`. Temperature 0 leaves only the best one.
 */
export function candidates(logits: Float32Array, temperature: number, topP: number): Choice[] {
  const probs = softmax(temperature === 0 ? logits : logits.map((v) => v / temperature));
  const sorted = Array.from(probs, (p, id) => ({ id, p })).sort((a, b) => b.p - a.p || a.id - b.id);
  if (temperature === 0) return sorted.slice(0, 1);
  let total = 0;
  const cut = sorted.findIndex(({ p }) => (total += p) >= topP);
  return cut < 0 ? sorted : sorted.slice(0, cut + 1);
}

/** Pick one candidate with a random number `u` from 0 to 1. */
export function pick(choices: Choice[], u: number): number {
  let left = u * choices.reduce((sum, c) => sum + c.p, 0);
  for (const { id, p } of choices) {
    left -= p;
    if (left <= 0) return id;
  }
  return choices[choices.length - 1].id;
}
