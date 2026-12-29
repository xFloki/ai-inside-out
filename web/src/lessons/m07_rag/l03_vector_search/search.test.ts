import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { unwrapData } from '@core/data';
import {
  Heap,
  describeFrame,
  exactNearest,
  framesOf,
  nearer,
  recall,
  searchHnsw,
  searchIvf,
  squaredDistance,
  type CellsFile,
  type GraphFile,
  type Scored,
} from './search';

// The real exported files, so these tests fail if the export and the page drift apart.
const dir = new URL('../../../../public/data/m07_rag/l03_vector_search/', import.meta.url);
const json = <T>(name: string) =>
  unwrapData<T>(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))).data;
const graph = json<GraphFile>('graph.json');
const cells = json<CellsFile>('cells.json');
const { k, ef } = graph.params;

describe('distance and order', () => {
  it('computes a squared distance by hand', () => {
    expect(squaredDistance([0, 0], [3, 4])).toBe(25);
  });

  it('breaks ties by the lower id', () => {
    expect(nearer([0.5, 3], [0.5, 7])).toBe(true);
    expect(nearer([0.5, 7], [0.5, 3])).toBe(false);
    expect(nearer([0.4, 9], [0.5, 1])).toBe(true);
  });

  it('pops a heap in order', () => {
    const items: Scored[] = [
      [0.3, 2],
      [0.1, 5],
      [0.3, 1],
      [0.2, 9],
    ];
    const heap = new Heap<Scored>(nearer, items);
    const out: number[] = [];
    while (heap.size > 0) out.push(heap.pop()[1]);
    expect(out).toEqual([5, 9, 1, 2]);
  });
});

describe('searchHnsw replays the Python traces', () => {
  it('has eight preset queries on a three-layer graph', () => {
    expect(graph.queries).toHaveLength(8);
    expect(graph.nodes_per_layer).toEqual([300, 62, 8]);
  });

  graph.queries.forEach((preset, i) => {
    it(`preset ${i + 1}: same steps, same order, same counts`, () => {
      const run = searchHnsw(graph, preset.point, k, ef);
      expect(run.trace).toEqual(preset.trace);
      expect(run.result).toEqual(preset.result);
      expect(run.nDist).toBe(preset.n_dist);
    });

    it(`preset ${i + 1}: the checks at other beam widths`, () => {
      for (const check of preset.checks) {
        const run = searchHnsw(graph, preset.point, k, check.ef);
        expect(run.result).toEqual(check.result);
        expect(run.nDist).toBe(check.n_dist);
        expect(run.trace).toHaveLength(check.n_steps);
      }
    });

    it(`preset ${i + 1}: brute force agrees with Python`, () => {
      expect(exactNearest(graph.points, preset.point, k)).toEqual(preset.exact);
    });
  });

  it('never keeps more than ef nodes, and one node on the upper layers', () => {
    for (const preset of graph.queries) {
      for (const width of [3, 6, 12, 30]) {
        for (const step of searchHnsw(graph, preset.point, k, width).trace) {
          expect(step.results.length).toBeLessThanOrEqual(step.layer === 0 ? width : 1);
        }
      }
    }
  });

  it('a wider beam costs more and never finds less on the presets', () => {
    for (const preset of graph.queries) {
      const narrow = searchHnsw(graph, preset.point, k, 3);
      const wide = searchHnsw(graph, preset.point, k, 30);
      expect(wide.nDist).toBeGreaterThan(narrow.nDist);
      expect(recall(wide.result, preset.exact)).toBeGreaterThanOrEqual(
        recall(narrow.result, preset.exact),
      );
    }
  });
});

describe('framesOf', () => {
  const run = searchHnsw(graph, graph.queries[0].point, k, ef);
  const frames = framesOf(graph, run);

  it('adds an arrival frame and an answer frame around the trace', () => {
    expect(frames).toHaveLength(run.trace.length + 2);
    expect(frames[0].kind).toBe('enter');
    expect(frames[0].node).toBe(graph.entry);
    expect(frames.at(-1)?.kind).toBe('answer');
    expect(frames.at(-1)?.results).toEqual(run.result);
  });

  it('never shows more measured nodes than distance computations', () => {
    // A layer forgets what the layer above measured, so a node can be measured twice.
    for (const frame of frames) expect(frame.visited.size).toBeLessThanOrEqual(frame.nDist);
    expect(frames[0].visited.size).toBe(1);
  });

  it('marks the first step of each lower layer as a drop', () => {
    const drops = frames.filter((f) => f.dropped).map((f) => f.layer);
    expect(drops).toEqual([1, 0]);
  });

  it('describes every frame in words', () => {
    for (const frame of frames) {
      const text = describeFrame(frame, ef, k, graph.points.length);
      expect(text.length).toBeGreaterThan(20);
      expect(text).not.toMatch(/undefined|NaN/);
    }
  });
});

describe('searchIvf replays the Python results', () => {
  cells.queries.forEach((preset, i) => {
    it(`preset ${i + 1}`, () => {
      for (const expected of preset.results) {
        const run = searchIvf(cells, graph.points, preset.point, cells.k, expected.nprobe);
        expect(run.probeOrder).toEqual(preset.probe_order);
        expect(run.result).toEqual(expected.result);
        expect(run.nDist).toBe(expected.n_dist);
      }
    });
  });

  it('probing every cell is exact search plus the centroid comparisons', () => {
    for (const preset of cells.queries) {
      const run = searchIvf(cells, graph.points, preset.point, cells.k, cells.n_lists);
      expect(run.result).toEqual(preset.exact);
      expect(run.nDist).toBe(graph.points.length + cells.n_lists);
    }
  });
});
