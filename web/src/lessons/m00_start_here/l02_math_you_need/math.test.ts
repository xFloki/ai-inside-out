import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cosine, dot, softmax } from '@core/math';
import { angleDegrees, type Vec2 } from '../_shared/linalg';
import { height, slope, stepDown } from './valley';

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

describe('the page computes what Python exported', () => {
  it('dot product, cosine and angle of the two arrows', () => {
    const v = load('vectors');
    const [a, b] = [v.a as Vec2, v.b as Vec2];
    expect(dot(a, b)).toBeCloseTo(v.dot, 5);
    expect(cosine(a, b)).toBeCloseTo(v.cosine, 5);
    expect(angleDegrees(a, b)).toBeCloseTo(v.angle_degrees, 3);
  });

  it('ten steps down the valley', () => {
    const walk = load('slope');
    walk.x.forEach((x: number, i: number) => {
      expect(height(x)).toBeCloseTo(walk.height[i], 4);
      expect(slope(x)).toBeCloseTo(walk.slope[i], 4);
      if (i + 1 < walk.x.length) expect(stepDown(x)).toBeCloseTo(walk.x[i + 1], 4);
    });
  });

  it('logits to probabilities', () => {
    const { logits, probs } = load('distribution');
    softmax(logits).forEach((p, i) => expect(p).toBeCloseTo(probs[i], 5));
  });
});
