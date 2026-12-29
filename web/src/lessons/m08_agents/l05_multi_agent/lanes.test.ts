import { readFileSync } from 'node:fs';
import { describe as suite, expect, it } from 'vitest';
import { contextAt, describe, shortCalls, toBeats, tokensAt, type Runs } from './lanes';

const file = new URL(
  '../../../../public/data/m08_agents/l05_multi_agent/runs.json',
  import.meta.url,
);
const data = (JSON.parse(readFileSync(file, 'utf8')) as { data: Runs }).data;
const run = (task: string, mode: string) =>
  data.runs.find((r) => r.task === task && r.mode === mode)!;

suite('beats', () => {
  it('cover the run without gaps', () => {
    for (const r of data.runs) {
      const beats = toBeats(r);
      expect(beats[0].start).toBe(0);
      for (let i = 1; i < beats.length; i++) expect(beats[i].start).toBe(beats[i - 1].end);
      expect(beats.at(-1)!.end).toBe(r.summary.seconds);
    }
  });

  it('put parallel reads in one beat and count them', () => {
    const beats = toBeats(run('broad', 'single_parallel'));
    expect(beats).toHaveLength(4);
    expect(describe(beats[1].events)[0].text).toContain('9 pages at once');
  });
});

suite('text', () => {
  it('names the calls without their JSON', () => {
    const first = shortCalls(run('coupled', 'multi_shared').events[0].text);
    expect(first).toBe('Two functions, one subagent each. delegate(parser, brief)');
    const helper = run('broad', 'multi').events.find((e) => e.agent === 'Pico-Embed')!;
    expect(shortCalls(helper.text)).toContain('read_doc(Pico-Embed, license)');
  });

  it('shows the three briefs of the broad task in one beat', () => {
    const beat = toBeats(run('broad', 'multi'))[1];
    expect(describe(beat.events).map((d) => d.kind)).toEqual(['brief', 'brief', 'brief']);
  });
});

suite('counters', () => {
  it('end at the totals of the Python side', () => {
    for (const r of data.runs) {
      expect(tokensAt(r, r.summary.seconds), r.label).toBe(r.summary.total_tokens);
      expect(contextAt(r, r.agents[0], r.summary.seconds), r.label).toBe(
        r.summary.lead_peak_context,
      );
    }
  });

  it('start empty', () => {
    expect(tokensAt(run('broad', 'multi'), 0)).toBe(0);
    expect(contextAt(run('broad', 'multi'), 'Pico-Embed', 0)).toBe(0);
  });
});
