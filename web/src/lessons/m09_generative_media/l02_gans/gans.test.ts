import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { pointsAt, xyGame, type Runs } from './gans';

const file = new URL(
  '../../../../public/data/m09_generative_media/l02_gans/runs.json',
  import.meta.url,
);
const { data } = JSON.parse(readFileSync(file, 'utf8')) as { data: Runs };

describe('xyGame', () => {
  it.each([
    ['simultaneous', false, 0],
    ['alternating', true, 0],
    ['penalized', false, 1],
    ['alternating_penalized', true, 1],
  ] as const)('follows the exported path: %s', (key, alternating, penalty) => {
    const expected = data.xy_game[key];
    const lr = data.xy_game.path_lr;
    const path = xyGame(1, 1, { lr, steps: 40, alternating, penalty });
    expect(path).toHaveLength(expected.length);
    path.forEach(([x, y], i) => {
      expect(x).toBeCloseTo(expected[i][0], 3);
      expect(y).toBeCloseTo(expected[i][1], 3);
    });
  });
});

describe('pointsAt', () => {
  // Two frames of one point, stored times 10.
  const stored = [0, 10, 20, 30];
  it('reads a frame', () => {
    expect([...pointsAt(stored, 1, 1, 2, 10)]).toEqual([2, 3]);
  });
  it('blends between frames and stops at the last one', () => {
    expect([...pointsAt(stored, 0.5, 1, 2, 10)]).toEqual([1, 2]);
    expect([...pointsAt(stored, 5, 1, 2, 10)]).toEqual([2, 3]);
  });
});
