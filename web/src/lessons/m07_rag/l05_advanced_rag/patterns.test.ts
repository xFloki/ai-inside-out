import { describe, expect, it } from 'vitest';
import {
  chunkPlace,
  foundCount,
  gainsAndLosses,
  pipeline,
  questionsOfKind,
  splitEvidence,
  PATTERNS,
  type PatternsData,
  type Run,
} from './patterns';

const run = (found: boolean[]): Run => ({
  queries: ['q'],
  first: null,
  results: [],
  found,
  hit: found.every(Boolean),
});

describe('pipeline', () => {
  it('has no extra box for the basic pipeline', () => {
    const { nodes, edges } = pipeline('baseline');
    expect(nodes.map((n) => n.id)).toEqual([
      'pages',
      'chunks',
      'index',
      'question',
      'search',
      'answer',
    ]);
    expect(edges).toContainEqual({ from: 'question', to: 'search' });
  });

  it('adds exactly the box each pattern names, and routes through it', () => {
    for (const pattern of PATTERNS.filter((p) => p.node)) {
      const { nodes, edges } = pipeline(pattern.id);
      expect(nodes).toHaveLength(7);
      expect(nodes.some((n) => n.id === pattern.node)).toBe(true);
      expect(edges.some((e) => e.to === pattern.node)).toBe(true);
      expect(edges.some((e) => e.from === pattern.node)).toBe(true);
    }
  });

  it('draws the second search of multi-hop as a loop back', () => {
    const { edges } = pipeline('multi_hop');
    expect(edges).toContainEqual(
      expect.objectContaining({ from: 'read', to: 'search', dashed: true }),
    );
  });

  it('gives every node a place in the compact layout', () => {
    for (const pattern of PATTERNS) {
      for (const node of pipeline(pattern.id).nodes) {
        expect(node.cx).toBeTypeOf('number');
        expect(node.cy).toBeTypeOf('number');
      }
    }
  });
});

describe('helpers', () => {
  it('counts the evidence a run found', () => {
    expect(foundCount(run([true, false]))).toEqual({ found: 1, needed: 2 });
    expect(foundCount(run([true]))).toEqual({ found: 1, needed: 1 });
  });

  it('lists what a pattern gains and loses against the basic pipeline', () => {
    const data = {
      questions: [{ id: 'a' }, { id: 'b' }, { id: 'c' }],
      runs: {
        baseline: { a: run([true]), b: run([false]), c: run([true]) },
        hyde: { a: run([true]), b: run([true]), c: run([false]) },
      },
    } as unknown as PatternsData;
    expect(gainsAndLosses(data, 'hyde')).toEqual({ gained: ['b'], lost: ['c'] });
  });

  it('filters questions by kind and names where a chunk is from', () => {
    const questions = [
      { id: 'a', kind: 'plain' },
      { id: 'b', kind: 'multihop' },
    ] as PatternsData['questions'];
    expect(questionsOfKind(questions, 'multihop').map((q) => q.id)).toEqual(['b']);
    const chunk = {
      doc: 'd',
      title: 'Power system',
      heading: 'Fault codes',
      text: '',
      context: '',
    };
    expect(chunkPlace(chunk)).toBe('Power system › Fault codes');
    expect(chunkPlace({ ...chunk, heading: '' })).toBe('Power system');
  });

  it('cuts a chunk around its evidence quote', () => {
    const text = 'She carries eight people and is the dive boat.';
    expect(splitEvidence(text, ['not there', 'carries eight people'])).toEqual({
      before: 'She ',
      quote: 'carries eight people',
      after: ' and is the dive boat.',
    });
    expect(splitEvidence(text, ['nothing']).quote).toBe('');
  });
});
