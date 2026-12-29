import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  contourRadii,
  curvature,
  fitClosedForm,
  gradientDescent,
  gradients,
  mseLoss,
  stableLearningRateLimit,
  type Point,
} from './gd';

// The files the Python export wrote: the browser port must reproduce them.
const DATA = new URL(
  '../../../../public/data/m01_learning_from_data/l01_linear_regression/',
  import.meta.url,
);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;

interface Run {
  points: Point[];
  optimum: { w: number; b: number; loss: number };
  start: { w: number; b: number };
  lr: number;
  steps: number;
  trajectory: { w: number[]; b: number[]; loss: number[] };
  lr_limit: number;
}

interface Sweep {
  steps: number;
  start: { w: number; b: number };
  capped_at: number;
  runs: { lr: number; label: string; loss: number[] }[];
}

const run = read<Run>('run.json');
const sweep = read<Sweep>('lr_sweep.json');

describe('browser gradient descent against the NumPy export', () => {
  it('finds the same closed-form optimum', () => {
    const best = fitClosedForm(run.points);
    expect(best.w).toBeCloseTo(run.optimum.w, 5);
    expect(best.b).toBeCloseTo(run.optimum.b, 5);
    expect(mseLoss(run.points, best.w, best.b)).toBeCloseTo(run.optimum.loss, 6);
  });

  it('walks the same path, step for step', () => {
    const history = gradientDescent(run.points, run.start, run.lr, run.steps);
    expect(history.w).toHaveLength(run.steps + 1);
    for (let k = 0; k <= run.steps; k++) {
      expect(history.w[k]).toBeCloseTo(run.trajectory.w[k], 4);
      expect(history.b[k]).toBeCloseTo(run.trajectory.b[k], 4);
      expect(history.loss[k] / run.trajectory.loss[k]).toBeCloseTo(1, 4);
    }
  });

  it('agrees on the largest stable learning rate', () => {
    expect(stableLearningRateLimit(run.points)).toBeCloseTo(run.lr_limit, 5);
  });

  it('reproduces every run of the learning-rate sweep', () => {
    for (const exported of sweep.runs) {
      const history = gradientDescent(run.points, sweep.start, exported.lr, sweep.steps);
      history.loss.forEach((loss, k) => {
        const capped = Math.min(loss, sweep.capped_at);
        expect(capped / exported.loss[k]).toBeCloseTo(1, 3);
      });
    }
  });
});

describe('the shape of the loss', () => {
  it('has zero gradient at the optimum', () => {
    const [gradW, gradB] = gradients(run.points, run.optimum.w, run.optimum.b);
    expect(gradW).toBeCloseTo(0, 4);
    expect(gradB).toBeCloseTo(0, 4);
  });

  it('puts contour points exactly `excess` above the minimum', () => {
    const { angle } = curvature(run.points);
    const best = fitClosedForm(run.points);
    const floor = mseLoss(run.points, best.w, best.b);
    for (const excess of [0.1, 1, 4]) {
      const { steep, shallow } = contourRadii(run.points, excess);
      const along = mseLoss(
        run.points,
        best.w + steep * Math.cos(angle),
        best.b + steep * Math.sin(angle),
      );
      const across = mseLoss(
        run.points,
        best.w - shallow * Math.sin(angle),
        best.b + shallow * Math.cos(angle),
      );
      expect(along - floor).toBeCloseTo(excess, 6);
      expect(across - floor).toBeCloseTo(excess, 6);
    }
  });

  it('works the three-point example from the lesson text', () => {
    const three: Point[] = [
      [0, 1],
      [1, 3],
      [2, 2],
    ];
    expect(mseLoss(three, 1, 0)).toBeCloseTo(5 / 3, 10);
    expect(gradients(three, 1, 0)[0]).toBeCloseTo(-4 / 3, 10);
    expect(gradients(three, 1, 0)[1]).toBeCloseTo(-2, 10);
    const stepped = gradientDescent(three, { w: 1, b: 0 }, 0.1, 1);
    expect(stepped.w[1]).toBeCloseTo(1.1333, 4);
    expect(stepped.b[1]).toBeCloseTo(0.2, 10);
    expect(stepped.loss[1]).toBeCloseTo(1.2119, 4);
    expect(fitClosedForm(three)).toEqual({ w: 0.5, b: 1.5 });
    expect(mseLoss(three, 0.5, 1.5)).toBeCloseTo(0.5, 10);
  });
});
