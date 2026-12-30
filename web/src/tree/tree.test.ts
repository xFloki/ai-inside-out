import { describe, expect, it } from 'vitest';
import { parseProgress } from '@kit/exercises/progress';
import { parseKnown } from './known';
import { layout, reduce } from './layout';
import { suggest, treeState } from './state';

describe('reduce', () => {
  it('drops a link that a longer path already says', () => {
    expect(reduce({ a: [], b: ['a'], c: ['a', 'b'] })).toEqual({ a: [], b: ['a'], c: ['b'] });
  });
});

describe('layout', () => {
  const graph = {
    a: [],
    b: ['a'],
    c: ['a'],
    d: ['b'],
    e: [],
    f: ['d'],
    g: ['f'],
    h: ['f'],
    i: ['c', 'd'],
  };
  const nodes = Object.keys(graph).map((id) => ({
    id,
    group: 'fgh'.includes(id) ? 'two' : 'one',
    part: 'p',
  }));
  const drawn = layout(nodes, graph, 5);

  it('draws every lesson once, and no two in one place', () => {
    const places = Object.values(drawn.places);
    expect([...drawn.order].sort()).toEqual(Object.keys(graph));
    expect(new Set(places.map((p) => `${p.col}:${p.row}`)).size).toBe(places.length);
    expect(new Set(places.map((p) => p.line)).size).toBe(places.length);
  });
  it('puts a lesson after what it builds on', () => {
    for (const { from, to, inside } of drawn.edges) {
      expect(drawn.places[from].line).toBeLessThan(drawn.places[to].line);
      if (inside) expect(drawn.places[from].col).toBeLessThan(drawn.places[to].col);
    }
  });
  it('hangs a lesson from the last thing it needs, once', () => {
    const near = drawn.edges.filter((edge) => edge.to === 'i');
    expect(near.map((edge) => edge.hangs).sort()).toEqual([false, true]);
  });
  it('starts a new shelf when a module does not fit', () => {
    const [one, two] = drawn.groups;
    expect(two.col).toBe(0);
    expect(two.row).toBeGreaterThan(one.row);
    expect(layout(nodes, graph, 9).groups[1].row).toBe(one.row);
  });
  it('keeps room for a long title', () => {
    const plain = layout(nodes, graph, 20).groups[1].col;
    const long = layout(nodes, graph, 20, { one: 'x'.repeat(11 * plain + 1) });
    expect(long.groups[1].col).toBe(plain + 1);
  });
});

describe('treeState', () => {
  const graph = {
    'm01_x/l01_a': [],
    'm01_x/l02_b': ['m01_x/l01_a'],
    'm01_x/l03_c': ['m01_x/l02_b'],
  };
  const [a, b, c] = Object.keys(graph);
  const data = (lessons: unknown) => parseProgress(JSON.stringify({ v: 1, lessons, tests: {} }));
  const at = '2026-12-29T10:00:00.000Z';

  it('opens the lessons whose needs are done or known', () => {
    const fresh = treeState(graph, data({}), new Set());
    expect([a, b, c].map((id) => fresh[id].glow)).toEqual(['open', 'dim', 'dim']);
    const done = data({ [a]: { seen: at, ids: ['x'], done: { x: at } } });
    const later = treeState(graph, done, new Set(parseKnown(`["${b}"]`)));
    expect([a, b, c].map((id) => later[id].glow)).toEqual(['done', 'known', 'open']);
  });
  it('suggests what is half done before anything new', () => {
    const half = data({ [b]: { seen: at, ids: ['x', 'y'], done: { x: at } } });
    const states = treeState(graph, half, new Set());
    const seen = treeState(graph, data({ [c]: { seen: at, ids: ['x'], done: {} } }), new Set());
    expect(suggest([a, b, c], seen)).toBe(a);
    expect(states[b]).toMatchObject({ glow: 'dim', begun: true, share: 0.5 });
    expect(suggest([a, b, c], states)).toBe(b);
    expect(suggest([a, b, c], treeState(graph, data({}), new Set()))).toBe(a);
    const all = new Set(parseKnown(JSON.stringify([a, b, c])));
    expect(suggest([a, b, c], treeState(graph, data({}), all))).toBeUndefined();
  });
});

describe('optional lessons', () => {
  const graph = { 'm01_x/l01_a': [], 'm01_x/l02_b': [], 'm01_x/l03_extra': [] };
  const [a, b, extra] = Object.keys(graph);
  const order = [extra, a, b];
  const next = (known: string[], lessons: unknown = {}) => {
    const data = parseProgress(JSON.stringify({ v: 1, lessons, tests: {} }));
    const states = treeState(graph, data, new Set(parseKnown(JSON.stringify(known))));
    return suggest(order, states, (id) => id === extra);
  };

  it('are suggested after every main lesson, or when they are half done', () => {
    expect(next([])).toBe(a);
    expect(next([a])).toBe(b);
    expect(next([a, b])).toBe(extra);
    const at = '2026-12-29T10:00:00.000Z';
    expect(next([], { [extra]: { seen: at, ids: ['x', 'y'], done: { x: at } } })).toBe(extra);
  });
});

describe('parseKnown', () => {
  it('drops anything malformed and ignores lesson numbers', () => {
    for (const raw of [null, '', '{', '{}', '3']) expect(parseKnown(raw)).toEqual([]);
    expect(parseKnown('["m01_x/l01_a", 4, "m01_x/l07_a"]')).toEqual(['m01_x/a']);
  });
});
