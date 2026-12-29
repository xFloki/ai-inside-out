import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { dpoMargin, dpoStep, softmax, softplusNeg, trainDpo, type Pair } from './dpo';

// The files the Python export wrote: the browser port must reproduce them.
const DATA = new URL(
  '../../../../public/data/m05_llms/l05_learning_from_feedback/',
  import.meta.url,
);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;

interface Case {
  name: string;
  logits: number[];
  ref_logits: number[];
  pairs: Pair[];
  beta: number;
  lr: number;
  n_steps: number;
  expected: {
    logits: number[];
    probs: number[];
    loss: number;
    kl: number;
    margins: number[];
    first_loss: number;
  };
}

interface Export {
  ref_logits: number[];
  default_pairs: Pair[];
  defaults: { beta: number; lr: number; steps: number };
  trajectory: { probs: number[][]; loss: number[]; kl: number[] };
}

const close = (actual: number[], expected: number[], digits = 10) =>
  actual.forEach((value, i) => expect(value).toBeCloseTo(expected[i], digits));

describe('the browser port of train_dpo', () => {
  const { cases } = read<{ cases: Case[] }>('test_vectors.json');

  it.each(cases.map((c) => [c.name, c] as const))('matches Python: %s', (_name, c) => {
    const history = trainDpo(c.ref_logits, c.pairs, {
      beta: c.beta,
      lr: c.lr,
      steps: c.n_steps,
      logits: c.logits,
    });
    const last = c.n_steps;
    close(history.logits[last], c.expected.logits);
    close(history.probs[last], c.expected.probs);
    close(history.margins[last], c.expected.margins);
    expect(history.loss[last]).toBeCloseTo(c.expected.loss, 10);
    expect(history.kl[last]).toBeCloseTo(c.expected.kl, 10);
    expect(history.loss[0]).toBeCloseTo(c.expected.first_loss, 10);
  });

  it('reproduces the exported default trajectory at every step', () => {
    const data = read<Export>('dpo.json');
    const history = trainDpo(data.ref_logits, data.default_pairs, data.defaults);
    expect(history.probs).toHaveLength(data.trajectory.probs.length);
    history.probs.forEach((probs, step) => close(probs, data.trajectory.probs[step], 5));
    close(history.loss, data.trajectory.loss, 5);
    close(history.kl, data.trajectory.kl, 5);
  });
});

describe('the pieces of the loss', () => {
  it('starts at ln 2 for any β, because the margin is 0', () => {
    for (const beta of [0.1, 1, 5]) {
      const history = trainDpo([1, 0.5, 0], [[0, 1]], { beta, lr: 0.5, steps: 0 });
      expect(history.loss[0]).toBeCloseTo(Math.LN2, 12);
    }
  });

  it('moves only the two logits of the pair', () => {
    const start = [0, 0, 0, 0, 0, 0];
    expect(dpoStep(start, start, [[3, 0]], 1, 0.5)).toEqual([-0.25, 0, 0, 0.25, 0, 0]);
    expect(dpoMargin([-0.25, 0, 0, 0.25, 0, 0], start, [3, 0])).toBeCloseTo(0.5, 12);
  });

  it('keeps the policy at the reference when there are no pairs', () => {
    const history = trainDpo([1, 0, -1], [], { beta: 1, lr: 0.5, steps: 5 });
    expect(history.probs[5]).toEqual(softmax([1, 0, -1]));
    expect(history.loss[5]).toBe(0);
  });

  it('computes −log σ(z) without overflow', () => {
    expect(softplusNeg(0)).toBeCloseTo(Math.LN2, 12);
    expect(softplusNeg(800)).toBeCloseTo(0, 12);
    expect(softplusNeg(-800)).toBeCloseTo(800, 9);
  });
});
