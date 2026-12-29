import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  accuracy,
  boundarySegment,
  logit,
  meanLoss,
  pointLoss,
  probability,
  sigmoid,
  type Model,
} from './logistic';

// The data Python exported for this lesson (web/public/data/m01_learning_from_data/l02_classification/).
const load = (name: string) =>
  JSON.parse(
    readFileSync(
      new URL(
        `../../../../public/data/m01_learning_from_data/l02_classification/${name}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  ).data;

describe('the page arithmetic matches the Python export', () => {
  it('worked example: logit, probability and loss of each point', () => {
    const example = load('worked_example');
    const m: Model = { w0: example.w[0], w1: example.w[1], b: example.b };
    for (const point of example.points) {
      const p = probability(m, point.x[0], point.x[1]);
      expect(logit(m, point.x[0], point.x[1])).toBeCloseTo(point.z, 3);
      expect(p).toBeCloseTo(point.p, 3);
      expect(pointLoss(p, point.label)).toBeCloseTo(point.loss, 3);
    }
  });

  it('loss and accuracy recomputed from the exported weights match the exported curves', () => {
    const datasets = load('datasets');
    const runs = load('runs');
    for (const name of ['blobs', 'moons', 'circles'] as const) {
      const { x, y, label } = datasets[name];
      const run = runs[name]['1'];
      for (const step of [0, 1, 10, 100, 200]) {
        const m: Model = { w0: run.w0[step], w1: run.w1[step], b: run.b[step] };
        expect(meanLoss(m, x, y, label)).toBeCloseTo(run.loss[step], 2);
        expect(Math.abs(accuracy(m, x, y, label) - run.accuracy[step])).toBeLessThan(0.02);
      }
    }
  });
});

describe('helpers', () => {
  it('sigmoid', () => {
    expect(sigmoid(0)).toBe(0.5);
    expect(sigmoid(4) + sigmoid(-4)).toBeCloseTo(1, 12);
  });

  it('pointLoss stays finite for a certain wrong answer', () => {
    expect(Number.isFinite(pointLoss(0, 1))).toBe(true);
    expect(pointLoss(0.5, 1)).toBeCloseTo(Math.log(2), 12);
  });

  it('boundary segment lies on the boundary and inside the view', () => {
    const m: Model = { w0: 2, w1: -1, b: 0.5 };
    const seg = boundarySegment(m, 1.5)!;
    for (const [x, y] of seg) {
      expect(logit(m, x, y)).toBeCloseTo(0, 9);
      expect(Math.abs(x)).toBeLessThanOrEqual(1.5 + 1e-9);
      expect(Math.abs(y)).toBeLessThanOrEqual(1.5 + 1e-9);
    }
    expect(boundarySegment({ w0: 0, w1: 0, b: 0 }, 1.5)).toBeNull();
    expect(boundarySegment({ w0: 1, w1: 0, b: 5 }, 1.5)).toBeNull(); // the line x = -5 misses the view
    expect(boundarySegment({ w0: 1, w1: 0, b: 0 }, 1.5)).toEqual([
      [0, -1.5],
      [0, 1.5],
    ]);
  });
});
