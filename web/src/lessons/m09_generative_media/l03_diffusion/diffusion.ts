/**
 * The browser side of the diffusion lesson: the noise schedules, the forward
 * jump and the sampling loop of `diffusion.py`, running on the exported weights.
 * Points are flat (n, 2) arrays: x1, y1, x2, y2, …
 */
import type { Tensor } from '@core/data';
import { createRng, randn } from '@core/rng';
import {
  layersFrom,
  mlpForward,
  timeFeatures,
  type Dense,
} from '@lessons/m09_generative_media/_shared/mlp';

export const LESSON = 'm09_generative_media/l03_diffusion';
/** The region every plot of the lesson shows. */
export const DOMAIN = [-2.3, 2.3, -2.3, 2.3] as const;
const N_FREQ = 4;

export type ShapeName = 'letters' | 'spiral' | 'moons';
export type ScheduleName = 'linear' | 'cosine';

export interface Worked {
  x0: number[];
  eps: number[];
  t: number;
  signal: number;
  noise: number;
  x_t: number[];
  eps_pred: number[];
  x0_guess: number[];
}

/** schedules.json. Index 0 of betas and alpha_bar means "no noise yet". */
export interface Schedules {
  T: number;
  schedules: Record<ScheduleName, { betas: number[]; alpha_bar: number[] }>;
  loss_every: number;
  loss: Record<string, number[]>;
  quality: Record<string, { steps: number[]; distance: number[]; noise: number; data: number }>;
  worked: Worked;
  worked_other: Worked[];
}

/** The denoiser of one shape and schedule, from denoisers.tensors.json. */
export function denoiserFrom(
  tensors: Record<string, Tensor>,
  shape: ShapeName,
  schedule: ScheduleName,
): Dense[] {
  return layersFrom(tensors, `${shape}_${schedule}/`);
}

/** `Denoiser.forward`: the noise the network sees in n points at time t01 = t / T. */
export function predictNoise(
  net: readonly Dense[],
  x: ArrayLike<number>,
  n: number,
  t01: number,
): Float32Array {
  const width = 2 + 2 * N_FREQ;
  const time = new Float32Array(2 * N_FREQ);
  timeFeatures(t01, N_FREQ, time, 0);
  const input = new Float32Array(n * width);
  for (let i = 0; i < n; i++) {
    input[i * width] = x[i * 2];
    input[i * width + 1] = x[i * 2 + 1];
    input.set(time, i * width + 2);
  }
  return mlpForward(net, input, n, 'silu');
}

/** `q_sample`: jump from clean points to a noise level. `out = signal * x0 + noise * eps`. */
export function qSample(
  x0: ArrayLike<number>,
  eps: ArrayLike<number>,
  alphaBar: number,
): Float32Array {
  const signal = Math.sqrt(alphaBar);
  const noise = Math.sqrt(1 - alphaBar);
  return Float32Array.from({ length: x0.length }, (_, i) => signal * x0[i] + noise * eps[i]);
}

/** The clean point a noise prediction implies: q_sample solved for x0. */
export function guessClean(
  x: ArrayLike<number>,
  epsPred: ArrayLike<number>,
  alphaBar: number,
): number[] {
  const signal = Math.sqrt(alphaBar);
  const noise = Math.sqrt(1 - alphaBar);
  return Array.from({ length: x.length }, (_, i) => (x[i] - noise * epsPred[i]) / signal);
}

/** `respace`: which of the T steps to visit, from T down, and the betas that join them. */
export function respace(
  alphaBar: readonly number[],
  nSteps: number,
): { steps: number[]; betas: number[] } {
  const T = alphaBar.length - 1;
  const last = T / nSteps;
  const steps = Array.from({ length: nSteps }, (_, i) =>
    Math.round(nSteps === 1 ? T : T + ((last - T) * i) / (nSteps - 1)),
  );
  const betas = steps.map((t, i) => 1 - alphaBar[t] / alphaBar[steps[i + 1] ?? 0]);
  return { steps, betas };
}

/** `p_sample_step`: remove the predicted noise, then add a little fresh noise z. */
export function pSampleStep(
  x: ArrayLike<number>,
  epsPred: ArrayLike<number>,
  z: ArrayLike<number> | null,
  beta: number,
  alphaBar: number,
): Float32Array {
  const scale = beta / Math.sqrt(1 - alphaBar);
  const shrink = 1 / Math.sqrt(1 - beta);
  const fresh = Math.sqrt(beta);
  return Float32Array.from(
    { length: x.length },
    (_, i) => (x[i] - scale * epsPred[i]) * shrink + (z ? fresh * z[i] : 0),
  );
}

export function gaussianPoints(seed: number, n: number): Float32Array {
  const rng = createRng(seed);
  return Float32Array.from({ length: n * 2 }, () => randn(rng));
}

/**
 * One sampling run, computed step by step and kept, so the scene can scrub it.
 * `frames[0]` is pure noise and `frames[steps.length]` the finished points.
 */
export class SamplingRun {
  readonly steps: number[];
  readonly frames: Float32Array[];
  readonly #betas: number[];
  readonly #rng: () => number;

  constructor(
    readonly net: readonly Dense[],
    readonly alphaBar: readonly number[],
    nSteps: number,
    readonly n: number,
    seed: number,
  ) {
    const { steps, betas } = respace(alphaBar, nSteps);
    this.steps = steps;
    this.#betas = betas;
    this.frames = [gaussianPoints(seed, n)];
    this.#rng = createRng(seed + 1);
  }

  get done(): boolean {
    return this.frames.length > this.steps.length;
  }

  /** Compute the next frame. */
  advance(): void {
    if (this.done) return;
    const i = this.frames.length - 1;
    const x = this.frames[i];
    const t = this.steps[i];
    const eps = predictNoise(this.net, x, this.n, t / (this.alphaBar.length - 1));
    const isLast = i === this.steps.length - 1;
    const z = isLast ? null : Float32Array.from({ length: x.length }, () => randn(this.#rng));
    this.frames.push(pSampleStep(x, eps, z, this.#betas[i], this.alphaBar[t]));
  }

  /** The noise level after `i` updates: a step number from T to 0. */
  level(i: number): number {
    return this.steps[i] ?? 0;
  }
}

/** `cloud_distance`: mean distance to the nearest point of the other cloud, both ways. */
export function cloudDistance(a: ArrayLike<number>, b: ArrayLike<number>): number {
  const na = a.length / 2;
  const nb = b.length / 2;
  const bestB = new Float64Array(nb).fill(Infinity);
  let sumA = 0;
  for (let i = 0; i < na; i++) {
    let best = Infinity;
    for (let j = 0; j < nb; j++) {
      const dx = a[i * 2] - b[j * 2];
      const dy = a[i * 2 + 1] - b[j * 2 + 1];
      const d = dx * dx + dy * dy;
      if (d < best) best = d;
      if (d < bestB[j]) bestB[j] = d;
    }
    sumA += Math.sqrt(best);
  }
  let sumB = 0;
  for (const d of bestB) sumB += Math.sqrt(d);
  return (sumA / na + sumB / nb) / 2;
}
