import { describe, expect, it } from 'vitest';
import { nearestCheckpoint, splitKnown, stageOf, windowLoss, type Checkpoint } from './training';

const checkpoint = (step: number, val_loss: number, word_rate: number): Checkpoint => ({
  step,
  val_loss,
  word_rate,
  train_loss: val_loss,
  sample: '',
  known_spans: [],
  window_probs: [],
  probs: [],
});

describe('nearestCheckpoint', () => {
  const checkpoints = [{ step: 0 }, { step: 10 }, { step: 100 }, { step: 1000 }];
  it('snaps a step to the closest checkpoint', () => {
    expect(nearestCheckpoint(checkpoints, 4)).toBe(0);
    expect(nearestCheckpoint(checkpoints, 6)).toBe(1);
    expect(nearestCheckpoint(checkpoints, 700)).toBe(3);
    expect(nearestCheckpoint(checkpoints, 5000)).toBe(3);
  });
});

describe('splitKnown', () => {
  it('cuts a sample into known words and the rest, losing nothing', () => {
    const runs = splitKnown('The xq cat.', [
      [0, 3],
      [7, 10],
    ]);
    expect(runs).toEqual([
      { text: 'The', known: true },
      { text: ' xq ', known: false },
      { text: 'cat', known: true },
      { text: '.', known: false },
    ]);
    expect(runs.map((run) => run.text).join('')).toBe('The xq cat.');
  });
  it('handles a sample with no known word', () => {
    expect(splitKnown('zzz', [])).toEqual([{ text: 'zzz', known: false }]);
  });
});

describe('windowLoss', () => {
  it('is ln(65) when every character gets 1/65', () => {
    expect(windowLoss(Array(9).fill(1 / 65))).toBeCloseTo(Math.log(65), 10);
  });
  it('is the mean of −ln p', () => {
    expect(windowLoss([0.5, 0.25])).toBeCloseTo((Math.log(2) + Math.log(4)) / 2, 10);
  });
});

describe('stageOf', () => {
  const baselines = { uniform: 4.17, unigram: 3.35, bigram: 2.48 };
  it('follows the loss past each landmark', () => {
    expect(stageOf(checkpoint(0, 4.16, 0.05), baselines)).toBe('random');
    expect(stageOf(checkpoint(10, 3.78, 0.1), baselines)).toBe('frequencies');
    expect(stageOf(checkpoint(50, 2.69, 0.3), baselines)).toBe('pairs');
    expect(stageOf(checkpoint(300, 2.17, 0.43), baselines)).toBe('words');
    expect(stageOf(checkpoint(3000, 1.62, 0.87), baselines)).toBe('fluent');
  });
});
