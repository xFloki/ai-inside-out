/**
 * Types of the files that lessons/m07_rag/l03_chunking/export.py writes, and the
 * small amount of logic the pieces need to draw them: turning chunk offsets
 * into runs of text, and deciding what a chunking did to one evidence quote.
 */

export const LESSON = 'm07_rag/l03_chunking';
export const SOURCE = 'lessons/m07_rag/l03_chunking/export.py';

export type StrategyId = 'fixed' | 'sentence' | 'recursive' | 'structure';
export type MetricId =
  | 'recall_at_1'
  | 'recall_at_3'
  | 'recall_at_5'
  | 'mrr'
  | 'cut'
  | 'n_chunks'
  | 'mean_words'
  | 'context_words_at_3'
  | 'redundancy'
  | 'over_limit';

/** A value for every configuration, indexed [size index][overlap index]. */
export type Grid<T> = T[][];

/** Character offsets into a page: `text.slice(start, end)`. */
export type Span = readonly [start: number, end: number];

export interface StrategyInfo {
  id: StrategyId;
  label: string;
}

export interface SweepFile {
  embedder: string;
  strategies: StrategyInfo[];
  /** Chunk sizes of the grid, in words. */
  sizes: number[];
  /** Overlaps of the grid, as a fraction of the size. */
  overlaps: number[];
  n_documents: number;
  corpus_words: number;
  questions: { id: string; kind: string; question: string; doc: string }[];
  metrics: Record<StrategyId, Record<MetricId, Grid<number | null>>>;
  /** Rank of every question's evidence; 0 means no chunk contains it. */
  ranks: Record<StrategyId, Grid<number[]>>;
}

export interface PageQuestion {
  id: string;
  question: string;
  answer: string;
  evidence: [number, number];
  /** Rank at which the chunk with the evidence is retrieved; 0 means the evidence was cut. */
  rank: Record<StrategyId, Grid<number>>;
  /** The best-scored chunk: [document index, start, end]. */
  top1: Record<StrategyId, Grid<[number, number, number]>>;
}

export interface Page {
  id: string;
  title: string;
  text: string;
  /** Flat chunk offsets per configuration: [start0, end0, start1, end1, …]. */
  chunks: Record<StrategyId, Grid<number[]>>;
  /** Heading path of every structure-aware chunk. */
  contexts: Grid<string[]>;
  questions: PageQuestion[];
}

export interface DocumentFile {
  embedder: string;
  strategies: StrategyInfo[];
  sizes: number[];
  overlaps: number[];
  /** Title of every handbook page, by document index. */
  titles: string[];
  pages: Page[];
}

export interface TruncationSummary {
  n: number;
  recall_at_1: number | null;
  recall_at_3: number | null;
  mrr: number | null;
}

export interface TruncationFile {
  embedder: string;
  /** What the model reads by default, special tokens included. */
  max_tokens: number;
  tokens_per_word: number;
  words_at_limit: number;
  limits: number[];
  results: {
    limit: number;
    recall_at_1: number;
    recall_at_3: number;
    mrr: number;
    seen: TruncationSummary;
    unseen: TruncationSummary;
  }[];
  pages: { id: string; title: string; words: number; tokens: number }[];
  /** `evidence_token`: how many tokens into its page the evidence ends. `ranks`: one per limit. */
  questions: { id: string; doc: string; evidence_token: number; ranks: number[] }[];
}

/** The sweep sets overlap as a fraction of the size; this is the number of words it means. */
export function overlapWords(size: number, fraction: number): number {
  return Math.round(size * fraction);
}

/** [start0, end0, start1, end1, …] → [[start0, end0], [start1, end1], …]. */
export function toSpans(flat: readonly number[]): Span[] {
  const spans: Span[] = [];
  for (let i = 0; i + 1 < flat.length; i += 2) spans.push([flat[i], flat[i + 1]]);
  return spans;
}

/** A run of text that lies in the same chunks from its first to its last character. */
export interface Segment {
  start: number;
  end: number;
  /** Indices of the chunks that contain this run: none (a gap), one, or more (an overlap). */
  chunks: number[];
  /** Chunks whose first character is the first character of this run. */
  starts: number[];
  /** The run is part of the highlighted span (the evidence quote). */
  marked: boolean;
}

/**
 * Cuts a text of `length` characters wherever a chunk starts or ends (and at
 * the ends of `mark`), so each piece can be drawn with one style.
 * The segments are in order and cover the text exactly once.
 */
export function segments(length: number, spans: readonly Span[], mark?: Span | null): Segment[] {
  const points = new Set<number>([0, length]);
  for (const [a, b] of spans) {
    points.add(a);
    points.add(b);
  }
  if (mark) {
    points.add(mark[0]);
    points.add(mark[1]);
  }
  const cuts = [...points].filter((p) => p >= 0 && p <= length).sort((a, b) => a - b);
  const out: Segment[] = [];
  for (let i = 0; i + 1 < cuts.length; i++) {
    const start = cuts[i];
    const end = cuts[i + 1];
    const chunks: number[] = [];
    const starts: number[] = [];
    spans.forEach(([a, b], index) => {
      if (a <= start && end <= b) chunks.push(index);
      if (a === start) starts.push(index);
    });
    out.push({
      start,
      end,
      chunks,
      starts,
      marked: mark ? mark[0] <= start && end <= mark[1] : false,
    });
  }
  return out;
}

/** What a chunking did to one quote. */
export interface EvidenceState {
  /** Index of the first chunk that contains the whole quote, or null when none does. */
  holder: number | null;
  /** Chunks that contain some of the quote but not all of it. */
  partial: number[];
}

/** The same test as `relevant_chunks` in evaluate.py: a chunk counts only if it holds the whole quote. */
export function evidenceState(spans: readonly Span[], evidence: Span): EvidenceState {
  let holder: number | null = null;
  const partial: number[] = [];
  spans.forEach(([a, b], index) => {
    if (a <= evidence[0] && evidence[1] <= b) {
      if (holder === null) holder = index;
    } else if (a < evidence[1] && evidence[0] < b) {
      partial.push(index);
    }
  });
  return { holder, partial };
}

/** Every chunk that contains the whole quote. With overlap there can be more than one. */
export function holders(spans: readonly Span[], evidence: Span): number[] {
  return spans.flatMap(([a, b], index) => (a <= evidence[0] && evidence[1] <= b ? [index] : []));
}

/** Index of the chunk with exactly these offsets, or -1. */
export function findSpan(spans: readonly Span[], start: number, end: number): number {
  return spans.findIndex(([a, b]) => a === start && b === end);
}

/** Number of whitespace-separated words, as `n_words` in chunkers.py counts them. */
export function countWords(text: string): number {
  const trimmed = text.trim();
  return trimmed === '' ? 0 : trimmed.split(/\s+/).length;
}

/** A question of the truncation experiment at one token limit. */
export interface TruncationPoint {
  id: string;
  doc: string;
  /** Tokens into its page at which the evidence ends. */
  token: number;
  rank: number;
  /** The evidence ends inside what the model reads (two places go to special tokens). */
  seen: boolean;
}

export function truncationPoints(file: TruncationFile, limitIndex: number): TruncationPoint[] {
  const limit = file.limits[limitIndex];
  return file.questions.map((q) => ({
    id: q.id,
    doc: q.doc,
    token: q.evidence_token,
    rank: q.ranks[limitIndex],
    seen: q.evidence_token <= limit - 2,
  }));
}

/**
 * Vertical offsets that keep dots of the same row from hiding each other: a dot closer than
 * `gap` to one already placed moves up, then down, by `step`. Same order as the input.
 */
export function dodge(
  dots: readonly { x: number; row: number }[],
  gap: number,
  step: number,
): number[] {
  const offsets = new Array<number>(dots.length).fill(0);
  const placed: number[] = [];
  const order = dots.map((_, i) => i).sort((a, b) => dots[a].x - dots[b].x || a - b);
  for (const i of order) {
    const taken = placed
      .filter((j) => dots[j].row === dots[i].row && Math.abs(dots[j].x - dots[i].x) < gap)
      .map((j) => offsets[j]);
    offsets[i] = [0, -step, step, -2 * step, 2 * step].find((o) => !taken.includes(o)) ?? 0;
    placed.push(i);
  }
  return offsets;
}
