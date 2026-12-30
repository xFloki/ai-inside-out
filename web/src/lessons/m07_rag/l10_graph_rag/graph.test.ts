import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  KINDS,
  METHODS,
  markQuote,
  total,
  visitsAt,
  type MethodsData,
  type WalksData,
} from './graph';

const load = <T>(name: string): T =>
  JSON.parse(
    readFileSync(
      new URL(`../../../../public/data/m07_rag/l10_graph_rag/${name}.json`, import.meta.url),
      'utf8',
    ),
  ).data;
const methods = load<MethodsData>('methods');
const walks = load<WalksData>('walks');

describe('the exported walks', () => {
  it('has one for every question of two paragraphs or a list, with matching sizes', () => {
    for (const q of methods.questions.filter((q) => q.kind !== 'one')) {
      const walk = walks.walks[q.id];
      const nodes = walk.things.length + walk.chunks.length;
      expect(walk.visits).toHaveLength(walks.steps.length);
      for (const row of walk.visits) expect(row).toHaveLength(nodes);
      for (const pair of walk.links) for (const n of pair) expect(n).toBeLessThan(nodes);
    }
  });

  it('reaches both paragraphs that never name RV Kittiwake', () => {
    const q = methods.questions.find((q) => q.id === 'l04')!;
    const silent = q.evidence.filter((c) => !methods.chunks[c].text.includes('Kittiwake'));
    expect(silent).toHaveLength(2);
    for (const c of silent) {
      expect(q.top.graph).toContain(c);
      expect(q.top.rerank).not.toContain(c);
    }
    const last = walks.walks.l04.chunks.at(-1)!;
    expect(methods.chunks[last].text).not.toContain('Kittiwake');
    expect(methods.chunks[last].heading).toBe('Missing person');
  });
});

describe('helpers', () => {
  it('moves from one step to the next', () => {
    const visits = [
      [1, 0],
      [0.5, 0.5],
    ];
    expect(visitsAt(visits, 0, 0)).toEqual([1, 0]);
    expect(visitsAt(visits, 0, 0.5)).toEqual([1, 0]);
    expect(visitsAt(visits, 0, 1)).toEqual([0.5, 0.5]);
    expect(visitsAt(visits, 1, 0)).toEqual([0.5, 0.5]);
    expect(visitsAt(visits, 1, 1)).toEqual([0.5, 0.5]);
  });

  it('cuts a paragraph at the quote', () => {
    expect(markQuote('one two three', [['nine'], ['two']])).toEqual({
      before: 'one ',
      quote: 'two',
      after: ' three',
    });
    expect(markQuote('one', [['nine']]).quote).toBe('');
  });

  it('prints the totals as in the table of the page', () => {
    const page = readFileSync(
      new URL('../../../content/lessons/m07_rag/l10_graph_rag.mdx', import.meta.url),
      'utf8',
    ).replaceAll('*', '');
    const names = ['Hybrid', 'Hybrid, reranked', 'Two searches', 'Facts, no links', 'Graph'];
    METHODS.forEach((m, i) => {
      const line = page.split('\n').find((l) => l.startsWith(`| ${names[i]} `))!;
      const cells = line
        .split('|')
        .slice(2, 5)
        .map((c) => c.trim());
      expect(cells).toEqual(KINDS.map((kind) => total(methods, m.id, kind)));
    });
  });
});
