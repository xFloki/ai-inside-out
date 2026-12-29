import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseProgress } from '@kit/exercises/progress';
import { parseFollowing, resumeAt } from './following';
import { mainStops, routes } from './routes';
import { lessonTime, proseWords, timeLabel } from './time';

describe('routes', () => {
  it('point at lessons that exist, each once', () => {
    for (const route of routes) {
      const ids = route.parts.flatMap((part) => part.stops.map((stop) => stop.lesson));
      expect(new Set(ids).size).toBe(ids.length);
      for (const id of [...ids, ...route.next.map((n) => n.lesson)]) {
        expect(existsSync(new URL(`../content/lessons/${id}.mdx`, import.meta.url)), id).toBe(true);
      }
    }
  });
});

describe('resumeAt', () => {
  const stops = ['a', 'b', 'c'];
  const lesson = (done: number) => ({
    seen: '2026',
    ids: ['x', 'y'],
    done: Object.fromEntries(['x', 'y'].slice(0, done).map((id) => [id, '2026'])),
  });
  const progress = (lessons: Record<string, unknown>) =>
    parseProgress(JSON.stringify({ v: 1, lessons, tests: {} }));

  it('starts at the first stop', () => {
    expect(resumeAt(stops, progress({}), undefined)).toBe('a');
  });
  it('stays at a stop that is half done and leaves one that is done', () => {
    expect(resumeAt(stops, progress({ b: lesson(1) }), 'b')).toBe('b');
    expect(resumeAt(stops, progress({ b: lesson(2) }), 'b')).toBe('c');
  });
  it('ends after the last stop, even if something was skipped', () => {
    expect(resumeAt(stops, progress({ b: lesson(2), c: lesson(2) }), 'c')).toBeUndefined();
  });
  it('finishes the warm-up before the first stop', () => {
    const all = ['w1', 'w2', ...stops];
    expect(resumeAt(stops, progress({ w1: lesson(1) }), 'w1', all)).toBe('w1');
    expect(resumeAt(stops, progress({ w1: lesson(2) }), 'w1', all)).toBe('w2');
    expect(resumeAt(stops, progress({ w2: lesson(2) }), 'w2', all)).toBe('a');
  });
  it('ignores a last stop that is not on the route', () => {
    expect(resumeAt(stops, progress({}), 'zzz')).toBe('a');
  });
  it('keeps the place and the ticks when lessons are renumbered', () => {
    const place = parseFollowing('{"id":"r","at":{"r":"m06_x/l04_tool_use"}}').at.r;
    const now = ['m06_x/l03_tool_use', 'm06_x/l04_context'];
    expect(resumeAt(now, progress({}), place)).toBe(now[0]);
    expect(resumeAt(now, progress({ 'm06_x/l04_tool_use': lesson(2) }), place)).toBe(now[1]);
  });
});

describe('parseFollowing', () => {
  it('drops anything malformed', () => {
    for (const raw of [null, '', '{', '3', '[]', '{"id":7}']) {
      expect(parseFollowing(raw)).toEqual({ at: {} });
    }
    expect(parseFollowing('{"id":"r","at":4}')).toEqual({ id: 'r', at: {} });
    expect(parseFollowing('{"id":"r","at":{"r":"a","s":4}}')).toEqual({ id: 'r', at: { r: 'a' } });
  });
});

describe('time', () => {
  it('counts prose, not markup, props or code', () => {
    const body = [
      "import X from 'x';",
      'Three plain words.',
      '<Quiz client:visible options={[{ text: "not counted" }]} />',
      '```python\nnot = counted\n```',
      'And <strong>four more words</strong>.',
    ].join('\n\n');
    expect(proseWords(body)).toBe(7);
  });
  it('adds listings and exercises to the full time only', () => {
    const page = 'word '.repeat(1500) + '<Lab client:visible />';
    const base = lessonTime(page);
    expect(base.play).toBeCloseTo(14);
    expect(base.full).toBe(base.play);
    const more = lessonTime(`${page}<CodeFromRepo /><Exercise title="x" difficulty="stretch">`);
    expect(more.play).toBeCloseTo(14);
    expect(more.full).toBeCloseTo(57);
  });
  it('labels without false precision', () => {
    expect([23, 58, 62, 100, 400].map(timeLabel)).toEqual([
      '25 min',
      '1 h',
      '1 h',
      '1 h 40 min',
      '7 h',
    ]);
  });
  it('keeps every route shorter than a working week', () => {
    for (const route of routes) expect(mainStops(route).length).toBeLessThanOrEqual(10);
  });
});
