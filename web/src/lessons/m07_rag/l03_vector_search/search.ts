/**
 * The searches of this lesson, ported from lessons/m07_rag/l03_vector_search/ so the pieces can
 * answer a query the learner places anywhere. Only searching is ported: the graph and the cells
 * are built in Python and read from graph.json and cells.json.
 *
 * The port follows the rules written in the lesson README ("Porting the search"): squared
 * distances in double precision, and every comparison on the pair (distance, id). The tests
 * replay every exported trace, so the page cannot drift from the Python code.
 */

export const LESSON = 'm07_rag/l03_vector_search';
export const SOURCE_DIR = 'lessons/m07_rag/l03_vector_search';

export type Point = readonly [number, number];

/** (squared distance to the query, node id). */
export type Scored = readonly [number, number];

/** One node taken from the candidate heap, as export.py records it. */
export interface TraceStep {
  layer: number;
  /** The candidate that was popped. */
  node: number;
  /** Its unvisited neighbors on this layer, in link order. Absent on a stop step. */
  evaluated?: number[];
  /** True when the popped candidate is farther than the worst kept node: the layer ends. */
  stop?: boolean;
  /** The kept set after the step, nearest first. */
  results: number[];
  /** Distance computations so far, counting the first one to the entry point. */
  n_dist: number;
}

export interface Check {
  ef: number;
  result: number[];
  n_dist: number;
  n_steps: number;
}

export interface PresetQuery {
  point: Point;
  exact: number[];
  result: number[];
  recall: number;
  n_dist: number;
  trace: TraceStep[];
  checks: Check[];
}

export interface GraphFile {
  params: { M: number; M0: number; ef_construction: number; ef: number; k: number };
  points: Point[];
  levels: number[];
  /** links[node][layer]: ids that `node` links to on that layer. */
  links: number[][][];
  entry: number;
  nodes_per_layer: number[];
  queries: PresetQuery[];
}

export interface CellsFile {
  n_lists: number;
  k: number;
  centroids: Point[];
  assignment: number[];
  polygons: Point[][];
  queries: {
    point: Point;
    exact: number[];
    probe_order: number[];
    results: { nprobe: number; result: number[]; n_dist: number }[];
  }[];
  pq: {
    pieces: number;
    n_centroids: number;
    bits_per_point: number;
    codebooks: number[][];
    codes: number[][];
    mean_error: number;
  };
}

export interface BenchmarkFile {
  n: number;
  dim: number;
  n_queries: number;
  k: number;
  exact: { distance_computations: number; bytes_per_vector: number; recall: number };
  ivf: {
    n_lists: number;
    curve: { nprobe: number; recall: number; distance_computations: number }[];
  };
  hnsw: {
    M: number;
    M0: number;
    ef_construction: number;
    nodes_per_layer: number[];
    mean_links_layer0: number;
    build_distance_computations: number;
    curve: { ef: number; recall: number; distance_computations: number }[];
  }[];
  pq: {
    n_centroids: number;
    rerank_depth: number;
    curve: {
      pieces: number;
      bytes_per_vector: number;
      compression: number;
      recall: number;
      recall_reranked: number;
    }[];
  };
  scaling: {
    M: number;
    ef: number;
    points: { n: number; exact: number; hnsw: number; recall: number }[];
  };
  examples: {
    query: string;
    neighbors: {
      text: string;
      similarity: number;
      found_by_ivf_nprobe_1: boolean;
      found_by_hnsw_ef_10: boolean;
    }[];
  }[];
}

// region: distance
/** Squared Euclidean distance. No square root: it would not change any ranking. */
export function squaredDistance(a: Point, b: Point): number {
  const dx = a[0] - b[0];
  const dy = a[1] - b[1];
  return dx * dx + dy * dy;
}

/** Order on (distance, id): of two nodes at the same distance, the lower id is nearer. */
export function nearer(a: Scored, b: Scored): boolean {
  return a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]);
}
// endregion

/** A binary heap. `before(a, b)` says that `a` must leave the heap before `b`. */
export class Heap<T> {
  #items: T[] = [];
  #before: (a: T, b: T) => boolean;

  constructor(before: (a: T, b: T) => boolean, items: readonly T[] = []) {
    this.#before = before;
    for (const item of items) this.push(item);
  }

  get size(): number {
    return this.#items.length;
  }

  /** The item that would be popped next. */
  peek(): T {
    return this.#items[0];
  }

  items(): T[] {
    return [...this.#items];
  }

  push(item: T): void {
    const a = this.#items;
    a.push(item);
    let i = a.length - 1;
    while (i > 0) {
      const parent = (i - 1) >> 1;
      if (!this.#before(a[i], a[parent])) break;
      [a[i], a[parent]] = [a[parent], a[i]];
      i = parent;
    }
  }

  pop(): T {
    const a = this.#items;
    const top = a[0];
    const last = a.pop() as T;
    if (a.length > 0) {
      a[0] = last;
      let i = 0;
      for (;;) {
        const left = 2 * i + 1;
        const right = left + 1;
        let first = i;
        if (left < a.length && this.#before(a[left], a[first])) first = left;
        if (right < a.length && this.#before(a[right], a[first])) first = right;
        if (first === i) break;
        [a[i], a[first]] = [a[first], a[i]];
        i = first;
      }
    }
    return top;
  }
}

const byNearest = (a: Scored, b: Scored) => (nearer(a, b) ? -1 : nearer(b, a) ? 1 : 0);

export interface SearchRun {
  /** The answer: the k nearest of the kept set, nearest first. */
  result: number[];
  /** Everything layer 0 kept (up to max(ef, k) nodes), nearest first. */
  kept: number[];
  trace: TraceStep[];
  nDist: number;
}

// region: search
/** HNSW.search of hnsw.py, recording the same trace as export.py. */
export function searchHnsw(graph: GraphFile, query: Point, k: number, ef: number): SearchRun {
  const trace: TraceStep[] = [];
  let nDist = 0;
  const distance = (node: number): number => {
    nDist += 1;
    return squaredDistance(graph.points[node], query);
  };

  function searchLayer(entry: Scored[], width: number, layer: number): Scored[] {
    const visited = new Set(entry.map(([, node]) => node));
    const candidates = new Heap<Scored>(nearer, entry); // the nearest unexpanded node on top
    const results = new Heap<Scored>((a, b) => nearer(b, a), entry); // the worst kept node on top
    const kept = () => results.items().sort(byNearest);
    while (candidates.size > 0) {
      const current = candidates.pop();
      let worst = results.peek();
      if (nearer(worst, current)) {
        // Nothing left that could improve the results.
        const ids = kept().map(([, node]) => node);
        trace.push({ layer, node: current[1], stop: true, results: ids, n_dist: nDist });
        break;
      }
      const fresh = graph.links[current[1]][layer].filter((e) => !visited.has(e));
      for (const e of fresh) visited.add(e);
      for (const e of fresh) {
        const scored: Scored = [distance(e), e];
        if (results.size < width || nearer(scored, worst)) {
          candidates.push(scored);
          results.push(scored);
          if (results.size > width) results.pop(); // drop the worst, keep `width`
          worst = results.peek();
        }
      }
      trace.push({
        layer,
        node: current[1],
        evaluated: fresh,
        results: kept().map(([, node]) => node),
        n_dist: nDist,
      });
    }
    return kept();
  }

  let best: Scored[] = [[distance(graph.entry), graph.entry]];
  for (let layer = graph.levels[graph.entry]; layer > 0; layer--) {
    best = searchLayer(best, 1, layer); // greedy: keep one node
  }
  const kept = searchLayer(best, Math.max(ef, k), 0).map(([, node]) => node);
  return { result: kept.slice(0, k), kept, trace, nDist };
}
// endregion

/** Brute force: the true k nearest points, nearest first. */
export function exactNearest(points: readonly Point[], query: Point, k: number): number[] {
  return points
    .map((p, i): Scored => [squaredDistance(p, query), i])
    .sort(byNearest)
    .slice(0, k)
    .map(([, i]) => i);
}

export interface IvfRun {
  /** All cells, nearest centroid first. */
  probeOrder: number[];
  /** The cells that were scanned. */
  probed: number[];
  /** Ids of the points in the scanned cells. */
  scanned: number[];
  result: number[];
  /** One distance per centroid, plus one per scanned point. */
  nDist: number;
}

/** IVFIndex.search of ivf.py on the exported cells. */
export function searchIvf(
  cells: CellsFile,
  points: readonly Point[],
  query: Point,
  k: number,
  nprobe: number,
): IvfRun {
  const probeOrder = exactNearest(cells.centroids, query, cells.centroids.length);
  const probed = probeOrder.slice(0, nprobe);
  const inProbed = new Set(probed);
  const scanned: number[] = [];
  cells.assignment.forEach((cell, i) => {
    if (inProbed.has(cell)) scanned.push(i);
  });
  const result = scanned
    .map((i): Scored => [squaredDistance(points[i], query), i])
    .sort(byNearest)
    .slice(0, k)
    .map(([, i]) => i);
  return { probeOrder, probed, scanned, result, nDist: cells.centroids.length + scanned.length };
}

/** How many of the true neighbors an answer contains, from 0 to 1. */
export function recall(found: readonly number[], truth: readonly number[]): number {
  const wanted = new Set(truth);
  return found.filter((id) => wanted.has(id)).length / truth.length;
}

// ---------------------------------------------------------------- the scene's frames

/** What the picture shows at one step of the scene. */
export interface Frame {
  /** The layer in view. */
  layer: number;
  /** The node being expanded, or -1 on the last frame. */
  node: number;
  /** Neighbors measured in this step. */
  evaluated: number[];
  /** The kept set after the step, nearest first. */
  results: number[];
  /** The kept set before the step. */
  before: number[];
  /** Every node whose distance has been computed so far (after the step). */
  visited: Set<number>;
  /** Nodes already expanded on the current layer, before this step. */
  expanded: number[];
  nDist: number;
  kind: 'enter' | 'expand' | 'stop' | 'answer';
  /** True on the first step of a layer below the top one: the search has just dropped. */
  dropped: boolean;
}

/**
 * Turn a trace into the frames of the scene: frame 0 is the arrival at the entry point, then
 * one frame per trace step, then the answer.
 */
export function framesOf(graph: GraphFile, run: SearchRun): Frame[] {
  const top = graph.levels[graph.entry];
  const frames: Frame[] = [];
  const visited = new Set<number>([graph.entry]);
  frames.push({
    layer: top,
    node: graph.entry,
    evaluated: [],
    results: [graph.entry],
    before: [],
    visited: new Set(visited),
    expanded: [],
    nDist: 1,
    kind: 'enter',
    dropped: false,
  });
  let before = [graph.entry];
  let layer = top;
  let expanded: number[] = [];
  for (const step of run.trace) {
    const dropped = step.layer !== layer;
    if (dropped) expanded = [];
    layer = step.layer;
    for (const e of step.evaluated ?? []) visited.add(e);
    frames.push({
      layer,
      node: step.node,
      evaluated: step.evaluated ?? [],
      results: step.results,
      before,
      visited: new Set(visited),
      expanded: [...expanded],
      nDist: step.n_dist,
      kind: step.stop ? 'stop' : 'expand',
      dropped,
    });
    if (!step.stop) expanded.push(step.node);
    before = step.results;
  }
  frames.push({
    layer: 0,
    node: -1,
    evaluated: [],
    results: run.result,
    before,
    visited: new Set(visited),
    expanded: [...expanded],
    nDist: run.nDist,
    kind: 'answer',
    dropped: false,
  });
  return frames;
}

/** One sentence that says what a frame does, for the caption under the scene. */
export function describeFrame(frame: Frame, width: number, k: number, total: number): string {
  const where = `Layer ${frame.layer}`;
  if (frame.kind === 'enter') {
    return `${where}, the sparsest. Every search starts at the same node, ${frame.node}. One distance computed so far.`;
  }
  if (frame.kind === 'answer') {
    return `Done. The answer is the ${k} nearest of the kept nodes: ${frame.results.join(', ')}. It took ${frame.nDist} distance computations; brute force takes ${total}.`;
  }
  const dropped = frame.dropped ? `Drop to layer ${frame.layer}, where there are more nodes. ` : '';
  if (frame.kind === 'stop') {
    const kept =
      frame.layer === 0 ? `the worst of the ${frame.results.length} kept nodes` : 'the kept node';
    return `${dropped}${where}: the nearest candidate left, ${frame.node}, is farther than ${kept}. Nothing can improve, so this layer ends.`;
  }
  const n = frame.evaluated.length;
  const measured =
    n === 0
      ? 'all of its neighbors were measured already'
      : `measure its ${n} new neighbor${n === 1 ? '' : 's'}`;
  const beforeSet = new Set(frame.before);
  const entered = frame.results.filter((id) => !beforeSet.has(id));
  let outcome: string;
  if (frame.layer > 0) {
    outcome =
      entered.length > 0
        ? `Node ${entered[0]} is closer to the query, so the search moves there.`
        : 'None is closer to the query.';
  } else {
    outcome =
      entered.length > 0
        ? `${entered.length} of them enter${entered.length === 1 ? 's' : ''} the kept set (at most ${width}).`
        : 'None is near enough to enter the kept set.';
    if (n === 0) outcome = '';
  }
  return `${dropped}${where}: expand node ${frame.node}, ${measured}. ${outcome}`.trim();
}
