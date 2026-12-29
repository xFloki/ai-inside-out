import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { curriculum } from '@/data/curriculum';
import { ancestors, children } from './graph';
import { parts, START } from './roadmap';

const page = (id: string) => new URL(`../content/lessons/${id}.mdx`, import.meta.url);
const planned = parts.flatMap((p) => p.modules.flatMap((m) => m.planned ?? []));

describe('roadmap', () => {
  it('has every module once, except the capstones, which are projects', () => {
    const ids = parts.flatMap((p) => p.modules.map((m) => m.id));
    expect(new Set(ids).size).toBe(ids.length);
    const missing = curriculum.map((m) => m.id).filter((id) => !ids.includes(id));
    expect(missing).toEqual(['m13_capstones']);
  });

  it('plans things with unique ids that build on real lessons', () => {
    expect(new Set(planned.map((i) => i.id)).size).toBe(planned.length);
    for (const item of planned) {
      for (const need of [
        ...item.needs,
        ...(item.after && item.after !== START ? [item.after] : []),
      ]) {
        expect(existsSync(page(need)), `${item.id} -> ${need}`).toBe(true);
      }
    }
  });

  it('never asks for a lesson that comes later in its part', () => {
    const order = parts.flatMap((p) => [
      ...p.modules.flatMap(
        (m) => curriculum.find((c) => c.id === m.id)?.lessons.map((l) => l.id) ?? [],
      ),
      ...p.projects,
    ]);
    const at = new Map(order.map((id, i) => [id, i]));
    for (const id of order) {
      if (!existsSync(page(id))) continue;
      const head = readFileSync(page(id), 'utf8').split('---')[1];
      const needs = head.match(/prerequisites:([\s\S]*?)(?=\n\w+:|$)/)?.[1] ?? '';
      for (const need of needs.match(/m\d\d_\w+\/[lc]\d\d_\w+/g) ?? []) {
        expect(at.get(need), `${id} needs ${need}`).toBeLessThan(at.get(id) as number);
      }
    }
  });
});

describe('graph', () => {
  const graph = { a: [], b: ['a'], c: ['b'], d: ['a', 'c'] };
  it('follows what a lesson builds on, all the way down', () => {
    expect([...ancestors(graph, 'd')].sort()).toEqual(['a', 'b', 'c']);
    expect(ancestors(graph, 'a').size).toBe(0);
  });
  it('finds only direct followers, and survives a loop', () => {
    expect(children(graph, 'a')).toEqual(['b', 'd']);
    expect([...ancestors({ x: ['y'], y: ['x'] }, 'x')]).toEqual(['y']);
  });
});
