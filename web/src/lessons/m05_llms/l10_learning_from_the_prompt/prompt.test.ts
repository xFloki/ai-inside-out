import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { LESSON, mean, promptLines, withHoles, type CopyFile, type Gpt2File } from './prompt';

const load = <T>(name: string): T =>
  JSON.parse(readFileSync(`public/data/${LESSON}/${name}.json`, 'utf8')).data as T;

describe('the pictures of the lesson', () => {
  it('takes heads out without touching the exported scores', () => {
    const scores = [
      [0.1, 0.9],
      [0.3, 0.2],
    ];
    expect(withHoles(scores, [[0, 1]])).toEqual([
      [0.1, NaN],
      [0.3, 0.2],
    ]);
    expect(scores[0][1]).toBe(0.9);
  });

  it('separates the examples from the word to sort', () => {
    expect(promptLines('dog: blick\nsaw: wug\ncat:')).toEqual({
      examples: ['dog: blick', 'saw: wug'],
      question: 'cat:',
    });
    expect(promptLines('cat:')).toEqual({ examples: [], question: 'cat:' });
  });
});

describe('what the page says about the exported data', () => {
  const copy = load<CopyFile>('copy');
  const gpt2 = load<Gpt2File>('gpt2');

  it('has the two-layer model right and the one-layer model stuck', () => {
    expect(copy.two_layers.at(-1)!.repeat_accuracy).toBeGreaterThan(0.9);
    expect(copy.one_layer.at(-1)!.repeat_accuracy).toBeLessThan(0.3);
  });

  it('continues the example from the second copy on', () => {
    const last = copy.two_layers.at(-1)!;
    const next = [...copy.example].slice(1);
    for (let i = copy.period; i < next.length; i++) expect(last.guess[i]).toBe(next[i]);
  });

  it('breaks when the copying heads are off, not when others are', () => {
    const eight = gpt2.heads_off.indexOf(8);
    expect(gpt2.off_best[eight].second_right).toBeLessThan(0.2);
    expect(mean(gpt2.off_random.map((row) => row[eight].second_right))).toBeGreaterThan(0.9);
  });
});
