/**
 * Types for the files that lessons/m07_rag/l05_hybrid_and_rerank/export.py writes, the
 * browser port of BM25 scoring (lessons/.../bm25.py), and the small pure helpers the
 * pieces of this lesson draw from.
 */

export const LESSON = 'm07_rag/l05_hybrid_and_rerank';

export type MethodId = 'bm25' | 'dense' | 'weighted' | 'rrf' | 'rerank' | 'late';
export type QuestionKind = 'keyword' | 'paraphrase' | 'plain' | 'unanswerable';

/** One paragraph of the handbook: what every method ranks. */
export interface Chunk {
  /** "06_kitchen_and_meals#2": page id and paragraph number (from 0). */
  id: string;
  doc: string;
  title: string;
  heading: string;
  text: string;
}

export interface ChunksFile {
  chunks: Chunk[];
}

export interface QueryTerm {
  term: string;
  idf: number;
  /** Number of chunks that contain the term. */
  df: number;
}

export interface RankedQuestion {
  id: string;
  kind: QuestionKind;
  question: string;
  answer: string | null;
  /** Index of the chunk that holds the answer; null when the handbook does not say. */
  gold: number | null;
  /** 1-based rank of the gold chunk per method; null when that method's list lacks it. */
  gold_rank: Record<MethodId, number | null>;
  /** Up to 10 `[chunk index, score]` pairs per method, best first. */
  top: Record<MethodId, [number, number][]>;
  bm25_terms: QueryTerm[];
  /** `[i][j]`: what term `j` adds to the BM25 score of BM25 result `i`. */
  bm25_contributions: number[][];
  /** Per RRF result: its rank in the BM25 list and in the dense list (null when absent). */
  rrf_ranks: [number | null, number | null][];
}

export interface RankingsFile {
  methods: { id: MethodId; label: string }[];
  top: number;
  fusion_depth: number;
  rerank_pool: number;
  rrf_k: number;
  questions: RankedQuestion[];
}

export interface MetricsFile {
  methods: { id: MethodId; label: string }[];
  kinds: string[];
  metrics: string[];
  n_questions: Record<string, number>;
  n_chunks: number;
  storage: { dense_dim: number; late_dim: number; late_vectors_per_chunk: number };
  table: Record<MethodId, Record<string, Record<string, number>>>;
  depth_sweep: ({ depth: number; gold_in_rerank_pool: number } & Record<string, number>)[];
}

export interface Bm25Index {
  k1: number;
  b: number;
  n_docs: number;
  avgdl: number;
  doc_len: number[];
  idf: Record<string, number>;
  /** term -> list of `[chunk index, term frequency]`. */
  postings: Record<string, [number, number][]>;
}

// region: tokenize
/** The same tokenizer as bm25.py: lowercase, then every run of a-z and 0-9. */
export function tokenize(text: string): string[] {
  return text.toLowerCase().match(/[a-z0-9]+/g) ?? [];
}
// endregion

export interface SnippetPart {
  text: string;
  hit: boolean;
}

/**
 * A chunk's text from just before its best passage, split at the matched terms. The best passage
 * is the first stretch of `span` characters whose distinct terms contribute the most.
 */
export function snippet(
  text: string,
  weights: ReadonlyMap<string, number>,
  span = 60,
  lead = 40,
): SnippetPart[] {
  const matches = [...text.matchAll(/[a-z0-9]+/gi)]
    .map((m) => ({ start: m.index, end: m.index + m[0].length, term: m[0].toLowerCase() }))
    .filter((m) => (weights.get(m.term) ?? 0) > 0);
  let from = 0;
  let best = 0;
  for (const first of matches) {
    const near = matches.filter((m) => m.start >= first.start && m.end <= first.start + span);
    const total = [...new Set(near.map((m) => m.term))].reduce((a, t) => a + weights.get(t)!, 0);
    if (total > best + 1e-9) {
      best = total;
      from = first.start;
    }
  }
  // Start at the beginning when that is near enough, else at a word boundary.
  let at = 0;
  if (from > 2 * lead) at = text.indexOf(' ', from - lead) + 1;
  const parts: SnippetPart[] = at > 0 ? [{ text: '… ', hit: false }] : [];
  for (const m of matches) {
    if (m.start < at) continue;
    if (m.start > at) parts.push({ text: text.slice(at, m.start), hit: false });
    parts.push({ text: text.slice(m.start, m.end), hit: true });
    at = m.end;
  }
  if (at < text.length) parts.push({ text: text.slice(at), hit: false });
  return parts;
}

export interface Bm25Hit {
  chunk: number;
  score: number;
  /** One value per distinct query term, in query order. */
  contributions: number[];
}

export interface Bm25Result {
  terms: QueryTerm[];
  /** Chunks with a positive score, best first. Ties keep chunk order, as in Python. */
  hits: Bm25Hit[];
}

// region: bm25
/**
 * Score every chunk against `query` with the exported index.
 * `k1` and `b` default to the values the index was built with; pass others to experiment.
 */
export function bm25Search(
  index: Bm25Index,
  query: string,
  k1: number = index.k1,
  b: number = index.b,
): Bm25Result {
  const distinct = [...new Set(tokenize(query))];
  const terms = distinct.map((term) => ({
    term,
    idf: index.idf[term] ?? 0,
    df: index.postings[term]?.length ?? 0,
  }));

  const rows = new Map<number, number[]>(); // chunk -> contribution per term
  terms.forEach(({ term, idf }, j) => {
    for (const [chunk, tf] of index.postings[term] ?? []) {
      const norm = k1 * (1 - b + (b * index.doc_len[chunk]) / index.avgdl);
      const row = rows.get(chunk) ?? new Array<number>(terms.length).fill(0);
      row[j] = (idf * tf * (k1 + 1)) / (tf + norm);
      rows.set(chunk, row);
    }
  });

  const hits = [...rows.entries()]
    .map(([chunk, contributions]) => ({
      chunk,
      contributions,
      score: contributions.reduce((a, c) => a + c, 0),
    }))
    .filter((hit) => hit.score > 0)
    .sort((x, y) => y.score - x.score || x.chunk - y.chunk);
  return { terms, hits };
}
// endregion

/** Reciprocal rank fusion contribution of one list: 1 / (k + rank), or 0 when absent. */
export function rrfPart(rank: number | null, k: number): number {
  return rank === null ? 0 : 1 / (k + rank);
}

/** "06·2": page number and paragraph number, for when there is no room for the title. */
export function shortLabel(chunk: Chunk): string {
  const [doc, paragraph] = chunk.id.split('#');
  return `${doc.slice(0, 2)}·${paragraph}`;
}

/** "Kitchen and meals ¶2". */
export function longLabel(chunk: Chunk): string {
  return `${chunk.title} ¶${chunk.id.split('#')[1]}`;
}

/** The four rankings the main piece lines up, in pipeline order. */
export const COLUMNS: { id: MethodId; label: string; short: string }[] = [
  { id: 'bm25', label: 'BM25', short: 'BM25' },
  { id: 'dense', label: 'Dense', short: 'Dense' },
  { id: 'rrf', label: 'RRF fusion', short: 'RRF' },
  { id: 'rerank', label: 'Reranked', short: 'Rerank' },
];

export interface BoardCell {
  column: number;
  /** Slot from 0. Slots 0..rows-1 are ranks 1..rows; slot `rows` is the gold chunk parked below. */
  slot: number;
  chunk: number;
  score: number | null;
  /** 1-based rank in the method's list; null when the list does not contain the chunk. */
  rank: number | null;
  /** True for the extra slot that shows where the gold chunk is when it is outside the top rows. */
  parked: boolean;
}

export interface BoardLink {
  chunk: number;
  fromColumn: number;
  fromSlot: number;
  toSlot: number;
  /** The link ends in, or starts from, a parked gold slot. */
  parked: boolean;
}

/**
 * Lay one question out as columns of cells and the links between neighboring columns.
 * Each column shows the method's best `rows` chunks. When the gold chunk is not among them it
 * gets one more slot below, so its path across the methods is never broken.
 */
export function buildBoard(
  question: RankedQuestion,
  rows: number,
  columns: readonly { id: MethodId }[] = COLUMNS,
): { cells: BoardCell[]; links: BoardLink[] } {
  const cells: BoardCell[] = [];
  columns.forEach(({ id }, column) => {
    const top = question.top[id].slice(0, rows);
    top.forEach(([chunk, score], slot) =>
      cells.push({ column, slot, chunk, score, rank: slot + 1, parked: false }),
    );
    if (question.gold !== null && !top.some(([chunk]) => chunk === question.gold)) {
      const beyond = question.top[id].find(([chunk]) => chunk === question.gold);
      cells.push({
        column,
        slot: rows,
        chunk: question.gold,
        score: beyond ? beyond[1] : null,
        rank: question.gold_rank[id],
        parked: true,
      });
    }
  });

  const links: BoardLink[] = [];
  for (let column = 0; column + 1 < columns.length; column++) {
    const next = new Map(
      cells.filter((cell) => cell.column === column + 1).map((cell) => [cell.chunk, cell]),
    );
    for (const cell of cells) {
      if (cell.column !== column) continue;
      const target = next.get(cell.chunk);
      if (target) {
        links.push({
          chunk: cell.chunk,
          fromColumn: column,
          fromSlot: cell.slot,
          toSlot: target.slot,
          parked: cell.parked || target.parked,
        });
      }
    }
  }
  return { cells, links };
}

/** The question the main piece opens on: BM25 misses, dense is close, fusion hurts, rerank fixes. */
export const DEFAULT_QUESTION = 'q18';
