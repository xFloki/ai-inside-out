import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  diagramEdges,
  diagramNodes,
  doneBefore,
  endNode,
  toBeats,
  toMessages,
  visit,
  type Gallery,
} from './gallery';

const file = new URL(
  '../../../../public/data/m08_agents/l04_patterns/patterns.json',
  import.meta.url,
);
const gallery = (JSON.parse(readFileSync(file, 'utf8')) as { data: Gallery }).data;
const find = (patternId: string, runId: string) => {
  const pattern = gallery.patterns.find((p) => p.id === patternId)!;
  return { pattern, run: pattern.runs.find((r) => r.id === runId)! };
};

describe('toBeats', () => {
  it('starts at the input and ends at the output', () => {
    for (const pattern of gallery.patterns) {
      for (const run of pattern.runs) {
        const beats = toBeats(pattern, run);
        expect(beats[0].nodes).toEqual(['in']);
        expect(beats[beats.length - 1].nodes).toEqual([endNode(pattern, run)]);
      }
    }
  });

  it('ends with the totals the Python side counted', () => {
    for (const pattern of gallery.patterns) {
      for (const run of pattern.runs) {
        const last = toBeats(pattern, run).at(-1)!;
        expect(last.calls).toBe(run.summary.calls);
        expect(last.tokens).toBe(run.summary.tokens);
        expect(last.clock).toBeCloseTo(run.summary.seconds, 1);
      }
    }
  });

  it('puts simultaneous calls in one beat', () => {
    const { pattern, run } = find('vote', 'insult');
    const beats = toBeats(pattern, run);
    expect(beats.map((b) => b.nodes.length)).toEqual([1, 3, 1, 1]);
  });

  it('keeps the rounds of a loop apart', () => {
    const { pattern, run } = find('evaluate', 'offline');
    const beats = toBeats(pattern, run);
    expect(beats.filter((b) => b.nodes[0] === 'generate')).toHaveLength(3);
    expect(visit(run, run.steps[6])).toBe(3);
  });

  it('sends a vague changelog to the stop node', () => {
    const { pattern, run } = find('chain', 'vague');
    expect(endNode(pattern, run)).toBe('stop');
  });
});

describe('the diagram', () => {
  it('shows only the workers the orchestrator asked for', () => {
    const faq = find('orchestrate', 'faq');
    const guide = find('orchestrate', 'guide');
    const workers = (p: typeof faq) =>
      diagramNodes(p.pattern, p.run).filter((n) => n.id.startsWith('worker_')).length;
    expect(workers(faq)).toBe(2);
    expect(workers(guide)).toBe(4);
    const nodes = diagramNodes(faq.pattern, faq.run);
    const ids = new Set(nodes.map((n) => n.id));
    for (const e of diagramEdges(faq.pattern, nodes)) {
      expect(ids.has(e.from) && ids.has(e.to)).toBe(true);
    }
  });

  it('has a message for every hop of every run', () => {
    for (const pattern of gallery.patterns) {
      for (const run of pattern.runs) {
        const nodes = diagramNodes(pattern, run);
        const edges = diagramEdges(pattern, nodes);
        const beats = toBeats(pattern, run);
        const messages = toMessages(beats, edges, 1);
        for (let i = 1; i < beats.length; i++) {
          const arriving = messages.filter((m) => m.at > i - 1 && m.at < i);
          expect(arriving.length, `${pattern.id}/${run.id} beat ${i}`).toBeGreaterThan(0);
        }
      }
    }
  });

  it('marks earlier nodes done, except the one running again', () => {
    const { pattern, run } = find('evaluate', 'offline');
    const beats = toBeats(pattern, run);
    const k = beats.findIndex((b, i) => i > 1 && b.nodes[0] === 'generate');
    expect(doneBefore(beats, k)).toContain('evaluate');
    expect(doneBefore(beats, k)).not.toContain('generate');
  });
});
