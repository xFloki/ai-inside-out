import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cosine, dot, norm, softmax } from '@core/math';
import { curve, curveDerivative, secantSlope } from './calculus';
import {
  angleDegrees,
  apply,
  blendFromIdentity,
  determinant,
  fromColumns,
  IDENTITY,
  project,
  snap,
  type Mat2,
  type Vec2,
} from './linalg';

// The data Python exported for this lesson (web/public/data/m00_start_here/l02_math_you_need/).
const load = (name: string) =>
  JSON.parse(
    readFileSync(
      new URL(
        `../../../../public/data/m00_start_here/l02_math_you_need/${name}.json`,
        import.meta.url,
      ),
      'utf8',
    ),
  ).data;

describe('the playground arithmetic matches the Python export', () => {
  const playground = load('playground');
  const a = playground.vectors.a as Vec2;
  const b = playground.vectors.b as Vec2;

  it('dot product, lengths, cosine and angle', () => {
    expect(dot(a, b)).toBeCloseTo(playground.vectors.dot, 5);
    expect(norm(a)).toBeCloseTo(playground.vectors.norm_a, 5);
    expect(norm(b)).toBeCloseTo(playground.vectors.norm_b, 5);
    expect(cosine(a, b)).toBeCloseTo(playground.vectors.cosine, 5);
    expect(angleDegrees(a, b)).toBeCloseTo(playground.vectors.angle_degrees, 3);
  });

  it('projection', () => {
    const shadow = project(a, b);
    expect(shadow[0]).toBeCloseTo(playground.vectors.projection_of_a_onto_b[0], 5);
    expect(shadow[1]).toBeCloseTo(playground.vectors.projection_of_a_onto_b[1], 5);
    expect(project(a, [0, 0])).toEqual([0, 0]);
  });

  it('every preset: determinant and where the probe lands', () => {
    for (const preset of playground.presets) {
      const m = preset.matrix as Mat2;
      expect(determinant(m)).toBeCloseTo(preset.determinant, 5);
      const image = apply(m, playground.probe as Vec2);
      expect(image[0]).toBeCloseTo(preset.probe_image[0], 5);
      expect(image[1]).toBeCloseTo(preset.probe_image[1], 5);
    }
  });
});

describe('matrix helpers', () => {
  it('columns are where the basis vectors land', () => {
    const m = fromColumns([2, 1], [-1, 3]);
    expect(apply(m, [1, 0])).toEqual([2, 1]);
    expect(apply(m, [0, 1])).toEqual([-1, 3]);
    expect(apply(m, [1, 2])).toEqual([0, 7]);
  });

  it('blends from the identity to the matrix', () => {
    const shear: Mat2 = [
      [1, 1],
      [0, 1],
    ];
    expect(blendFromIdentity(shear, 0)).toEqual(IDENTITY);
    expect(blendFromIdentity(shear, 1)).toEqual(shear);
    expect(blendFromIdentity(shear, 0.5)).toEqual([
      [1, 0.5],
      [0, 1],
    ]);
  });

  it('a rotation stays a rotation and a stretch keeps its area on the way', () => {
    const quarterTurn: Mat2 = [
      [0, -1],
      [1, 0],
    ];
    const half = blendFromIdentity(quarterTurn, 0.5);
    expect(half[0][0]).toBeCloseTo(Math.SQRT1_2, 9);
    expect(half[1][0]).toBeCloseTo(Math.SQRT1_2, 9);
    expect(determinant(half)).toBeCloseTo(1, 9);
    expect(blendFromIdentity(quarterTurn, 1)).toEqual(quarterTurn);

    const stretch: Mat2 = [
      [2, 0],
      [0, 0.5],
    ];
    for (const t of [0.25, 0.5, 0.75]) {
      expect(determinant(blendFromIdentity(stretch, t))).toBeCloseTo(1, 9);
    }
    expect(blendFromIdentity(stretch, 0.5)[0][0]).toBeCloseTo(Math.SQRT2, 9);
  });

  it('snaps to a quarter', () => {
    expect(snap(1.13)).toBe(1.25);
    expect(snap(-0.1)).toBe(-0);
    expect(snap(2.4, 0.5)).toBe(2.5);
  });
});

describe('the derivative figure matches the Python export', () => {
  const derivative = load('derivative');
  it('curve and exact slope on the exported grid', () => {
    derivative.x.forEach((x: number, i: number) => {
      expect(curve(x)).toBeCloseTo(derivative.f[i], 4);
      expect(curveDerivative(x)).toBeCloseTo(derivative.slope[i], 4);
    });
  });
  it('secant slopes shrink toward the exact slope', () => {
    const { at, h, slope, exact } = derivative.secant;
    h.forEach((step: number, i: number) => expect(secantSlope(at, step)).toBeCloseTo(slope[i], 3));
    expect(curveDerivative(at)).toBe(exact);
  });
});

describe('the distribution figure matches the Python export', () => {
  const distribution = load('distribution');
  it('softmax of the exported logits gives the exported probabilities', () => {
    softmax(distribution.logits).forEach((p, i) => expect(p).toBeCloseTo(distribution.probs[i], 5));
  });
});
