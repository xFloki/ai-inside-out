import { expect, it } from 'vitest';
import { shade } from './view';

it('draws rings where the loss crosses a level', () => {
  const cols = 21;
  const bowl = Array.from({ length: cols * cols }, (_, i) => {
    const x = (i % cols) - 10;
    const y = Math.floor(i / cols) - 10;
    return x * x + y * y;
  });
  const { shares, rings } = shade(bowl, cols, cols);
  expect(shares[10 * cols + 10]).toBe(0);
  expect(Math.max(...shares)).toBeCloseTo(1);
  // Every point of a ring of a round bowl is equally far from its middle.
  const far = rings[2].flat().map(([x, y]) => Math.hypot(x - 10, y - 10));
  expect(far.length).toBeGreaterThan(8);
  expect(Math.max(...far) - Math.min(...far)).toBeLessThan(0.15);
});

it('copes with a loss that is the same everywhere, or missing', () => {
  expect(shade([2, 2, 2, 2], 2, 2).shares).toEqual([0, 0, 0, 0]);
  expect(shade([1, null, 2, 3], 2, 2).shares[1]).toBe(1);
});
