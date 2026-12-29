/**
 * The course's character-level GPT, running in the browser.
 *
 * This is a line-by-line port of `lessons/m04_transformer/l05_build_a_gpt/inference.py`
 * (the NumPy forward pass), and `gpt.test.ts` checks it against numbers exported from
 * Python. Nothing here is a simulation: it multiplies the trained weights.
 *
 * Two differences from the Python file, both about speed, neither about the result:
 *
 * 1. It is incremental. Because of the causal mask, appending a token never changes
 *    what earlier positions computed, so `append()` computes one new position and
 *    reuses the stored keys and values of the earlier ones (the "KV cache").
 * 2. It keeps every intermediate value in preallocated typed arrays, so a piece can
 *    read any activation of any position without running the model again.
 *
 * Owned by block B04. Lessons of this module import it as
 * `@lessons/m04_transformer/_shared/gpt`.
 */

import { loadData, loadTensors } from '@core/data';
import { createRng } from '@core/rng';

export interface GPTConfig {
  vocab_size: number;
  block_size: number;
  n_layer: number;
  n_head: number;
  d_model: number;
}

/** Manifest written by `lessons/common/export.py` (`aio-tensors/1`) for int8 weights. */
export interface WeightsManifest {
  meta: { format: string; step?: number; scales: Record<string, number> };
  file: string;
  byteLength: number;
  tensors: Record<string, { dtype: string; shape: number[]; offset: number; byteLength: number }>;
}

export type Weights = Record<string, Float32Array>;

/** int8 values times one scale give back the float weights. */
function scaled(ints: ArrayLike<number>, scale: number): Float32Array {
  const s = Math.fround(scale);
  const out = new Float32Array(ints.length);
  for (let i = 0; i < out.length; i++) out[i] = ints[i] * s;
  return out;
}

/** Turns an exported weights file (manifest + raw bytes) into float arrays. */
export function dequantize(manifest: WeightsManifest, bytes: Int8Array): Weights {
  const weights: Weights = {};
  for (const [name, entry] of Object.entries(manifest.tensors)) {
    if (entry.dtype !== 'int8')
      throw new Error(`${name}: expected int8 weights, got ${entry.dtype}`);
    const ints = bytes.subarray(entry.offset, entry.offset + entry.byteLength);
    weights[name] = scaled(ints, manifest.meta.scales[name]);
  }
  return weights;
}

/**
 * Fetches one set of exported weights, e.g. loadWeights('m04_transformer/l05_build_a_gpt', 'step_08000').
 * About 0.8 MB per checkpoint.
 */
export async function loadWeights(lessonId: string, name: string): Promise<Weights> {
  const [manifest, tensors] = await Promise.all([
    loadData<WeightsManifest>(lessonId, `${name}.tensors.json`),
    loadTensors(lessonId, name),
  ]);
  const weights: Weights = {};
  for (const [key, tensor] of Object.entries(tensors)) {
    weights[key] = scaled(tensor.data, manifest.meta.scales[key]);
  }
  return weights;
}

/** y = W x + b, with W stored row-major as (out, in), the way PyTorch stores a Linear layer. */
function linear(
  x: Float32Array,
  weight: Float32Array,
  bias: Float32Array | null,
  out: Float32Array,
  outOffset = 0,
): void {
  const nIn = x.length;
  const nOut = weight.length / nIn;
  for (let o = 0; o < nOut; o++) {
    let sum = bias ? bias[o] : 0;
    const row = o * nIn;
    for (let i = 0; i < nIn; i++) sum += weight[row + i] * x[i];
    out[outOffset + o] = sum;
  }
}

/** Mean 0 and variance 1 across the vector, then a learned scale and shift. */
function layerNorm(
  x: Float32Array,
  weight: Float32Array,
  bias: Float32Array,
  out: Float32Array,
): void {
  const n = x.length;
  let mean = 0;
  for (let i = 0; i < n; i++) mean += x[i];
  mean /= n;
  let variance = 0;
  for (let i = 0; i < n; i++) variance += (x[i] - mean) * (x[i] - mean);
  variance /= n;
  const inv = 1 / Math.sqrt(variance + 1e-5);
  for (let i = 0; i < n; i++) out[i] = (x[i] - mean) * inv * weight[i] + bias[i];
}

const GELU_C = Math.sqrt(2 / Math.PI);
const gelu = (x: number): number => 0.5 * x * (1 + Math.tanh(GELU_C * (x + 0.044715 * x * x * x)));

/** In-place softmax over out[0..n). */
function softmaxInto(scores: ArrayLike<number>, n: number, out: Float32Array, outOffset = 0): void {
  let max = -Infinity;
  for (let i = 0; i < n; i++) if (scores[i] > max) max = scores[i];
  let total = 0;
  for (let i = 0; i < n; i++) {
    const e = Math.exp(scores[i] - max);
    out[outOffset + i] = e;
    total += e;
  }
  for (let i = 0; i < n; i++) out[outOffset + i] /= total;
}

export class GPT {
  readonly config: GPTConfig;
  readonly vocab: readonly string[];
  readonly weights: Weights;
  /** Places where the residual stream can be read: the embedding, then after each attention and each MLP. */
  readonly nStops: number;

  /** Token ids currently in the context, oldest first. */
  tokens: number[] = [];

  private readonly charToId: Map<string, number>;
  // Everything the model computed, for every position seen so far.
  private readonly resid: Float32Array; // (nStops, T, C)
  private readonly keys: Float32Array; // (n_layer, T, C)
  private readonly values: Float32Array; // (n_layer, T, C)
  private readonly attn: Float32Array; // (n_layer, n_head, T, T), row t uses columns 0..t
  private readonly hidden: Float32Array; // (n_layer, T, 4C), MLP activations after GELU
  private readonly logitsAll: Float32Array; // (T, V)
  // Scratch vectors reused by every call.
  private readonly x: Float32Array;
  private readonly normed: Float32Array;
  private readonly q: Float32Array;
  private readonly mixed: Float32Array;
  private readonly delta: Float32Array;
  private readonly scores: Float32Array;

  constructor(config: GPTConfig, vocab: readonly string[], weights: Weights) {
    this.config = config;
    this.vocab = vocab;
    this.weights = weights;
    this.charToId = new Map(vocab.map((ch, i) => [ch, i]));
    const { block_size: T, d_model: C, n_layer: L, n_head: H, vocab_size: V } = config;
    this.nStops = 1 + 2 * L;
    this.resid = new Float32Array(this.nStops * T * C);
    this.keys = new Float32Array(L * T * C);
    this.values = new Float32Array(L * T * C);
    this.attn = new Float32Array(L * H * T * T);
    this.hidden = new Float32Array(L * T * 4 * C);
    this.logitsAll = new Float32Array(T * V);
    this.x = new Float32Array(C);
    this.normed = new Float32Array(C);
    this.q = new Float32Array(C);
    this.mixed = new Float32Array(C);
    this.delta = new Float32Array(C);
    this.scores = new Float32Array(T);
  }

  // ------------------------------------------------------------------ text <-> ids

  /** Characters the model has never seen are dropped. */
  encode(text: string): number[] {
    const ids: number[] = [];
    for (const ch of text) {
      const id = this.charToId.get(ch);
      if (id !== undefined) ids.push(id);
    }
    return ids;
  }

  decode(ids: ArrayLike<number>): string {
    let text = '';
    for (let i = 0; i < ids.length; i++) text += this.vocab[ids[i]];
    return text;
  }

  // --------------------------------------------------------------------- running

  get length(): number {
    return this.tokens.length;
  }

  get isFull(): boolean {
    return this.tokens.length >= this.config.block_size;
  }

  reset(): void {
    this.tokens = [];
  }

  /** Forget everything from position `length` on (earlier positions stay valid). */
  truncate(length: number): void {
    this.tokens.length = Math.max(0, Math.min(length, this.tokens.length));
  }

  /** Replace the context with `ids` (cropped to the last block_size), reusing any shared prefix. */
  setTokens(ids: readonly number[]): void {
    const wanted = ids.slice(-this.config.block_size);
    let shared = 0;
    while (
      shared < wanted.length &&
      shared < this.tokens.length &&
      wanted[shared] === this.tokens[shared]
    )
      shared++;
    this.truncate(shared);
    for (let i = shared; i < wanted.length; i++) this.append(wanted[i]);
  }

  /**
   * When the context is full, keep only the most recent `keep` tokens and recompute
   * them from position 0 (their position embeddings change, so nothing can be reused).
   */
  slide(keep = this.config.block_size >> 1): void {
    const recent = this.tokens.slice(-keep);
    this.reset();
    for (const id of recent) this.append(id);
  }

  /**
   * Run the model on one more token. Returns the logits at the new position: one
   * score per vocabulary entry for the token that should come next.
   */
  append(token: number): Float32Array {
    const { block_size: T, d_model: C, n_layer: L, n_head: H, vocab_size: V } = this.config;
    const t = this.tokens.length;
    if (t >= T)
      throw new Error(`The context is full (${T} tokens). Call slide() or reset() first.`);
    if (!(token >= 0 && token < V)) throw new Error(`Token id ${token} is outside the vocabulary.`);
    const w = this.weights;
    const dHead = C / H;
    const { x, normed, q, mixed, delta, scores } = this;

    // x = wte[token] + wpe[t]: what the token is + where it is.
    const wte = w['wte.weight'];
    const wpe = w['wpe.weight'];
    for (let i = 0; i < C; i++) x[i] = wte[token * C + i] + wpe[t * C + i];
    this.resid.set(x, (0 * T + t) * C);

    for (let l = 0; l < L; l++) {
      const h = `blocks.${l}`;

      // --- attention: gather information from positions 0..t
      layerNorm(x, w[`${h}.ln1.weight`], w[`${h}.ln1.bias`], normed);
      linear(normed, w[`${h}.attn.query.weight`], w[`${h}.attn.query.bias`], q);
      const rowBase = (l * T + t) * C;
      linear(normed, w[`${h}.attn.key.weight`], w[`${h}.attn.key.bias`], this.keys, rowBase);
      linear(normed, w[`${h}.attn.value.weight`], w[`${h}.attn.value.bias`], this.values, rowBase);
      for (let head = 0; head < H; head++) {
        const lo = head * dHead;
        for (let s = 0; s <= t; s++) {
          const keyBase = (l * T + s) * C + lo;
          let dot = 0;
          for (let i = 0; i < dHead; i++) dot += q[lo + i] * this.keys[keyBase + i];
          scores[s] = dot / Math.sqrt(dHead);
        }
        const attnBase = ((l * H + head) * T + t) * T;
        softmaxInto(scores, t + 1, this.attn, attnBase); // positions after t never enter: the causal mask
        for (let i = 0; i < dHead; i++) {
          let sum = 0;
          for (let s = 0; s <= t; s++)
            sum += this.attn[attnBase + s] * this.values[(l * T + s) * C + lo + i];
          mixed[lo + i] = sum;
        }
      }
      linear(mixed, w[`${h}.attn.proj.weight`], w[`${h}.attn.proj.bias`], delta);
      for (let i = 0; i < C; i++) x[i] += delta[i]; // attention writes into the residual stream
      this.resid.set(x, ((1 + 2 * l) * T + t) * C);

      // --- MLP: process what was gathered, at this position only
      layerNorm(x, w[`${h}.ln2.weight`], w[`${h}.ln2.bias`], normed);
      const hiddenBase = (l * T + t) * 4 * C;
      linear(normed, w[`${h}.mlp.fc.weight`], w[`${h}.mlp.fc.bias`], this.hidden, hiddenBase);
      const act = this.hidden.subarray(hiddenBase, hiddenBase + 4 * C);
      for (let i = 0; i < act.length; i++) act[i] = gelu(act[i]);
      linear(act, w[`${h}.mlp.proj.weight`], w[`${h}.mlp.proj.bias`], delta);
      for (let i = 0; i < C; i++) x[i] += delta[i]; // so does the MLP
      this.resid.set(x, ((2 + 2 * l) * T + t) * C);
    }

    // Final normalization, then one score per vocabulary entry.
    layerNorm(x, w['ln_f.weight'], w['ln_f.bias'], normed);
    linear(normed, w['lm_head.weight'], null, this.logitsAll, t * V);
    this.tokens.push(token);
    return this.logits(t);
  }

  // ------------------------------------------------------------------ inspecting
  // All of these return views into the model's own memory: read them, do not write.

  private check(t: number): void {
    if (!(t >= 0 && t < this.tokens.length))
      throw new Error(`Position ${t} has not been computed.`);
  }

  /** Logits at position t: scores for the token at t + 1. */
  logits(t = this.tokens.length - 1): Float32Array {
    this.check(t);
    const V = this.config.vocab_size;
    return this.logitsAll.subarray(t * V, (t + 1) * V);
  }

  /** How much position t attends to positions 0..t in one head. Sums to 1. */
  attention(layer: number, head: number, t: number): Float32Array {
    this.check(t);
    const { block_size: T, n_head: H } = this.config;
    const base = ((layer * H + head) * T + t) * T;
    return this.attn.subarray(base, base + t + 1);
  }

  /** The residual stream at position t. Stop 0 is the embedding, 2l + 1 after attention of layer l, 2l + 2 after its MLP. */
  residual(stop: number, t: number): Float32Array {
    this.check(t);
    const { block_size: T, d_model: C } = this.config;
    return this.resid.subarray((stop * T + t) * C, (stop * T + t + 1) * C);
  }

  /** The 4 x d_model activations inside the MLP of one layer, after GELU. */
  mlpHidden(layer: number, t: number): Float32Array {
    this.check(t);
    const { block_size: T, d_model: C } = this.config;
    const base = (layer * T + t) * 4 * C;
    return this.hidden.subarray(base, base + 4 * C);
  }

  /**
   * Early readout (the "logit lens"): the next-token probabilities the model would give
   * if it stopped at `stop` and went straight to the final normalization and lm_head.
   * At the last stop this is the model's real prediction.
   */
  readout(stop: number, t: number): Float32Array {
    const { d_model: C, vocab_size: V } = this.config;
    const w = this.weights;
    const normed = new Float32Array(C);
    const logits = new Float32Array(V);
    layerNorm(this.residual(stop, t), w['ln_f.weight'], w['ln_f.bias'], normed);
    linear(normed, w['lm_head.weight'], null, logits);
    softmaxInto(logits, V, logits);
    return logits;
  }
}

// ------------------------------------------------------------------- choosing a token

/** Next-token probabilities from logits. Temperature 0 puts everything on the top token. */
export function probsFromLogits(logits: ArrayLike<number>, temperature = 1): Float64Array {
  const out = new Float64Array(logits.length);
  let best = 0;
  for (let i = 1; i < logits.length; i++) if (logits[i] > logits[best]) best = i;
  if (temperature <= 0) {
    out[best] = 1;
    return out;
  }
  let total = 0;
  for (let i = 0; i < out.length; i++) {
    out[i] = Math.exp((logits[i] - logits[best]) / temperature);
    total += out[i];
  }
  for (let i = 0; i < out.length; i++) out[i] /= total;
  return out;
}

/** Pick an index given a uniform number u in [0, 1): walk the cumulative distribution until it passes u. */
export function pick(probs: ArrayLike<number>, u: number): number {
  let cumulative = 0;
  let last = 0;
  for (let i = 0; i < probs.length; i++) {
    if (probs[i] <= 0) continue;
    cumulative += probs[i];
    last = i;
    if (u < cumulative) return i;
  }
  return last;
}

/**
 * The uniform number used for the n-th generated token under a seed. A pure function
 * of (seed, n), so a text can be regenerated up to any length, in any order, and a
 * captured frame always shows the same characters.
 */
export function uniformAt(seed: number, n: number): number {
  return createRng((Math.imul(seed + 1, 0x9e3779b1) ^ Math.imul(n + 1, 0x85ebca6b)) >>> 0)();
}

/**
 * Make the model's context `promptIds` followed by `n` generated tokens. `choose` turns
 * the logits for generated token i into a token id; it must be deterministic. Positions
 * the model already computed are reused whenever they still hold the right token, so
 * asking for one more token costs one step and changing a setting recomputes only what changed.
 * Stops early when the context is full. Returns how many tokens were generated.
 */
export function generateTo(
  gpt: GPT,
  promptIds: readonly number[],
  n: number,
  choose: (logits: Float32Array, i: number, context: readonly number[]) => number,
): number {
  const prompt = promptIds.slice(-gpt.config.block_size);
  if (prompt.length === 0) {
    gpt.reset();
    return 0;
  }
  let shared = 0;
  while (shared < prompt.length && shared < gpt.length && gpt.tokens[shared] === prompt[shared])
    shared++;
  if (shared < prompt.length) {
    gpt.truncate(shared);
    for (let i = shared; i < prompt.length; i++) gpt.append(prompt[i]);
  }
  const room = gpt.config.block_size - prompt.length;
  const count = Math.max(0, Math.min(n, room));
  for (let i = 0; i < count; i++) {
    const t = prompt.length + i;
    const next = choose(gpt.logits(t - 1), i, gpt.tokens.slice(0, t));
    if (gpt.length > t && gpt.tokens[t] === next) continue; // already computed
    gpt.truncate(t);
    gpt.append(next);
  }
  gpt.truncate(prompt.length + count);
  return count;
}

/** Human-readable name of a residual-stream stop, e.g. "block 2 · attention". */
export function stopLabel(stop: number): string {
  if (stop === 0) return 'embedding';
  const layer = Math.floor((stop - 1) / 2) + 1;
  return `block ${layer} · ${stop % 2 === 1 ? 'attention' : 'MLP'}`;
}

/** How a character is shown in the interface: whitespace made visible. */
export function showChar(ch: string): string {
  if (ch === '\n') return '↵';
  if (ch === ' ') return '␣';
  return ch;
}
