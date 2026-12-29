import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  contourBands,
  cosineSchedule,
  lossAlong,
  lossGrid,
  makeBatches,
  makeSurface,
  race,
  stepsToReach,
  type OptimizerName,
  type SurfaceData,
  type SurfaceName,
} from './optimizers';

const DATA = new URL(
  '../../../../public/data/m02_neural_networks/l04_training_in_practice/',
  import.meta.url,
);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;

interface Run {
  surface: SurfaceName;
  optimizer: OptimizerName;
  lr: number;
  decay: boolean;
  minibatch: boolean;
  steps: number[];
  path: [number, number][];
  final_loss: number;
  steps_to_reach: number | null;
}

const data = read<SurfaceData>('surfaces.json');
const reference = read<{ runs: Run[]; batches: number[][] }>('reference_runs.json');

describe('the browser optimizers against the NumPy paths', () => {
  it('covers every surface, optimizer and variant', () => {
    expect(reference.runs.length).toBe(36);
    expect(data.racers).toEqual(['sgd', 'momentum', 'adam']);
  });

  for (const run of reference.runs) {
    const variant = run.minibatch ? 'mini-batches' : run.decay ? 'decay' : 'plain';
    it(`${run.optimizer} on ${run.surface} (${variant})`, () => {
      const info = data.surfaces[run.surface];
      const surface = makeSurface(run.surface, data);
      const path = race(surface, {
        optimizer: run.optimizer,
        lr: run.lr,
        start: info.start,
        steps: data.steps,
        decay: run.decay,
        batches: run.minibatch ? reference.batches : undefined,
      });
      run.steps.forEach((step, i) => {
        expect(path[2 * step]).toBeCloseTo(run.path[i][0], 9);
        expect(path[2 * step + 1]).toBeCloseTo(run.path[i][1], 9);
      });
      const losses = lossAlong(surface, path);
      expect(losses[data.steps]).toBeCloseTo(run.final_loss, 9);
      expect(stepsToReach(losses, info.min_loss)).toBe(run.steps_to_reach);
    });
  }
});

describe('helpers', () => {
  it('SGD on the ravine explodes just past lr = 2 / steepness', () => {
    const surface = makeSurface('ravine', data);
    const limit = 2 / data.ravine_steepness;
    const end = (lr: number) => {
      const path = race(surface, { optimizer: 'sgd', lr, start: [-2, 0.8], steps: 150 });
      return lossAlong(surface, path)[150];
    };
    expect(end(limit * 0.97)).toBeLessThan(0.05);
    expect(end(limit * 1.03)).toBeGreaterThan(1000);
  });

  it('the cosine schedule starts at the base rate and ends near zero', () => {
    expect(cosineSchedule(0, 150, 0.3)).toBeCloseTo(0.3);
    expect(cosineSchedule(75, 150, 0.3)).toBeCloseTo(0.15);
    expect(cosineSchedule(150, 150, 0.3)).toBeCloseTo(0);
  });

  it('mini-batches are seeded, distinct and the right size', () => {
    const a = makeBatches(64, 4, 150);
    expect(a).toEqual(makeBatches(64, 4, 150));
    expect(a.length).toBe(150);
    for (const batch of a) {
      expect(new Set(batch).size).toBe(4);
      expect(Math.max(...batch)).toBeLessThan(64);
    }
    expect(
      makeBatches(64, 64, 1)[0]
        .slice()
        .sort((x, y) => x - y),
    ).toEqual(Array.from({ length: 64 }, (_, i) => i));
  });

  it('the contour bands are lowest at the minimum', () => {
    const info = data.surfaces.ravine;
    const grid = lossGrid(makeSurface('ravine', data), info.domain, 40, 20);
    const bands = contourBands(grid, info.min_loss);
    const center = bands[10 * 40 + 20];
    expect(center).toBeLessThan(0.25);
    expect(Math.max(...bands)).toBe(1);
    expect(bands[0]).toBeGreaterThan(center);
  });
});
