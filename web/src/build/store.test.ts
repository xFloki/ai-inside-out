import { expect, it } from 'vitest';
import { parseSaved } from './store';

it('keeps what has the right shape and drops the rest', () => {
  const steps = ['1', '2'];
  const empty = { text: {}, done: [], passed: {}, at: null };
  for (const raw of [null, '', '{', '3', '[]', '{"text":4,"done":"1","at":9}'])
    expect(parseSaved(raw, steps), String(raw)).toEqual(empty);
  expect(
    parseSaved(
      '{"text":{"1":"a","2":5,"9":"z"},"done":["2","9"],"passed":{"2":"b","9":"c"},"at":"2"}',
      steps,
    ),
  ).toEqual({
    text: { '1': 'a' },
    done: ['2'],
    passed: { '2': 'b' },
    at: '2',
  });
});
