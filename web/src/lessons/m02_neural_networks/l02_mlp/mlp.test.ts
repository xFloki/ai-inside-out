import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  Trainer,
  accuracy,
  countParameters,
  createWorkspace,
  crossEntropy,
  forward,
  gradientStep,
  gridPoints,
  initMlp,
  paramsFromJson,
  type LayerJson,
} from './mlp';

// The real exported files, so these tests fail if the export and the page drift apart.
const dataDir = new URL('../../../../public/data/m02_neural_networks/l02_mlp/', import.meta.url);
const loadJson = (name: string) =>
  JSON.parse(readFileSync(new URL(name, dataDir), 'utf8')) as { data: unknown };
const datasetsFile = loadJson('datasets.json');
const runsFile = loadJson('reference_runs.json');

interface Run {
  dataset: string;
  sizes: number[];
  lr: number;
  steps: number;
  n_parameters: number;
  init: LayerJson[];
  check: { steps: number[]; loss: number[] };
  final: { loss: number; accuracy: number };
}

const runs = (runsFile.data as { runs: Record<string, Run> }).runs;
const datasets = (datasetsFile.data as { datasets: Record<string, { x: number[][]; y: number[] }> })
  .datasets;

function load(name: string) {
  const d = datasets[name];
  return { X: Float64Array.from(d.x.flat()), y: Float64Array.from(d.y) };
}

describe('browser MLP against the NumPy reference runs', () => {
  for (const [name, run] of Object.entries(runs)) {
    it(`${name} ${run.sizes.join('-')}: same losses from the same starting weights`, () => {
      const { X, y } = load(name);
      const trainer = new Trainer({ init: paramsFromJson(run.init), X, y, lr: run.lr });
      expect(countParameters(trainer.params)).toBe(run.n_parameters);
      run.check.steps.forEach((step, i) => {
        trainer.seek(step);
        expect(trainer.loss).toBeCloseTo(run.check.loss[i], 9);
      });
    });
  }

  it('reaches the exported final loss and accuracy on a stable run', () => {
    const run = runs.circles;
    const { X, y } = load('circles');
    const trainer = new Trainer({ init: paramsFromJson(run.init), X, y, lr: run.lr });
    trainer.seek(run.steps);
    expect(trainer.loss).toBeCloseTo(run.final.loss, 6);
    expect(trainer.accuracy).toBeCloseTo(run.final.accuracy, 9);
  });
});

describe('Trainer', () => {
  const run = runs.moons;
  const { X, y } = load('moons');
  const make = () =>
    new Trainer({ init: paramsFromJson(run.init), X, y, lr: run.lr, snapshotEvery: 50 });

  it('gives the same state whether it steps, jumps or rewinds', () => {
    const a = make();
    a.advance(230);
    const b = make();
    b.seek(400);
    b.seek(230);
    expect(b.step).toBe(230);
    expect(Array.from(b.params[0].W)).toEqual(Array.from(a.params[0].W));
    expect(b.loss).toBe(a.loss);
  });

  it('keeps one loss per step', () => {
    const t = make();
    t.advance(10);
    expect(t.losses).toHaveLength(11);
    t.seek(3);
    expect(t.losses).toHaveLength(11);
    expect(t.loss).toBe(t.losses[3]);
  });
});

describe('pieces of the network', () => {
  it('forward pass by hand (same numbers as test_mlp.py)', () => {
    const params = paramsFromJson([
      {
        W: [
          [1, 0],
          [0, 1],
        ],
        b: [0, 0],
      },
      { W: [[1, -1]], b: [0] },
    ]);
    const out = forward(params, Float64Array.from([1, 0]), 1);
    expect(out[2][0]).toBeCloseTo(0.6817, 5);
    expect(forward(params, Float64Array.from([1, 0]), 1, 'relu')[2][0]).toBeCloseTo(0.73106, 5);
  });

  it('cross-entropy and accuracy', () => {
    expect(crossEntropy([0.5, 0.5], [1, 0], 2)).toBeCloseTo(Math.log(2), 12);
    expect(Number.isFinite(crossEntropy([0, 1], [1, 0], 2))).toBe(true);
    expect(accuracy([0.9, 0.2, 0.6], [1, 0, 0], 3)).toBeCloseTo(2 / 3, 12);
  });

  it('gradient matches a nudge', () => {
    const { X, y } = load('xor');
    const params = initMlp([2, 3, 1], 7);
    const ws = createWorkspace(params, y.length);
    const loss = (): number => crossEntropy(forward(params, X, y.length)[2], y, y.length);
    const before = params[0].W[0];
    const eps = 1e-6;
    params[0].W[0] = before + eps;
    const up = loss();
    params[0].W[0] = before - eps;
    const down = loss();
    params[0].W[0] = before;
    // lr = 1 makes the weight move by exactly its gradient.
    gradientStep(params, X, y, 1, ws);
    expect(before - params[0].W[0]).toBeCloseTo((up - down) / (2 * eps), 7);
  });

  it('seeded initialization is reproducible and scaled by fan-in', () => {
    const a = initMlp([2, 8, 8, 1], 1);
    const b = initMlp([2, 8, 8, 1], 1);
    expect(Array.from(a[1].W)).toEqual(Array.from(b[1].W));
    expect(Array.from(a[0].b)).toEqual(new Array(8).fill(0));
    expect(countParameters(a)).toBe(105);
  });

  it('grid runs left to right, top to bottom', () => {
    const g = gridPoints(4, -1, 1);
    expect([g[0], g[1]]).toEqual([-0.75, 0.75]);
    expect([g[6], g[7]]).toEqual([0.75, 0.75]);
    expect([g[30], g[31]]).toEqual([0.75, -0.75]);
  });
});

describe('experiments the page describes', () => {
  const { X: circlesX, y: circlesY } = load('circles');
  const { X: moonsX, y: moonsY } = load('moons');

  it('two hidden neurons cannot close the ring', () => {
    const t = new Trainer({ init: initMlp([2, 2, 1], 1), X: circlesX, y: circlesY, lr: 0.3 });
    t.seek(1500);
    expect(t.accuracy).toBeCloseTo(0.83, 9);
  });

  it('Circles with ReLU stalls at 83%', () => {
    const init = initMlp([2, 3, 1], 1, 'relu');
    const t = new Trainer({ init, X: circlesX, y: circlesY, lr: 0.3, activation: 'relu' });
    t.seek(1500);
    expect(t.accuracy).toBeCloseTo(0.83, 9);
  });

  it('a learning rate of 1 spikes on the moons, around step 110', () => {
    const init = paramsFromJson(runs.moons.init);
    const t = new Trainer({ init, X: moonsX, y: moonsY, lr: 1 });
    t.seek(400);
    const losses = Array.from(t.losses).slice(0, 400);
    const peak = Math.max(...losses);
    expect(peak).toBeGreaterThan(1.5);
    expect(Math.abs(losses.indexOf(peak) - 110)).toBeLessThan(10);
  });
});
