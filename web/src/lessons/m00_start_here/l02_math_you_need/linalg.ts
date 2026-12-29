/**
 * The 2D arithmetic behind the playground, mirroring
 * lessons/m00_start_here/l02_math_you_need/vectors.py and matrices.py.
 * linalg.test.ts checks every function against the values Python exported.
 */
import { clamp, cosine, dot, lerp } from '@core/math';

export type Vec2 = [number, number];
/** A 2×2 matrix as rows: [[a, b], [c, d]]. Its columns are (a, c) and (b, d). */
export type Mat2 = [Vec2, Vec2];

export const IDENTITY: Mat2 = [
  [1, 0],
  [0, 1],
];

/** Angle between two vectors in degrees, 0 to 180. Zero vectors give 0. */
export function angleDegrees(a: Vec2, b: Vec2): number {
  return (Math.acos(clamp(cosine(a, b), -1, 1)) * 180) / Math.PI;
}

/** The shadow of `a` on the line through `onto`. */
export function project(a: Vec2, onto: Vec2): Vec2 {
  const length2 = dot(onto, onto);
  if (length2 === 0) return [0, 0];
  const k = dot(a, onto) / length2;
  return [k * onto[0], k * onto[1]];
}

/** Matrix times vector, as "v[0] of the first column plus v[1] of the second". */
export function apply(m: Mat2, v: Vec2): Vec2 {
  return [v[0] * m[0][0] + v[1] * m[0][1], v[0] * m[1][0] + v[1] * m[1][1]];
}

/** How much the matrix scales areas; negative when it flips the plane. */
export function determinant(m: Mat2): number {
  return m[0][0] * m[1][1] - m[0][1] * m[1][0];
}

export const columnOf = (m: Mat2, j: 0 | 1): Vec2 => [m[0][j], m[1][j]];

export function fromColumns(first: Vec2, second: Vec2): Mat2 {
  return [
    [first[0], second[0]],
    [first[1], second[1]],
  ];
}

/** Entry-by-entry blend from the identity (t = 0) to m (t = 1): the transformation "happening". */
export function blendFromIdentity(m: Mat2, t: number): Mat2 {
  return [
    [lerp(1, m[0][0], t), lerp(0, m[0][1], t)],
    [lerp(0, m[1][0], t), lerp(1, m[1][1], t)],
  ];
}

/** Rounds to the playground's snap step, so dragged vectors land on readable numbers. */
export function snap(value: number, step = 0.25): number {
  return Math.round(value / step) * step;
}
