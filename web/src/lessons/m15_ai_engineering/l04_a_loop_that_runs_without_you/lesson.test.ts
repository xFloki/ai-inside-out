import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { count, LESSON, play, runName, saved, type Closeness, type Night } from './night';

const file = JSON.parse(readFileSync(`public/data/${LESSON}/night.json`, 'utf8'));
const night: Night = file.data ?? file;

describe('the recorded night', () => {
  const closeness: Closeness[] = ['off', 'yesterday', 'yesterday-strict'];
  for (const others of [false, true])
    for (const yesterday of closeness)
      it(`counts as play.py does with ${runName({ others, yesterday })}`, () => {
        for (const attempts of [1, 2, 3])
          for (const breaker of [false, true])
            expect(count(play(night, { others, yesterday, attempts, breaker }))).toEqual(
              night.totals[runName({ others, yesterday })][`${attempts}${breaker ? 'b' : ''}`],
            );
      });

  it('gains nothing from a third attempt, whatever the checks', () => {
    for (const others of [false, true])
      for (const yesterday of closeness) {
        const at = (attempts: number) =>
          count(play(night, { others, yesterday, attempts, breaker: false }));
        expect(at(3).right).toBe(at(2).right);
        expect(at(3).calls).toBeGreaterThan(at(2).calls);
      }
  });
});

it('adds up the minutes', () => {
  const minutes = { byHand: 15, review: 3, mistake: 60 };
  expect(saved({ right: 13, wrong: 2 }, minutes, true)).toBe(150);
  expect(saved({ right: 13, wrong: 2 }, minutes, false)).toBe(105);
  expect(saved({ right: 11, wrong: 0 }, minutes, false)).toBe(165);
});
