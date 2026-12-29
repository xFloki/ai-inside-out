import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { finishedBy, KEYS, runName, toEdges, toMessages, toNodes, type GraphData } from './runs';

const file = new URL(
  '../../../../public/data/m08_agents/l08_agent_graphs/runs.json',
  import.meta.url,
);
const data = (JSON.parse(readFileSync(file, 'utf8')) as { data: GraphData }).data;

describe('the graph on screen', () => {
  it('has a box for both ends of every arrow', () => {
    const ids = toNodes().map((n) => n.id);
    for (const e of data.edges) {
      expect(ids).toContain(e.from);
      expect(ids).toContain(e.to);
    }
  });

  it('shows every key that a run writes', () => {
    const used = new Set(Object.values(data.runs).flatMap((r) => r.flatMap((f) => f.changed)));
    used.delete('ticket');
    expect([...used].filter((key) => !KEYS.includes(key))).toEqual([]);
  });

  it('sends a message into every node that runs, except the first', () => {
    for (const [name, frames] of Object.entries(data.runs)) {
      const messages = toMessages(frames, toEdges(data, false), 1);
      frames.forEach((frame, i) => {
        if (frame.event !== 'step' || frame.ran[0] === 'read') return;
        const arriving = messages
          .filter((m) => m.at === i - 1)
          .map((m) => (m.edge as readonly [string, string])[1]);
        // After a crash the failed node runs again, and nothing new travels to the nodes after it.
        for (const node of frame.ran) expect(arriving, `${name} ${i}`).toContain(node);
      });
    }
  });
});

describe('the controls', () => {
  it('reach every exported run', () => {
    const names = new Set<string>();
    for (const ticket of ['lamp', 'chair', 'no_order'] as const)
      for (const answer of ['yes', 'no'] as const)
        for (const crash of [true, false])
          for (const after of ['resume', 'restart'] as const)
            for (const key of [true, false])
              names.add(runName({ ticket, answer, crash, after, key }));
    expect([...names].sort()).toEqual(Object.keys(data.runs).sort());
  });
});

describe('after a crash', () => {
  it('resuming keeps the finished nodes and restarting forgets them', () => {
    const at = (name: string) => data.runs[name].findIndex((f) => f.event === 'crash') + 1;
    expect(finishedBy(data.runs['crash-restart-key'], at('crash-restart-key'))).toEqual([]);
    expect(finishedBy(data.runs['crash-resume-key'], at('crash-resume-key'))).toContain('decide');
  });

  it('only the key keeps it at one refund', () => {
    const refunds = (name: string) => data.runs[name].at(-1)!.refunds;
    expect(refunds('crash-resume-key')).toBe(1);
    expect(refunds('crash-restart-key')).toBe(1);
    expect(refunds('crash-resume-nokey')).toBe(2);
    expect(refunds('crash-restart-nokey')).toBe(2);
  });
});
