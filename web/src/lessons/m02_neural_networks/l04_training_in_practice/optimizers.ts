/**
 * The optimizer race in the browser: the same update rules and loss surfaces as
 * lessons/m02_neural_networks/l04_training_in_practice/optimizers.py and surfaces.py,
 * for two parameters. Tested against the Python paths in optimizers.test.ts.
 */
import { createRng } from '@core/rng';

export const LESSON = 'm02_neural_networks/l04_training_in_practice';

export type OptimizerName = 'sgd' | 'momentum' | 'adam';
export type SurfaceName = 'ravine' | 'saddle' | 'banana' | 'regression' | 'regression_standardized';
export type Point = readonly [number, number];

export interface SurfaceInfo {
  title: string;
  domain: [[number, number], [number, number]];
  start: [number, number];
  minima: [number, number][];
  min_loss: number;
  lr: number;
  lr_adaptive: number;
}

/** What export.py writes to surfaces.json. */
export interface SurfaceData {
  steps: number;
  racers: OptimizerName[];
  ravine_steepness: number;
  surfaces: Record<SurfaceName, SurfaceInfo>;
  regression: { x: number[]; x_standardized: number[]; y: number[] };
}

export interface Surface {
  loss(p: Point): number;
  /** Gradient at p. `batch` (line fit only) limits it to those points. */
  grad(p: Point, batch?: readonly number[]): [number, number];
}

export function makeSurface(name: SurfaceName, data: SurfaceData): Surface {
  if (name === 'ravine') {
    const k = data.ravine_steepness;
    return {
      loss: ([x, y]) => 0.5 * (x * x + k * y * y),
      grad: ([x, y]) => [x, k * y],
    };
  }
  if (name === 'saddle') {
    return {
      loss: ([x, y]) => 0.5 * x * x + 0.25 * y ** 4 - 0.5 * y * y + 0.25,
      grad: ([x, y]) => [x, y ** 3 - y],
    };
  }
  if (name === 'banana') {
    return {
      loss: ([x, y]) => (1 - x) ** 2 + 10 * (y - x * x) ** 2,
      grad: ([x, y]) => [-2 * (1 - x) - 40 * x * (y - x * x), 20 * (y - x * x)],
    };
  }
  const xs = name === 'regression' ? data.regression.x : data.regression.x_standardized;
  const ys = data.regression.y;
  return {
    // p = (w, b): half the mean squared error of the line y = w x + b
    loss([w, b]) {
      let total = 0;
      for (let i = 0; i < xs.length; i++) total += (w * xs[i] + b - ys[i]) ** 2;
      return (0.5 * total) / xs.length;
    },
    grad([w, b], batch) {
      const n = batch ? batch.length : xs.length;
      let gw = 0;
      let gb = 0;
      for (let k = 0; k < n; k++) {
        const i = batch ? batch[k] : k;
        const error = w * xs[i] + b - ys[i];
        gw += error * xs[i];
        gb += error;
      }
      return [gw / n, gb / n];
    },
  };
}

/** Learning rate at `step`: a cosine glide from `base` down to 0 (cosine_schedule in Python). */
export function cosineSchedule(step: number, totalSteps: number, base: number): number {
  return base * 0.5 * (1 + Math.cos((Math.PI * step) / Math.max(1, totalSteps)));
}

const BETA = 0.9; // momentum
const BETA1 = 0.9; // Adam
const BETA2 = 0.999;
const EPS = 1e-8;

export interface RaceOptions {
  optimizer: OptimizerName;
  lr: number;
  start: Point;
  steps: number;
  /** Lower the learning rate along a cosine curve. */
  decay?: boolean;
  /** One list of point indices per step: mini-batch gradients (line fit only). */
  batches?: readonly (readonly number[])[];
}

/** Runs one optimizer on one surface. Returns every position: [x0, y0, x1, y1, ...]. */
export function race(surface: Surface, options: RaceOptions): Float64Array {
  const { optimizer, steps, decay = false, batches } = options;
  const path = new Float64Array(2 * (steps + 1));
  const p: [number, number] = [options.start[0], options.start[1]];
  const v = [0, 0]; // momentum's velocity
  const m = [0, 0]; // Adam: running average of the gradient
  const s = [0, 0]; // Adam: running average of the squared gradient
  path[0] = p[0];
  path[1] = p[1];
  for (let t = 0; t < steps; t++) {
    const lr = decay ? cosineSchedule(t, steps, options.lr) : options.lr;
    const g = surface.grad(p, batches?.[t]);
    for (let d = 0; d < 2; d++) {
      if (optimizer === 'sgd') {
        p[d] -= lr * g[d];
      } else if (optimizer === 'momentum') {
        v[d] = BETA * v[d] + g[d];
        p[d] -= lr * v[d];
      } else {
        m[d] = BETA1 * m[d] + (1 - BETA1) * g[d];
        s[d] = BETA2 * s[d] + (1 - BETA2) * g[d] * g[d];
        const mHat = m[d] / (1 - BETA1 ** (t + 1));
        const sHat = s[d] / (1 - BETA2 ** (t + 1));
        p[d] -= (lr * mHat) / (Math.sqrt(sHat) + EPS);
      }
    }
    path[2 * (t + 1)] = p[0];
    path[2 * (t + 1) + 1] = p[1];
  }
  return path;
}

/** Loss at every position of a path. Positions that flew off give Infinity. */
export function lossAlong(surface: Surface, path: Float64Array): Float64Array {
  const out = new Float64Array(path.length / 2);
  for (let t = 0; t < out.length; t++) {
    const value = surface.loss([path[2 * t], path[2 * t + 1]]);
    out[t] = Number.isFinite(value) ? value : Infinity;
  }
  return out;
}

/**
 * First step from which the loss stays within `threshold` of the minimum, or null.
 * An overshoot that leaves again does not count as arriving (steps_to_reach in Python).
 */
export function stepsToReach(
  losses: ArrayLike<number>,
  minLoss: number,
  threshold = 0.01,
): number | null {
  let reached: number | null = null;
  for (let t = 0; t < losses.length; t++) {
    if (losses[t] - minLoss < threshold) reached ??= t;
    else reached = null;
  }
  return reached;
}

/** Random mini-batches: for each step, `size` distinct point indices out of `n`. Seeded. */
export function makeBatches(n: number, size: number, steps: number, seed = 0): number[][] {
  const rng = createRng(seed);
  const out: number[][] = [];
  for (let t = 0; t < steps; t++) {
    const pool = Array.from({ length: n }, (_, i) => i);
    for (let k = 0; k < size; k++) {
      const pick = k + Math.floor(rng() * (n - k));
      [pool[k], pool[pick]] = [pool[pick], pool[k]];
    }
    out.push(pool.slice(0, size));
  }
  return out;
}

/** Loss on a grid over the surface's domain, row by row from the top (largest y first). */
export function lossGrid(
  surface: Surface,
  domain: SurfaceInfo['domain'],
  cols: number,
  rows: number,
): Float64Array {
  const [[x0, x1], [y0, y1]] = domain;
  const out = new Float64Array(cols * rows);
  for (let r = 0; r < rows; r++) {
    const y = y1 - ((r + 0.5) / rows) * (y1 - y0);
    for (let c = 0; c < cols; c++) {
      const x = x0 + ((c + 0.5) / cols) * (x1 - x0);
      out[r * cols + c] = surface.loss([x, y]);
    }
  }
  return out;
}

/**
 * Turns a loss grid into 0..1 shades in a few bands, so the picture reads like a
 * contour map: equal steps of log(1 + loss above the minimum).
 */
export function contourBands(grid: Float64Array, minLoss: number, bands = 10): Float32Array {
  let top = 0;
  const logs = new Float64Array(grid.length);
  for (let k = 0; k < grid.length; k++) {
    logs[k] = Math.log1p(Math.max(0, grid[k] - minLoss) * 20);
    top = Math.max(top, logs[k]);
  }
  const out = new Float32Array(grid.length);
  for (let k = 0; k < grid.length; k++) {
    out[k] = Math.ceil((logs[k] / (top || 1)) * bands) / bands;
  }
  return out;
}
