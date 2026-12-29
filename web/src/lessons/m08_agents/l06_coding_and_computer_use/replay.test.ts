import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  isStale,
  lastSeen,
  shortenRules,
  testNames,
  toTurns,
  type Replay,
  type ScreenRun,
} from './replay';

const dir = new URL(
  '../../../../public/data/m08_agents/l06_coding_and_computer_use/',
  import.meta.url,
);
const read = <T>(name: string) =>
  (JSON.parse(readFileSync(new URL(`${name}.json`, dir), 'utf8')) as { data: T }).data;
const replay = read<Replay>('replay');
const screen = read<ScreenRun>('screen');

describe('the coding replay', () => {
  const turns = toTurns(replay.steps);

  it('has one turn per model call', () => {
    expect(turns).toHaveLength(replay.summary.model_calls);
    expect(turns.at(-1)!.thought).toBe(replay.answer);
  });

  it('carries the latest test report forward until the next run', () => {
    expect(turns.map((t) => t.tests?.failed ?? null)).toEqual([null, 2, 2, 2, 2, 1, 1, 0, 0]);
    expect(turns.filter((t) => t.ranTests)).toHaveLength(3);
  });

  it('changes the file exactly when an edit runs', () => {
    expect(turns.map((t) => t.version)).toEqual([0, 0, 0, 0, 1, 1, 2, 2, 2]);
    expect(turns.filter((t) => t.edit)).toHaveLength(replay.summary.edits);
  });

  it('finds the names pytest reports in the test file', () => {
    const names = testNames(replay.files['test_paging.py']);
    expect(names).toHaveLength(5);
    for (const t of turns) for (const f of t.tests?.failing ?? []) expect(names).toContain(f);
  });

  it('shortens the padding of a report and keeps its words', () => {
    const short = shortenRules(turns[5].result);
    const words = (t: string) => t.replace(/[=_\s]+/g, ' ');
    expect(short.length).toBeLessThan(turns[5].result.length);
    expect(words(short)).toBe(words(turns[5].result));
    expect(short).toContain('assert 3 == 2');
  });
});

describe('the screen replay', () => {
  it('shows the model an old picture until it asks for a new one', () => {
    const missed = screen.steps.findIndex((s) => s.hit === 'dark_label');
    expect(lastSeen(screen.steps, missed)!.name).toBe('');
    expect(isStale(screen.steps, missed)).toBe(true);
    expect(isStale(screen.steps, missed + 1)).toBe(false);
    expect(lastSeen(screen.steps, missed + 1)!.dark_mode).toBe(false);
  });
});
