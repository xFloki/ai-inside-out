import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  checkpoints,
  follow,
  majorityVote,
  move,
  tally,
  tokensWritten,
  type BudgetData,
  type ExamplesData,
} from './budget';

// The files the Python export wrote.
const DATA = new URL('../../../../public/data/m05_llms/l05_reasoning/', import.meta.url);
const read = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(name, DATA), 'utf8')).data as T;

describe('the shell game', () => {
  it('follows the ball through the example worked on the page', () => {
    expect(move(2, [1, 2])).toBe(1);
    expect(move(1, [2, 4])).toBe(1);
    expect(
      follow(2, [
        [1, 2],
        [2, 4],
        [1, 3],
        [4, 5],
      ]),
    ).toEqual([1, 1, 3, 3]);
  });

  it('agrees with the positions Python exported for every example', () => {
    const { examples } = read<ExamplesData>('examples.json');
    expect(examples.length).toBeGreaterThan(0);
    for (const example of examples) {
      expect(follow(example.start, example.swaps)).toEqual(example.positions);
    }
  });
});

describe('budgets and votes', () => {
  it('places the written tokens on the right swaps', () => {
    expect(checkpoints(12, 12)).toEqual([12]);
    expect(checkpoints(4, 12)).toEqual([4, 8, 12]);
    expect(checkpoints(1, 12)).toHaveLength(12);
  });

  it('every exported chain has one token per checkpoint', () => {
    const { examples, strides } = read<ExamplesData>('examples.json');
    for (const [thinking, stride] of Object.entries(strides)) {
      const chains = examples[0].chains[thinking];
      expect(chains.greedy).toHaveLength(checkpoints(stride, 12).length);
      expect(chains.greedy).toHaveLength(Number(thinking) + 1);
      expect(chains.confidence).toHaveLength(chains.greedy.length);
      for (const chain of chains.sampled) expect(chain).toHaveLength(chains.greedy.length);
    }
  });

  it('votes like reasoning.py', () => {
    expect(majorityVote([3, 1, 3, 2, 3])).toBe(3);
    expect(majorityVote([4, 2, 2, 4])).toBe(4);
    expect(tally([3, 1, 3, 2, 3], 5)).toEqual([0, 1, 1, 3, 0, 0]);
    expect(tokensWritten(0, 1)).toBe(1);
    expect(tokensWritten(2, 9)).toBe(27);
  });

  it('the exported accuracies tell the story of the page', () => {
    const budget = read<BudgetData>('budget.json');
    const thinking = budget.budgets.map((b) => b.thinking_tokens);
    expect(thinking).toEqual([0, 1, 2, 3, 5, 11]);
    const deep = budget.budgets.map((b) => b.greedy['3']);
    expect(deep[0]).toBeLessThan(0.3);
    expect(deep[5]).toBeGreaterThan(0.99);
    expect(budget.voters).toContain(9);
  });
});
