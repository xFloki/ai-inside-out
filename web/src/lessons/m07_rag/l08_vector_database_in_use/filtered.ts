/**
 * The three filtered searches of lessons/m07_rag/l08_vector_database_in_use/filtered.py, ported so
 * the learner can place a query anywhere. The graph is built in Python and read from map.json;
 * filtered.test.ts replays every exported search.
 */

export const LESSON = 'm07_rag/l08_vector_database_in_use';
export const SOURCE_DIR = 'lessons/m07_rag/l08_vector_database_in_use';

export type Point = readonly [number, number];
export type Way = 'after' | 'inside' | 'scan';
/** (squared distance to the query, row). */
type Scored = readonly [number, number];

export interface MapFile {
  k: number;
  ef: number;
  /** How many of the points match, for each stop of the slider. */
  sizes: number[];
  queries: Point[];
  points: Point[];
  /** A point matches when its rank is below the chosen size. */
  rank: number[];
  levels: number[];
  /** links[node][layer] */
  links: number[][][];
  entry: number;
  checks: { size: number; query: Point; way: Way; found: number[]; distances: number }[];
}

export interface Cost {
  recall: number;
  returned: number;
  distances: number;
}

export interface CostsFile {
  n: number;
  n_queries: number;
  k: number;
  ef: number;
  filters: ({ matching: number } & Record<Way, Cost>)[];
  deletions: { deleted: number; marked: Cost; cut: Cost; rebuilt: Cost }[];
}

export type Chunker = 'paragraph' | 'words';
export type Edit = 'number' | 'insert' | 'cut' | 'delete';
export type Sync = 'add' | 'position' | 'content';
export type RowState = 'kept' | 'new' | 'stale' | 'copy';

export interface SyncRun {
  chunker: Chunker;
  edit: Edit;
  sync: Sync;
  embedded: number;
  chunks_now: number;
  rows: { id: string; text: string; state: RowState }[];
  found: { id: string; page: string }[];
}

export interface SyncFile {
  question: string;
  runs: SyncRun[];
}

export interface Run {
  /** The answer, nearest first. */
  found: number[];
  /** Every row whose distance was computed, in order. */
  measured: number[];
  /** For `after`: the rows of the plain search, before the condition was applied. */
  candidates: number[];
}

const before = (a: Scored, b: Scored) => a[0] - b[0] || a[1] - b[1];

function insert(list: Scored[], item: Scored): void {
  let i = list.length;
  while (i > 0 && before(item, list[i - 1]) < 0) i--;
  list.splice(i, 0, item);
}

export function squaredDistance(a: Point, b: Point): number {
  const dx = a[0] - b[0];
  const dy = a[1] - b[1];
  return dx * dx + dy * dy;
}

/** Rows of the condition: the `size` points with the lowest rank. */
export function matching(map: MapFile, size: number): boolean[] {
  return map.rank.map((rank) => rank < size);
}

export function search(map: MapFile, way: Way, query: Point, matches: boolean[]): Run {
  const measured: number[] = [];
  const measure = (row: number): Scored => {
    measured.push(row);
    return [squaredDistance(map.points[row], query), row];
  };
  const { k, ef } = map;

  if (way === 'scan') {
    const all = map.points.flatMap((_, row) => (matches[row] ? [measure(row)] : []));
    const found = all.sort(before).slice(0, k);
    return { found: found.map(([, row]) => row), measured, candidates: [] };
  }

  /** Best-first search on one layer, keeping the `width` nearest rows that pass `keep`. */
  function layerSearch(
    start: Scored,
    width: number,
    layer: number,
    keep: (row: number) => boolean,
  ) {
    const visited = new Set([start[1]]);
    const toVisit: Scored[] = [start];
    const kept: Scored[] = keep(start[1]) ? [start] : [];
    for (let node = toVisit.shift(); node; node = toVisit.shift()) {
      if (kept.length === width && node[0] > kept[width - 1][0]) break;
      const fresh = map.links[node[1]][layer].filter((row) => !visited.has(row));
      for (const row of fresh) visited.add(row);
      for (const row of fresh) {
        const scored = measure(row);
        if (kept.length < width || scored[0] < kept[width - 1][0]) {
          insert(toVisit, scored);
          if (keep(row)) {
            insert(kept, scored);
            if (kept.length > width) kept.pop();
          }
        }
      }
    }
    return kept;
  }

  let start = measure(map.entry);
  for (let layer = map.levels[map.entry]; layer > 0; layer--) {
    start = layerSearch(start, 1, layer, () => true)[0];
  }
  const keep = way === 'inside' ? (row: number) => matches[row] : () => true;
  const kept = layerSearch(start, ef, 0, keep).map(([, row]) => row);
  const found = kept.filter((row) => matches[row]).slice(0, k);
  return { found, measured, candidates: way === 'after' ? kept : [] };
}
