import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  corridor,
  greedyPath,
  outcomeBlocks,
  tableAt,
  tileAt,
  train,
  type World,
} from './qlearning';

const { data } = JSON.parse(
  readFileSync(
    new URL(
      '../../../../public/data/m10_reinforcement_learning/l01_q_learning/run.json',
      import.meta.url,
    ),
    'utf8',
  ),
);
const world: World = data;

describe('Q-learning in the browser', () => {
  const run = train(world, data, [1, 400]);

  it('plays the same 400 games as the Python run', () => {
    expect(run.returns).toEqual(data.returns);
    expect(run.lengths).toEqual(data.lengths);
    run.q.forEach((row, s) => row.forEach((v, a) => expect(v).toBeCloseTo(data.q[s][a], 6)));
    expect(greedyPath(world, run.q)).toEqual(data.greedy_path);
  });

  it('rebuilds the table at the end of a recorded game', () => {
    const last = run.games[1];
    expect(tableAt(last, last.moves.length)).toEqual(run.q);
    expect(run.games[0].q.flat().every((v) => v === 0)).toBe(true);
  });

  it('an impatient agent that explores still walks to the small chest', () => {
    const hasty = train(world, { ...data, gamma: 0.5 }, []);
    expect(tileAt(world, greedyPath(world, hasty.q).at(-1)!)).toBe('c');
  });

  it('counts every game once', () => {
    const blocks = outcomeBlocks(world, run.returns, 10);
    expect(blocks).toHaveLength(40);
    expect(blocks.flatMap((b) => Object.values(b)).reduce((a, b) => a + b)).toBe(400);
  });
});

it('corridor matches the worked example', () => {
  expect(corridor(1)).toEqual([0, 0, 5]);
  expect(corridor(3)[0]).toBeCloseTo(1.0125, 9);
  expect(corridor(200).map((v) => +v.toFixed(3))).toEqual([8.1, 9, 10]);
});
