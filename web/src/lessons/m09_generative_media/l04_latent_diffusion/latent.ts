/**
 * The browser side of the latent diffusion lesson: the conditional network,
 * classifier-free guidance and both samplers of `latent_diffusion.py`, running
 * on the exported weights. Points are flat (n, 2) arrays: x1, y1, x2, y2, …
 */
import type { Tensor } from '@core/data';
import { createRng, randn } from '@core/rng';
import {
  layersFrom,
  mlpForward,
  sigmoidInPlace,
  timeFeatures,
  type Dense,
} from '@lessons/m09_generative_media/_shared/mlp';

export const LESSON = 'm09_generative_media/l04_latent_diffusion';
export const DOMAIN = [-5, 5, -5, 5] as const;
/** The extra class that means "no label given". */
export const NO_LABEL = 10;
const N_FREQ = 4;
const T = 200;

export type ModelKind = 'diffusion' | 'flow';

export interface Net {
  layers: Dense[];
  labels: Tensor;
}

export interface Latents {
  n: number;
  labels: number[];
  z1: number[];
  z2: number[];
  class_centers: number[][];
}

interface Measures {
  hit_rate: number[];
  spread: number[];
  distance_by_steps: number[];
  straightness_by_steps: number[];
}

export interface Guidance {
  scales: number[];
  few_steps: number[];
  real_spread: number;
  diffusion: Measures;
  flow: Measures;
  worked: {
    x: number[];
    t01: number;
    label: number;
    scale: number;
    unconditional: number[];
    conditional: number[];
    guided: number[];
  };
}

/** One of the two networks in nets.tensors.json. */
export function netFrom(tensors: Record<string, Tensor>, kind: ModelKind): Net {
  return { layers: layersFrom(tensors, `${kind}/`), labels: tensors[`${kind}/label_embedding`] };
}

/** `ConditionalNet.forward` for n points that share a time and a label. */
export function predict(
  net: Net,
  x: ArrayLike<number>,
  n: number,
  t01: number,
  label: number,
): Float32Array {
  const labelDim = net.labels.shape[1];
  const shared = new Float32Array(2 * N_FREQ + labelDim);
  timeFeatures(t01, N_FREQ, shared, 0);
  for (let i = 0; i < labelDim; i++) {
    shared[2 * N_FREQ + i] = net.labels.data[label * labelDim + i];
  }
  const width = 2 + shared.length;
  const input = new Float32Array(n * width);
  for (let i = 0; i < n; i++) {
    input[i * width] = x[i * 2];
    input[i * width + 1] = x[i * 2 + 1];
    input.set(shared, i * width + 2);
  }
  return mlpForward(net.layers, input, n, 'silu');
}

/** Classifier-free guidance: unconditional + scale * (conditional - unconditional). */
export function guided(
  net: Net,
  x: ArrayLike<number>,
  n: number,
  t01: number,
  label: number,
  scale: number,
): Float32Array {
  const without = predict(net, x, n, t01, NO_LABEL);
  const withLabel = predict(net, x, n, t01, label);
  return without.map((u, i) => u + scale * (withLabel[i] - u));
}

/** alpha_bar of the linear schedule; index 0 is "no noise". */
export function alphaBars(): Float64Array {
  const out = new Float64Array(T + 1);
  out[0] = 1;
  for (let t = 1; t <= T; t++) {
    out[t] = out[t - 1] * (1 - (5e-4 + ((0.1 - 5e-4) * (t - 1)) / (T - 1)));
  }
  return out;
}
const ALPHA_BAR = alphaBars();

/** Python's round(): halves go to the even neighbor. */
const roundEven = (v: number) => {
  const r = Math.round(v);
  return Math.abs(v % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
};

/**
 * `sample_diffusion` (DDIM) or `sample_flow` (Euler): every position on the way
 * from the starting noise to the finished codes, nSteps + 1 arrays.
 */
export function samplePath(
  kind: ModelKind,
  net: Net,
  start: Float32Array,
  label: number,
  scale: number,
  nSteps: number,
): Float32Array[] {
  const n = start.length / 2;
  const path = [start];
  for (let i = 0; i < nSteps; i++) {
    const x = path[i];
    if (kind === 'diffusion') {
      const t = roundEven(T - (T * i) / nSteps);
      const next = roundEven(T - (T * (i + 1)) / nSteps);
      const eps = guided(net, x, n, t / T, label, scale);
      const [a, b] = [ALPHA_BAR[t], ALPHA_BAR[next]];
      path.push(
        x.map((v, k) => {
          const clean = (v - Math.sqrt(1 - a) * eps[k]) / Math.sqrt(a);
          return Math.sqrt(b) * clean + Math.sqrt(1 - b) * eps[k];
        }),
      );
    } else {
      const velocity = guided(net, x, n, 1 - i / nSteps, label, scale);
      path.push(x.map((v, k) => v - velocity[k] / nSteps));
    }
  }
  return path;
}

export function gaussianPoints(seed: number, n: number): Float32Array {
  const rng = createRng(seed);
  return Float32Array.from({ length: n * 2 }, () => randn(rng));
}

/** `nearest_labels`: the majority label among the k real codes nearest to each point. */
export function nearestLabels(points: ArrayLike<number>, latents: Latents, k = 15): number[] {
  const out: number[] = [];
  for (let i = 0; i < points.length / 2; i++) {
    const d = latents.z1.map(
      (z1, j) => (z1 - points[i * 2]) ** 2 + (latents.z2[j] - points[i * 2 + 1]) ** 2,
    );
    const order = d.map((_, j) => j).sort((a, b) => d[a] - d[b]);
    const votes = new Array<number>(10).fill(0);
    for (const j of order.slice(0, k)) votes[latents.labels[j]] += 1;
    out.push(votes.indexOf(Math.max(...votes)));
  }
  return out;
}

/**
 * Where the finished codes ended, seen from the real codes of the requested digit.
 * `missDistance`: median distance from the codes that missed to the nearest real code of the digit.
 * `share`: how many of the k nearest real codes carry the digit, averaged over all codes.
 * `rival`: the other digit found most often among those neighbors.
 */
export function neighborhood(points: ArrayLike<number>, latents: Latents, digit: number, k = 15) {
  const n = points.length / 2;
  const total = new Array<number>(10).fill(0);
  const missed: number[] = [];
  let hits = 0;
  for (let i = 0; i < n; i++) {
    const d = latents.z1.map((z1, j) =>
      Math.hypot(z1 - points[i * 2], latents.z2[j] - points[i * 2 + 1]),
    );
    const order = d.map((_, j) => j).sort((a, b) => d[a] - d[b]);
    const votes = new Array<number>(10).fill(0);
    for (const j of order.slice(0, k)) votes[latents.labels[j]] += 1;
    votes.forEach((v, c) => (total[c] += v));
    if (votes.indexOf(Math.max(...votes)) === digit) hits += 1;
    else missed.push(d[order.find((j) => latents.labels[j] === digit) ?? order[0]]);
  }
  missed.sort((a, b) => a - b);
  const others = total.map((v, c) => (c === digit ? -1 : v));
  return {
    hits,
    missDistance: missed.length ? missed[Math.floor(missed.length / 2)] : 0,
    share: total[digit] / (n * k),
    rival: others.indexOf(Math.max(...others)),
  };
}

/** Standard deviation of the points, averaged over the two axes. */
export function spread(points: ArrayLike<number>): number {
  const n = points.length / 2;
  let total = 0;
  for (const axis of [0, 1]) {
    let mean = 0;
    for (let i = 0; i < n; i++) mean += points[i * 2 + axis] / n;
    let variance = 0;
    for (let i = 0; i < n; i++) variance += (points[i * 2 + axis] - mean) ** 2 / n;
    total += Math.sqrt(variance);
  }
  return total / 2;
}

/** The VAE decoder: flat codes (n, 2) to flat images (n, 784) with pixels in [0, 1]. */
export function decodeAll(decoder: readonly Dense[], z: Float32Array): Float32Array {
  return sigmoidInPlace(mlpForward(decoder, z, z.length / 2, 'relu'));
}
