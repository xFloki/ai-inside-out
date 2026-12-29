import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  mixColor,
  parseColor,
  period,
  scoreByOffset,
  type RopeFile,
  type SinusoidalFile,
} from './position';

const dir = new URL('../../../../public/data/m04_transformer/l03_position/', import.meta.url);
const json = <T>(name: string) =>
  unwrapData<T>(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))).data;
const rope = json<RopeFile>('rope.json');
const sinusoidal = json<SinusoidalFile>('sinusoidal.json');

describe('exported sinusoidal encoding', () => {
  it('stores each pair as (sin, cos) of position times frequency', () => {
    const p = 7;
    sinusoidal.frequencies.forEach((frequency, pair) => {
      expect(sinusoidal.encoding[p][2 * pair]).toBeCloseTo(Math.sin(p * frequency), 3);
      expect(sinusoidal.encoding[p][2 * pair + 1]).toBeCloseTo(Math.cos(p * frequency), 3);
    });
  });

  it('has a fastest pair that turns once every 2π positions', () => {
    expect(period(sinusoidal.frequencies[0])).toBeCloseTo(6.283, 3);
  });
});

describe('exported RoPE table', () => {
  it('rotates each pair of the query by position times frequency', () => {
    const p = 5;
    rope.frequencies.forEach((frequency, pair) => {
      const [x, y] = [rope.q[2 * pair], rope.q[2 * pair + 1]];
      const angle = p * frequency;
      expect(rope.q_rotated[p][2 * pair]).toBeCloseTo(x * Math.cos(angle) - y * Math.sin(angle), 2);
      expect(rope.q_rotated[p][2 * pair + 1]).toBeCloseTo(
        x * Math.sin(angle) + y * Math.cos(angle),
        2,
      );
    });
  });

  it('gives the same score for the same offset', () => {
    expect(rope.scores[9][4]).toBeCloseTo(rope.scores[30][25], 2);
    expect(rope.scores[9][8]).toBeCloseTo(4, 2);
    expect(rope.scores[9][8]).toBeGreaterThan(rope.scores[9][4] + 1);
  });
});

describe('scoreByOffset', () => {
  it('covers every offset once, with offset 0 in the middle', () => {
    const curve = scoreByOffset(rope.scores);
    expect(curve).toHaveLength(2 * rope.n_positions - 1);
    expect(curve[rope.n_positions - 1]).toEqual({ offset: 0, score: rope.scores[0][0] });
    expect(curve.find((c) => c.offset === 5)!.score).toBeCloseTo(rope.scores[12][7], 2);
    expect(curve.find((c) => c.offset === -3)!.score).toBeCloseTo(rope.scores[4][7], 2);
  });
});

describe('colors', () => {
  it('parses the two notations used by the tokens and mixes them', () => {
    expect(parseColor('#6de5f6')).toEqual([109, 229, 246]);
    expect(parseColor('rgb(14 21 25)')).toEqual([14, 21, 25]);
    expect(mixColor([0, 0, 0], [100, 200, 50], 0.5)).toEqual([50, 100, 25]);
  });
});
