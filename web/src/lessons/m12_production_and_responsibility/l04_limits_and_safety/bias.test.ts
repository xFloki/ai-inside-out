import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { correlation, leanAfter, type BiasData } from './bias';

const { data }: { data: BiasData } = JSON.parse(
  readFileSync(
    'public/data/m12_production_and_responsibility/l04_limits_and_safety/bias.json',
    'utf8',
  ),
);

describe('bias map', () => {
  it('finds the correlation that Python found', () => {
    const r = correlation(
      data.jobs.map((j) => j.lean),
      data.jobs.map((j) => j.women),
    );
    expect(r).toBeCloseTo(data.correlation, 2);
  });

  it('removes a share of the lean, down to nothing', () => {
    expect(leanAfter(0.3, 0)).toBeCloseTo(0.3);
    expect(leanAfter(0.3, 1)).toBe(0);
    // By hand: 0.15 / sqrt(1 - 0.09 + 0.0225)
    expect(leanAfter(0.3, 0.5)).toBeCloseTo(0.1553, 4);
  });

  it('counts 500 words of each side', () => {
    for (const h of [data.leftover.before, data.leftover.after]) {
      expect(h.she.reduce((a, b) => a + b)).toBe(500);
      expect(h.he.reduce((a, b) => a + b)).toBe(500);
    }
  });
});
