import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { allLessons, curriculum, lessonCount } from '@/data/curriculum';
import { mainStops, routes } from '@/routes/routes';
import { around } from './order';

const list = ['a1', 'a2', 'a3?', 'a4?', 'b1', 'b2?'].map((name) => ({
  id: name,
  module: name[0],
  optional: name.endsWith('?'),
}));
const walk = (id: string) => {
  const { prev, next, extras } = around(
    list,
    list.findIndex((l) => l.id === id),
  );
  return [prev?.id, next?.id, extras.map((l) => l.id)];
};

describe('around', () => {
  it('passes the optional lessons by, and offers them at the end of the module', () => {
    expect(walk('a1')).toEqual([undefined, 'a2', []]);
    expect(walk('a2')).toEqual(['a1', 'b1', ['a3?', 'a4?']]);
    expect(walk('b1')).toEqual(['a2', undefined, ['b2?']]);
  });
  it('goes through the optional ones and back to the course', () => {
    expect(walk('a3?')).toEqual(['a2', 'a4?', []]);
    expect(walk('a4?')).toEqual(['a3?', 'b1', []]);
    expect(walk('b2?')).toEqual(['b1', undefined, []]);
  });
  it('knows nothing about a lesson that is not there', () => {
    expect(around(list, -1)).toEqual({ extras: [] });
  });
});

describe('optional lessons of the course', () => {
  const optional = new Set(allLessons.filter((l) => l.optional).map((l) => l.id));
  it('are not counted', () => {
    expect(lessonCount).toBe(allLessons.length - optional.size);
  });
  it('sit last in a module that has main lessons too', () => {
    for (const { id, lessons } of curriculum) {
      const flags = lessons.map((l) => l.optional);
      expect(flags, id).toEqual([...flags].sort((a, b) => Number(a) - Number(b)));
      expect(flags[0], id).toBe(false);
    }
  });
  it('are never needed by a main lesson or a route', () => {
    for (const { lesson } of routes.flatMap(mainStops)) expect(optional).not.toContain(lesson);
    for (const { id } of allLessons.filter((l) => !l.optional)) {
      let page = '';
      try {
        page = readFileSync(new URL(`../content/lessons/${id}.mdx`, import.meta.url), 'utf8');
      } catch {
        continue; // Planned, not written yet.
      }
      const needs = page.split('---')[1].match(/prerequisites:([\s\S]*?)(?=\n\w+:|$)/)?.[1] ?? '';
      for (const need of needs.match(/m\d\d_\w+\/[lc]\d\d_\w+/g) ?? []) {
        expect(optional, `${id} needs ${need}`).not.toContain(need);
      }
    }
  });
});
