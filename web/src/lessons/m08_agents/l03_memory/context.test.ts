import { readFileSync } from 'node:fs';
import { describe as group, expect, it } from 'vitest';
import {
  TOTAL_CALLS,
  describe,
  factsInContext,
  frames,
  holdsFacts,
  reply,
  rows,
  widestRow,
  type ContextFile,
  type Run,
} from './context';

// The file the Python export wrote: the pieces must agree with it.
const file = JSON.parse(
  readFileSync(
    new URL('../../../../public/data/m08_agents/l03_memory/context.json', import.meta.url),
    'utf8',
  ),
).data as ContextFile;

const run = (id: string): Run => file.runs.find((r) => r.id === id)!;
const cells = (id: string, call: number) =>
  rows(run(id), frames(run(id))[call - 1], file).flatMap((row) => row.cells);

group('frames', () => {
  it('puts every policy on the same 13-call axis', () => {
    for (const r of file.runs) expect(frames(r)).toHaveLength(TOTAL_CALLS);
  });

  it('ends "keep everything" at the call that did not fit', () => {
    const all = frames(run('keep_everything'));
    expect(all.map((f) => f.state)).toEqual([
      ...Array(7).fill('sent'),
      'overflow',
      ...Array(5).fill('ended'),
    ]);
    expect(all[7].tokens).toBe(1001);
    expect(all[7].tokens).toBeGreaterThan(file.limit);
  });

  it('never sends more than the limit', () => {
    for (const r of file.runs) {
      for (const f of frames(r))
        if (f.state === 'sent') expect(f.tokens).toBeLessThanOrEqual(file.limit);
    }
  });

  it('adds up: the blocks of a call are its input tokens', () => {
    for (const r of file.runs) {
      for (const f of frames(r)) {
        expect(f.blocks.reduce((sum, block) => sum + block.tokens, 0)).toBe(f.tokens);
      }
    }
  });
});

group('what stays in the context', () => {
  it('finds the two facts in the first user message only', () => {
    expect(holdsFacts(file.userTurns[0], file.facts)).toBe(true);
    expect(file.userTurns.slice(1).some((text) => holdsFacts(text, file.facts))).toBe(false);
  });

  it('sliding window drops turn 1, and the facts with it, at call 8', () => {
    const r = run('sliding_window');
    const all = frames(r);
    expect(factsInContext(r, all[6], file)).toBe(true);
    expect(factsInContext(r, all[7], file)).toBe(false);
    const turn1 = cells('sliding_window', 8).filter((cell) => cell.turn === 1);
    expect(turn1.map((cell) => cell.state)).toEqual(['gone', 'gone', 'gone', 'gone']);
    expect(factsInContext(r, all[12], file)).toBe(false);
  });

  it('clearing blanks tool results and keeps every question', () => {
    const r = run('clear_tool_results');
    const last = cells('clear_tool_results', 13);
    expect(last.filter((cell) => cell.state === 'gone')).toEqual([]);
    const cleared = last.filter((cell) => cell.state === 'cleared');
    expect(cleared.length).toBeGreaterThan(0);
    expect(cleared.every((cell) => cell.kind === 'tool' && cell.sentTokens < cell.tokens)).toBe(
      true,
    );
    expect(factsInContext(r, frames(r)[12], file)).toBe(true);
    expect(frames(r)[12].tokens).toBe(889);
  });

  it('compaction carries the facts in the summary', () => {
    const r = run('compaction');
    const all = frames(r);
    const at8 = cells('compaction', 8);
    const summary = at8.find((cell) => cell.kind === 'summary')!;
    expect(summary.facts).toBe(true);
    expect(
      at8.filter((cell) => cell.turn >= 1 && cell.turn <= 3).every((c) => c.state === 'gone'),
    ).toBe(true);
    expect(factsInContext(r, all[12], file)).toBe(true);
    expect(all[7].tokens).toBe(460);
  });

  it('gives every row a width that fits the shared scale', () => {
    for (const r of file.runs) {
      const widest = widestRow(r, file);
      for (const f of frames(r)) {
        for (const row of rows(r, f, file)) {
          expect(row.cells.reduce((sum, cell) => sum + cell.tokens, 0)).toBeLessThanOrEqual(widest);
        }
      }
    }
  });
});

group('replies and captions', () => {
  it('the reply to the last call is the final answer', () => {
    for (const r of file.runs.filter((x) => x.outcome === 'finished')) {
      expect(reply(r, frames(r)[12])?.text).toBe(r.finalAnswer);
    }
    expect(reply(run('keep_everything'), frames(run('keep_everything'))[7])).toBeNull();
  });

  it('says what each policy did at call 8', () => {
    const at8 = (id: string) => describe(run(id), frames(run(id)), 7, file);
    expect(at8('keep_everything')).toContain('never sent');
    expect(at8('sliding_window')).toContain('dropped: turn 1.');
    expect(at8('sliding_window')).toContain('never been told');
    expect(at8('clear_tool_results')).toContain('cleared');
    expect(at8('compaction')).toContain('summarize turns 1, 2 and 3');
    expect(at8('compaction')).toContain('kept the budget and the size');
  });

  it('has a caption for every step of every run', () => {
    for (const r of file.runs) {
      const all = frames(r);
      all.forEach((_, index) => expect(describe(r, all, index, file).length).toBeGreaterThan(20));
    }
  });
});
