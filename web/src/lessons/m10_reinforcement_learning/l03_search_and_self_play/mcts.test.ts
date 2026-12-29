import { readFileSync } from 'node:fs';
import { createRng } from '@core/rng';
import { describe, expect, it } from 'vitest';
import { EMPTY, bestMove, grow, newNode, perfectValue, play, simulate, statsAt } from './mcts';

const { data } = JSON.parse(
  readFileSync(
    new URL(
      '../../../../public/data/m10_reinforcement_learning/l03_search_and_self_play/tree.json',
      import.meta.url,
    ),
    'utf8',
  ),
);

describe('tree search in the browser', () => {
  const growth = grow(data.board, data.simulations, createRng(data.seed), data.c);

  it('grows the same tree as Python', () => {
    const boards = growth.traces.map(({ path }) => path.reduce(play, data.board as string));
    expect(boards).toEqual(data.added);
    const { moves } = statsAt(growth, data.simulations);
    for (const expected of data.moves) {
      const got = moves.find((m) => m.move === expected.move)!;
      expect(got.visits).toBe(expected.visits);
      expect(got.average).toBeCloseTo(expected.average, 8);
    }
  });

  it('adds one node at a time and counts every simulation once', () => {
    const { visits, moves } = statsAt(growth, 60);
    expect(visits[0]).toBe(60);
    expect(moves.reduce((total, m) => total + m.visits, 0)).toBe(60);
    expect(growth.nodes.every((n) => n.x >= 0 && n.x <= 1)).toBe(true);
  });

  it('knows the truth about the trap', () => {
    for (const [move, value] of Object.entries(data.truth)) {
      expect(-perfectValue(play(data.board, Number(move))) + 0).toBe(value);
    }
    expect(perfectValue(EMPTY)).toBe(0);
  });

  it('takes a win that is on the board', () => {
    const root = newNode('XX.OO....');
    const rng = createRng(1);
    for (let i = 0; i < 200; i++) simulate(root, rng, 1.4);
    expect(bestMove(root)).toBe(2);
  });
});
