import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import { messagesToNotice, release, type ReleaseTable } from './release';
import { LESSON, OUTCOMES, gate, outcome, right, type Versions } from './versions';

const read = <T>(name: string): T =>
  unwrapData<T>(
    JSON.parse(
      readFileSync(
        new URL(`../../../../public/data/${LESSON}/${name}.json`, import.meta.url),
        'utf8',
      ),
    ),
  ).data;
const data = read<Versions>('versions');
const table = read<ReleaseTable>('release');

describe('comparing two versions', () => {
  it('names the four outcomes', () => {
    expect(outcome(null, null)).toBe('still right');
    expect(outcome('unreadable', null)).toBe('fixed');
    expect(outcome(null, 'unreadable')).toBe('broken');
    expect(outcome('unreadable', 'wrong queue')).toBe('still wrong');
  });

  it('matches Python on every pair of versions', () => {
    for (const [pair, expected] of Object.entries(data.pairs)) {
      const [before, after] = pair.split('>').map((name) => data.runs[name]);
      const seen = before.failures.map((f, i) => outcome(f, after.failures[i]));
      for (const name of OUTCOMES) {
        expect(seen.filter((o) => o === name).length).toBe(expected.changes[name] ?? 0);
      }
      const all = { total: true, kinds: true, mustPass: true };
      const reasons = gate(data, before, after, all);
      const plain = (s: string) => s.replaceAll(/['"]/g, '');
      expect(reasons.map(plain)).toEqual(expected.reasons.map(plain));
    }
  });

  it('lets version 2 out when it only looks at the total', () => {
    const { v1, v2 } = data.runs;
    expect(right(v2)).toBeGreaterThan(right(v1));
    expect(gate(data, v1, v2, { total: true, kinds: false, mustPass: true })).toEqual([]);
    expect(gate(data, v1, v2, { total: true, kinds: true, mustPass: false })).toHaveLength(1);
  });
});

describe('releasing to a share of the traffic', () => {
  it('matches Python', () => {
    for (const [rate, row] of Object.entries(table.table)) {
      expect(messagesToNotice(Number(rate))).toBe(row.messages);
      table.shares.forEach((share, i) => {
        const r = release(share, Number(rate), table.per_hour, table.reaction_hours);
        expect(r.hoursToFirst).toBeCloseTo(row.releases[i].hours_to_first, 3);
        expect(r.hoursToBeSure).toBeCloseTo(row.releases[i].hours_to_be_sure, 3);
        expect(r.badBefore + r.badWhileReacting).toBeCloseTo(row.releases[i].bad_answers, 3);
      });
    }
  });
});
