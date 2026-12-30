import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { LESSON, matching, search, type MapFile, type SyncFile } from './filtered';

const load = <T>(name: string): T =>
  JSON.parse(readFileSync(`public/data/${LESSON}/${name}.json`, 'utf8')).data as T;
const map = load<MapFile>('map');

describe('the port of filtered.py', () => {
  it('gives every exported result at the exported cost', () => {
    expect(map.checks.length).toBe(90);
    for (const check of map.checks) {
      const run = search(map, check.way, check.query, matching(map, check.size));
      expect(run.found).toEqual(check.found);
      expect(run.measured.length).toBe(check.distances);
    }
  });

  it('starts away from the goal, which can be reached', () => {
    const found = (size: number) =>
      search(map, 'after', map.queries[0], matching(map, size)).found.length;
    expect(found(150)).toBe(3);
    expect(found(15)).toBe(0);
  });
});

describe('the sync runs', () => {
  const { runs } = load<SyncFile>('sync');

  it('reach the goal only by content, with paragraphs', () => {
    const good = runs.filter(
      (run) =>
        run.edit === 'insert' && run.embedded === 1 && run.rows.every((r) => r.state !== 'stale'),
    );
    expect(good.map((run) => `${run.chunker} ${run.sync}`)).toEqual(['paragraph content']);
  });
});
