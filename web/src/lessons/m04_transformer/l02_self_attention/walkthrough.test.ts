import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  buildSteps,
  dotTerms,
  equals,
  fillOrder,
  short,
  STEP_LABELS,
  type StepsFile,
} from './walkthrough';

const url = new URL(
  '../../../../public/data/m04_transformer/l02_self_attention/steps.json',
  import.meta.url,
);
const file = unwrapData<StepsFile>(JSON.parse(readFileSync(url, 'utf8'))).data;

describe('equals', () => {
  it('says when a printed number was rounded', () => {
    expect(equals(1.5)).toBe('=');
    expect(equals(-0.88)).toBe('=');
    expect(equals(1 / Math.SQRT2)).toBe('≈');
  });
});

describe('short', () => {
  it('keeps small numbers small', () => {
    expect(short(1)).toBe('1');
    expect(short(-0.5)).toBe('−0.5');
    expect(short(1.9445)).toBe('1.94');
    expect(short(null)).toBe('−∞');
    expect(short(-0.001)).toBe('0.00');
    expect(short(0.004)).toBe('0.00');
    expect(short(0)).toBe('0');
  });
});

describe('dotTerms', () => {
  it('writes a dot product term by term', () => {
    expect(dotTerms([-1, -1.5], [-0.5, -1.5])).toBe('(−1)×(−0.5) + (−1.5)×(−1.5)');
  });
});

describe('buildSteps', () => {
  const steps = buildSteps(file, 0, true);

  it('has one step per label', () => {
    expect(steps.map((s) => s.label)).toEqual(STEP_LABELS);
  });

  it('every result matrix has an explanation and a highlight for every cell', () => {
    for (const head of [0, 1]) {
      for (const causal of [true, false]) {
        for (const step of buildSteps(file, head, causal)) {
          for (const cell of fillOrder(step)) {
            expect(step.explain(cell.id, cell.i, cell.j).length).toBeGreaterThan(10);
            expect(step.highlight(cell.id, cell.i, cell.j)).toBeTypeOf('object');
          }
        }
      }
    }
  });

  it('explains the score the Python test computes by hand', () => {
    // q("the") = [-1, -1.5], k("the") = [-0.5, -1.5]: 2.75 / sqrt(2) = 1.94
    expect(steps[2].explain('scores', 0, 0)).toContain('(−1)×(−0.5) + (−1.5)×(−1.5)) ÷ √2 ≈ 1.94');
  });

  it('the terms of every product add up to the exported result', () => {
    const run = file.causal;
    const head = run.heads[0];
    for (let i = 0; i < 4; i++) {
      for (let j = 0; j < 2; j++) {
        const blended = head.weights[i].reduce((acc, w, n) => acc + w * head.v[n][j], 0);
        expect(blended).toBeCloseTo(head.output[i][j], 4);
      }
      for (let j = 0; j < 4; j++) {
        const mixed = run.concat[i].reduce((acc, c, n) => acc + c * file.w_o[n][j], 0);
        expect(mixed).toBeCloseTo(run.output[i][j], 4);
      }
    }
  });

  it('masks only the future, and only when the mask is on', () => {
    const masked = steps[3].parts[0];
    const open = buildSteps(file, 0, false)[3].parts[0];
    if ('op' in masked || 'op' in open) throw new Error('expected matrices');
    expect(masked.values[0][1]).toBeNull();
    expect(masked.values[1][0]).not.toBeNull();
    expect(open.values[0][1]).not.toBeNull();
  });

  it('prints blend weights finely enough that the terms add up to the result', () => {
    // The example of the page: "cat" takes home 0.107×(−1) + 0.893×2.5 ≈ 2.13.
    const line = steps[5].explain('out', 1, 1);
    expect(line).toContain('0.107×(−1) + 0.893×2.5');
    expect(line).toContain('≈ 2.13');
  });
});
