import { describe, expect, it } from 'vitest';
import { powerLaw, runsAt, sci, type ScalingRun } from './scaling';

describe('sci', () => {
  it('writes budgets the way the page does', () => {
    expect(sci(3e11)).toBe('3 × 10¹¹');
    expect(sci(1e12)).toBe('10¹²');
    expect(sci(1e13)).toBe('10¹³');
  });
});

describe('powerLaw', () => {
  it('is k times x to the exponent', () => {
    expect(powerLaw({ k: 2, exponent: 0.5 }, 16)).toBeCloseTo(8);
  });
});

describe('runsAt', () => {
  it('keeps one budget and sorts by size', () => {
    const run = (params: number, budget: number) => ({ params, budget }) as ScalingRun;
    const runs = [run(30, 1), run(10, 1), run(20, 2)];
    expect(runsAt(runs, 1).map((r) => r.params)).toEqual([10, 30]);
  });
});

describe('leakGain', () => {
  it('is what the leaked half gained over the clean run, in points', async () => {
    const { leakGain } = await import('./scaling');
    type Run = Parameters<typeof leakGain>[0];
    const leaked = { leaked_score: 0.9 } as Run;
    const clean = { leaked_score: 0.55 } as Run;
    expect(leakGain(leaked, clean)).toBeCloseTo(35);
  });
});
