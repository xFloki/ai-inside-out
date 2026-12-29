/**
 * The browser model against Python. `reference.json` is written by
 * lessons/m04_transformer/l05_build_a_gpt/export.py from the NumPy forward pass;
 * the TypeScript port must reproduce it from the same int8 weights.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  dequantize,
  generateTo,
  GPT,
  pick,
  probsFromLogits,
  uniformAt,
  type GPTConfig,
  type WeightsManifest,
} from './gpt';

const LESSON = 'm04_transformer/l05_build_a_gpt';
const dataRoot =
  process.env.AIO_DATA_DIR ?? resolve(import.meta.dirname, '../../../../public/data');
const folder = resolve(dataRoot, LESSON);
const readJson = <T>(file: string): T => JSON.parse(readFileSync(resolve(folder, file), 'utf8'));

interface Reference {
  prompt: string;
  checkpoints: {
    name: string;
    logits_last: number[];
    attention_last: number[][][]; // (layer, head, position)
    readout_top: number[];
    readout_top_prob: number[];
    greedy: string;
  }[];
}

const model = readJson<{ data: { config: GPTConfig; vocab: string[] } }>('model.json').data;
const reference = readJson<{ data: Reference }>('reference.json').data;

function load(name: string): GPT {
  const manifest = readJson<WeightsManifest>(`${name}.tensors.json`);
  const bin = readFileSync(resolve(folder, manifest.file));
  const bytes = new Int8Array(bin.buffer, bin.byteOffset, bin.byteLength);
  return new GPT(model.config, model.vocab, dequantize(manifest, bytes));
}

const maxAbsDiff = (a: ArrayLike<number>, b: ArrayLike<number>): number => {
  let worst = 0;
  for (let i = 0; i < a.length; i++) worst = Math.max(worst, Math.abs(a[i] - b[i]));
  return worst;
};

describe.each(reference.checkpoints)('checkpoint $name', (expected) => {
  const gpt = load(expected.name);
  const ids = gpt.encode(reference.prompt);
  gpt.setTokens(ids);
  const last = ids.length - 1;

  it('encodes and decodes the prompt', () => {
    expect(ids.length).toBe(reference.prompt.length);
    expect(gpt.decode(ids)).toBe(reference.prompt);
  });

  it('computes the same logits as NumPy', () => {
    expect(gpt.logits(last).length).toBe(model.config.vocab_size);
    expect(maxAbsDiff(gpt.logits(last), expected.logits_last)).toBeLessThan(1e-3);
  });

  it('computes the same attention weights in every head', () => {
    for (let layer = 0; layer < model.config.n_layer; layer++) {
      for (let head = 0; head < model.config.n_head; head++) {
        const row = gpt.attention(layer, head, last);
        expect(row.length).toBe(ids.length);
        expect(maxAbsDiff(row, expected.attention_last[layer][head])).toBeLessThan(1e-4);
        expect(row.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 5);
      }
    }
  });

  it('reads the same early predictions out of the residual stream', () => {
    expect(gpt.nStops).toBe(expected.readout_top.length);
    for (let stop = 0; stop < gpt.nStops; stop++) {
      const probs = gpt.readout(stop, last);
      expect(probs[expected.readout_top[stop]]).toBeCloseTo(expected.readout_top_prob[stop], 3);
    }
  });

  it('writes the same greedy continuation, one cached step at a time', () => {
    let text = '';
    for (let i = 0; i < expected.greedy.length; i++) {
      const logits = gpt.logits();
      let best = 0;
      for (let v = 1; v < logits.length; v++) if (logits[v] > logits[best]) best = v;
      text += gpt.vocab[best];
      gpt.append(best);
    }
    expect(text).toBe(expected.greedy);
  });
});

describe('the cache', () => {
  const name = reference.checkpoints[reference.checkpoints.length - 1].name;

  it('gives the same result incrementally as from scratch', () => {
    const a = load(name);
    const b = load(name);
    const ids = a.encode(reference.prompt);
    a.setTokens(ids);
    b.setTokens(ids.slice(0, 10));
    b.setTokens(ids); // extends the cached prefix
    expect(maxAbsDiff(a.logits(), b.logits())).toBe(0);
    b.setTokens([...ids.slice(0, 5), ...ids.slice(9)]); // diverges after 5 tokens
    a.reset();
    a.setTokens([...ids.slice(0, 5), ...ids.slice(9)]);
    expect(maxAbsDiff(a.logits(), b.logits())).toBe(0);
  });

  it('never lets a position see the future', () => {
    const gpt = load(name);
    const ids = gpt.encode(reference.prompt);
    gpt.setTokens(ids);
    const before = Float32Array.from(gpt.logits(10));
    const residual = Float32Array.from(gpt.residual(gpt.nStops - 1, 10));
    gpt.truncate(11);
    gpt.append(ids[0]);
    expect(maxAbsDiff(before, gpt.logits(10))).toBe(0);
    expect(maxAbsDiff(residual, gpt.residual(gpt.nStops - 1, 10))).toBe(0);
  });

  it('refuses to run past the context length and can slide', () => {
    const gpt = load(name);
    const T = model.config.block_size;
    for (let i = 0; i < T; i++) gpt.append(i % model.config.vocab_size);
    expect(gpt.isFull).toBe(true);
    expect(() => gpt.append(0)).toThrow(/context is full/);
    gpt.slide();
    expect(gpt.length).toBe(T / 2);
    expect(gpt.tokens[0]).toBe((T / 2) % model.config.vocab_size);
  });
});

describe('deterministic generation', () => {
  const name = reference.checkpoints[reference.checkpoints.length - 1].name;
  const choose =
    (seed: number, temperature: number) =>
    (logits: Float32Array, i: number): number =>
      pick(probsFromLogits(logits, temperature), uniformAt(seed, i));

  it('uniformAt is a pure function of seed and index, spread over [0, 1)', () => {
    const us = Array.from({ length: 2000 }, (_, i) => uniformAt(3, i));
    expect(uniformAt(3, 17)).toBe(us[17]);
    expect(uniformAt(4, 17)).not.toBe(us[17]);
    expect(Math.min(...us)).toBeGreaterThanOrEqual(0);
    expect(Math.max(...us)).toBeLessThan(1);
    expect(us.reduce((a, b) => a + b, 0) / us.length).toBeCloseTo(0.5, 1);
  });

  it('pick follows the cumulative distribution and never returns a zero-probability token', () => {
    const probs = [0.5, 0, 0.3, 0.2];
    expect(pick(probs, 0)).toBe(0);
    expect(pick(probs, 0.49)).toBe(0);
    expect(pick(probs, 0.5)).toBe(2);
    expect(pick(probs, 0.79)).toBe(2);
    expect(pick(probs, 0.999999)).toBe(3);
    expect(Array.from(probsFromLogits([1, 3, 2], 0))).toEqual([0, 1, 0]);
  });

  it('gives the same text whatever order the lengths are asked in', () => {
    const direct = load(name);
    const wandering = load(name);
    const prompt = direct.encode('ROMEO:\n');
    generateTo(direct, prompt, 60, choose(1, 0.8));
    generateTo(wandering, prompt, 25, choose(1, 0.8));
    generateTo(wandering, prompt, 5, choose(1, 0.8));
    generateTo(wandering, prompt, 40, choose(2, 0.8)); // another seed in between
    generateTo(wandering, prompt, 60, choose(1, 0.8));
    expect(wandering.decode(wandering.tokens)).toBe(direct.decode(direct.tokens));
    expect(direct.length).toBe(prompt.length + 60);
    expect(maxAbsDiff(direct.logits(), wandering.logits())).toBe(0);
  });

  it('stops when the context is full', () => {
    const gpt = load(name);
    const prompt = gpt.encode('KING:\n');
    const made = generateTo(gpt, prompt, 500, choose(0, 1));
    expect(made).toBe(model.config.block_size - prompt.length);
    expect(gpt.isFull).toBe(true);
  });
});
