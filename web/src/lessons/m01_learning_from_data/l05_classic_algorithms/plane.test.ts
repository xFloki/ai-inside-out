import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { LEVELS, halfLine, shadePaths, shareAlong } from './plane';

const flowers = JSON.parse(
  readFileSync('public/data/m01_learning_from_data/l05_classic_algorithms/flowers.json', 'utf8'),
).data;

describe('shadePaths', () => {
  it('joins equal neighbors of a row and keeps rows apart', () => {
    const paths = shadePaths([0, 0, 100, 100], 2, 10);
    expect(paths[0]).toBe('M0.00 0.00h10.00v5.00h-10.00z');
    expect(paths[LEVELS]).toBe('M0.00 5.00h10.00v5.00h-10.00z');
  });
});

describe('halfLine', () => {
  it('draws one edge between a cell above one half and a cell below it', () => {
    expect(halfLine([10, 90, 10, 90], 2, 10)).toBe('M5.00 0.00v5.00M5.00 5.00v5.00');
    expect(halfLine([50, 50, 50, 50], 2, 10)).toBe('');
  });
});

describe('shareAlong', () => {
  it('agrees with the principal direction that Python found', () => {
    const { x, y, angle, variance } = flowers;
    const best = variance[0] / (variance[0] + variance[1]);
    expect(shareAlong(x, y, angle)).toBeCloseTo(best, 3);
    expect(shareAlong(x, y, angle + 20)).toBeLessThan(best);
    expect(shareAlong(x, y, angle + 90)).toBeCloseTo(1 - best, 3);
  });
});
