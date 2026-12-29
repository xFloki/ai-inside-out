import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { decadeLabel, evalPoly, lamLabel, mse } from './poly';

// The data Python exported for this lesson (web/public/data/m01_learning_from_data/l03_generalization/).
const load = (name: string) =>
  JSON.parse(
    readFileSync(
      new URL(
        `../../../../public/data/m01_learning_from_data/l03_generalization/${name}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  ).data;

describe('evalPoly', () => {
  it('evaluates by hand-checked values', () => {
    expect(evalPoly([1, 0, 3], 2)).toBe(13); // 1 + 3·2²
    expect(evalPoly([5], 100)).toBe(5);
    expect(evalPoly([], 3)).toBe(0);
  });
});

describe('errors recomputed in the browser match the Python export', () => {
  const dataset = load('dataset');
  const fits = load('fits');

  it('train and validation error for every degree and strength', () => {
    fits.lams.forEach((_: number, i: number) => {
      fits.degrees.forEach((d: number) => {
        const w = fits.weights[i][d];
        const train = mse(w, dataset.train.x, dataset.train.y);
        const val = mse(w, dataset.val.x, dataset.val.y);
        // The points are exported with 5 digits, so allow a small relative difference.
        expect(Math.abs(train - fits.train_mse[i][d])).toBeLessThan(
          1e-3 + 2e-3 * fits.train_mse[i][d],
        );
        expect(Math.abs(val - fits.val_mse[i][d])).toBeLessThan(1e-3 + 2e-2 * fits.val_mse[i][d]);
      });
    });
  });

  it('the selected model is the one with the lowest validation error', () => {
    const { degree, lam_index, val_mse } = fits.selected;
    const lowest = Math.min(...fits.val_mse.flat());
    expect(val_mse).toBeCloseTo(lowest, 10);
    expect(fits.val_mse[lam_index][degree]).toBeCloseTo(lowest, 10);
  });
});

describe('lamLabel', () => {
  it('names strengths', () => {
    expect(lamLabel(0)).toBe('off');
    expect(lamLabel(1e-6)).toBe('10⁻⁶');
    expect(lamLabel(1)).toBe('1');
    expect(lamLabel(10)).toBe('10');
    expect(lamLabel(100)).toBe('10²');
  });
});

describe('decadeLabel', () => {
  it('writes powers of ten as plain numbers', () => {
    expect(decadeLabel(-3)).toBe('0.001');
    expect(decadeLabel(-1)).toBe('0.1');
    expect(decadeLabel(0)).toBe('1');
    expect(decadeLabel(2)).toBe('100');
    expect(decadeLabel(4)).toBe('10,000');
  });
});
