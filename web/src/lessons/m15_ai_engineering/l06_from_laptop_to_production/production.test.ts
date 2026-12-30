import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  LESSON,
  firstAlarm,
  median,
  recentShare,
  swapAfter,
  type Gates,
  type Live,
} from './production';

const read = <T>(name: string): T =>
  unwrapData<T>(
    JSON.parse(
      readFileSync(
        new URL(`../../../../public/data/${LESSON}/${name}.json`, import.meta.url),
        'utf8',
      ),
    ),
  ).data;
const live = read<Live>('live');
const gates = read<Gates>('gates');
const bad = live.notes.map((note) => note.problem !== null);

describe('the alarm', () => {
  it('matches Python for every window and limit', () => {
    for (const { window, limit, at } of live.alarms) {
      expect(firstAlarm(bad, window, limit)).toBe(at);
    }
    recentShare(bad, live.window).forEach((share, i) => {
      if (share === null) expect(live.shares[i]).toBeNull();
      else expect(share).toBeCloseTo(live.shares[i]!, 4);
    });
  });

  it('stays quiet for the first model', () => {
    const swap = swapAfter(live.notes);
    expect(swap).toBe(120);
    expect(bad.slice(0, swap)).not.toContain(true);
  });
});

describe('what the page says about the day', () => {
  it('the second model is faster and gets fewer right', () => {
    const [before, after] = [live.notes.slice(0, 120), live.notes.slice(120)];
    expect(median(before.map((n) => n.ms))).toBe(1033.5);
    expect(median(after.map((n) => n.ms))).toBe(507.5);
    expect(before.filter((n) => n.right)).toHaveLength(106);
    expect(after.filter((n) => n.right)).toHaveLength(61);
    expect(after.filter((n) => !n.right && n.problem === null)).toHaveLength(30);
  });

  it('the changes that fail stop where the page says', () => {
    const stops = Object.values(gates.changes).map(
      (results) => Object.entries(results).find(([, result]) => !result.passed)?.[0],
    );
    expect(stops.filter(Boolean)).toEqual(['tests', 'container', 'answers', 'answers']);
  });
});
