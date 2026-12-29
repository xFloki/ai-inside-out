/**
 * The browser samplers against Python. `reference.json` is written by
 * lessons/m04_transformer/l06_generation/export.py: real logits from the model, and
 * the distribution each setting must turn them into.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  DEFAULT_SAMPLING,
  applyRepetitionPenalty,
  applyTemperature,
  entropyBits,
  nextTokenProbs,
  ranked,
  samplingStages,
  softmax,
  topKFilter,
  topPFilter,
  type SamplingConfig,
} from './sampling';

const LESSON = 'm04_transformer/l06_generation';
const dataRoot =
  process.env.AIO_DATA_DIR ?? resolve(import.meta.dirname, '../../../../public/data');

interface Reference {
  prompt: string;
  ids: number[];
  logits: number[];
  cases: { name: string; config: SamplingConfig; probs: number[] }[];
}
const reference: Reference = JSON.parse(
  readFileSync(resolve(dataRoot, LESSON, 'reference.json'), 'utf8'),
).data;

const maxAbsDiff = (a: ArrayLike<number>, b: ArrayLike<number>): number => {
  let worst = 0;
  for (let i = 0; i < a.length; i++) worst = Math.max(worst, Math.abs(a[i] - b[i]));
  return worst;
};
const count = (probs: ArrayLike<number>): number => Array.from(probs).filter((p) => p > 0).length;

// Four tokens with probabilities 0.5, 0.3, 0.15, 0.05: the same toy example as the Python tests.
const PROBS = [0.5, 0.3, 0.15, 0.05];
const LOGITS = Float64Array.from(PROBS.map(Math.log));

describe('each sampler on a distribution you can follow by hand', () => {
  it('temperature reshapes but never reorders', () => {
    const cold = softmax(applyTemperature(LOGITS, 0.5));
    const hot = softmax(applyTemperature(LOGITS, 2));
    expect(cold[0]).toBeCloseTo(0.25 / 0.365, 10);
    expect(cold[0]).toBeGreaterThan(PROBS[0]);
    expect(hot[0]).toBeLessThan(PROBS[0]);
    expect(ranked(cold)).toEqual([0, 1, 2, 3]);
    expect(ranked(hot)).toEqual([0, 1, 2, 3]);
    expect(entropyBits(cold)).toBeLessThan(entropyBits(PROBS));
    expect(entropyBits(hot)).toBeGreaterThan(entropyBits(PROBS));
  });

  it('top-k keeps exactly k tokens', () => {
    const probs = softmax(topKFilter(LOGITS, 2));
    expect(Array.from(probs)).toEqual([0.625, 0.375, 0, 0].map((p) => expect.closeTo(p, 10)));
    expect(topKFilter(LOGITS, 0)).toBe(LOGITS);
  });

  it('top-p keeps the smallest set that reaches p', () => {
    expect(count(softmax(topPFilter(LOGITS, 0.4)))).toBe(1);
    expect(count(softmax(topPFilter(LOGITS, 0.7)))).toBe(2);
    expect(count(softmax(topPFilter(LOGITS, 0.9)))).toBe(3);
    expect(topPFilter(LOGITS, 1)).toBe(LOGITS);
  });

  it('repetition penalty lowers seen tokens whatever their sign', () => {
    const out = applyRepetitionPenalty(Float64Array.from([2, -1, 0.5, 0]), [0, 1, 1], 2);
    expect(Array.from(out)).toEqual([1, -2, 0.5, 0]);
  });

  it('temperature 0 is greedy', () => {
    const probs = nextTokenProbs(LOGITS, [], { ...DEFAULT_SAMPLING, temperature: 0 });
    expect(Array.from(probs)).toEqual([1, 0, 0, 0]);
  });
});

describe('the whole pipeline on real logits', () => {
  it('has reference cases to check', () => {
    expect(reference.logits.length).toBe(65);
    expect(reference.cases.map((c) => c.name)).toContain('combined');
  });

  it.each(reference.cases)('matches Python for "$name"', ({ config, probs }) => {
    const ours = nextTokenProbs(reference.logits, reference.ids, config);
    expect(maxAbsDiff(ours, probs)).toBeLessThan(1e-6);
    expect(count(ours)).toBe(count(probs));
  });

  it('keeps every stage, and the stages only ever remove candidates', () => {
    const config: SamplingConfig = { ...DEFAULT_SAMPLING, temperature: 0.8, top_k: 20, top_p: 0.9 };
    const stages = samplingStages(reference.logits, reference.ids, config);
    expect(maxAbsDiff(stages.model, softmax(reference.logits))).toBe(0);
    expect(count(stages.temperature)).toBe(65);
    expect(count(stages.top_k)).toBe(20);
    expect(count(stages.final)).toBeLessThanOrEqual(20);
    for (const stage of Object.values(stages)) {
      expect(Array.from(stage as Float64Array).reduce((a, b) => a + b, 0)).toBeCloseTo(1, 10);
    }
  });
});
