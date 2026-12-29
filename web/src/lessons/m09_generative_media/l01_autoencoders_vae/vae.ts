/**
 * The browser side of the VAE lesson: the decoder of `vae.py` (three matrix
 * multiplications), the latent map's geometry and the tour the star piece plays.
 * The weights and codes come from the lesson's export.
 */
import type { Tensor } from '@core/data';
import { easeInOut, lerp } from '@core/math';
import {
  layersFrom,
  mlpForward,
  sigmoidInPlace,
  type Dense,
} from '@lessons/m09_generative_media/_shared/mlp';

export const LESSON = 'm09_generative_media/l01_autoencoders_vae';
export type ModelName = 'vae' | 'ae';
export type Point = readonly [number, number];

/** One latent space in latents.json. */
export interface Space {
  z1: number[];
  z2: number[];
  mean: number[];
  std: number[];
  min: number[];
  max: number[];
  class_centers: number[][];
  /** One real code per digit, surrounded by codes of the same digit. */
  typical: number[][];
  mean_sigma?: number[];
}

export interface Latents {
  n: number;
  labels: number[];
  vae: Space;
  ae: Space;
}

/** The decoder's layers from decoder_<model>.tensors.json. */
export function decoderFrom(tensors: Record<string, Tensor>): Dense[] {
  return layersFrom(tensors);
}

/** `decode_numpy` of vae.py for one code: (z1, z2) -> 784 pixels in [0, 1]. */
export function decode(decoder: readonly Dense[], z1: number, z2: number): Float32Array {
  return sigmoidInPlace(mlpForward(decoder, new Float32Array([z1, z2]), 1, 'relu'));
}

/** Several codes at once: flat (n, 2) -> flat (n, 784). */
export function decodeBatch(decoder: readonly Dense[], z: Float32Array, n: number): Float32Array {
  return sigmoidInPlace(mlpForward(decoder, z, n, 'relu'));
}

/**
 * The square region the map shows, as [xMin, xMax, yMin, yMax]. The VAE's
 * codes follow a standard normal, so ±3.5 holds nearly all of them. The plain
 * autoencoder's codes go wherever training left them: the view grows to fit.
 */
export function viewDomain(space: Space): [number, number, number, number] {
  const reach = Math.max(...space.min.map(Math.abs), ...space.max.map(Math.abs));
  const half = reach <= 5 ? 3.5 : Math.ceil(reach * 1.06);
  return [-half, half, -half, half];
}

/**
 * Where the tour is at step `step` (0..9) and progress `stepT` (0..1): it rests
 * on a typical code of digit `step`, then glides to a typical code of the
 * next digit (9 goes back to 0).
 */
export function tourPoint(stops: readonly number[][], step: number, stepT: number): Point {
  const from = stops[step % stops.length];
  const to = stops[(step + 1) % stops.length];
  const glide = easeInOut(Math.min(1, Math.max(0, (stepT - 0.2) / 0.8)));
  return [lerp(from[0], to[0], glide), lerp(from[1], to[1], glide)];
}

/** The labels of the `k` codes nearest to a point, and the distance to the nearest one. */
export function neighbors(
  space: Space,
  labels: readonly number[],
  point: Point,
  k = 15,
): { label: number; votes: number; k: number; nearest: number } {
  const d2 = space.z1.map((z1, i) => (z1 - point[0]) ** 2 + (space.z2[i] - point[1]) ** 2);
  const order = d2.map((_, i) => i).sort((a, b) => d2[a] - d2[b]);
  const counts = new Array<number>(10).fill(0);
  for (const i of order.slice(0, k)) counts[labels[i]] += 1;
  const label = counts.indexOf(Math.max(...counts));
  return { label, votes: counts[label], k, nearest: Math.sqrt(d2[order[0]]) };
}

/**
 * Indices of codes at least `gap` apart, taken greedily in the exported order: the
 * ones that get a readable label on a crowded map.
 */
export function spreadOut(space: Space, gap: number): number[] {
  const kept: number[] = [];
  for (let i = 0; i < space.z1.length; i++) {
    const free = kept.every(
      (j) => (space.z1[i] - space.z1[j]) ** 2 + (space.z2[i] - space.z2[j]) ** 2 >= gap * gap,
    );
    if (free) kept.push(i);
  }
  return kept;
}

/** z = mu + sigma * eps, the reparameterization of vae.py, per dimension. */
export function reparameterize(
  mu: readonly number[],
  sigma: readonly number[],
  eps: readonly number[],
): number[] {
  return mu.map((m, i) => m + sigma[i] * eps[i]);
}

/** KL( N(mu, sigma²) || N(0, 1) ) for each latent dimension. */
export function klPerDim(mu: readonly number[], sigma: readonly number[]): number[] {
  return mu.map((m, i) => 0.5 * (m * m + sigma[i] ** 2 - 1 - 2 * Math.log(sigma[i])));
}

/** Cross-entropy between an image and its reconstruction, summed over the pixels, as in vae.py. */
export function reconstructionLoss(rebuilt: ArrayLike<number>, input: ArrayLike<number>): number {
  let loss = 0;
  for (let i = 0; i < input.length; i++) {
    const p = Math.min(1 - 1e-7, Math.max(1e-7, rebuilt[i]));
    loss -= input[i] * Math.log(p) + (1 - input[i]) * Math.log(1 - p);
  }
  return loss;
}
