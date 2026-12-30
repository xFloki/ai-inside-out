/** Data shapes and small helpers for the two pieces of the GraphRAG lesson. */
import { clamp, easeOut } from '@core/math';

export const LESSON = 'm07_rag/l10_graph_rag';
export const SOURCE_DIR = 'lessons/m07_rag/l10_graph_rag';

export type Kind = 'one' | 'two_hop' | 'list';
export type Method = 'hybrid' | 'rerank' | 'loop' | 'facts' | 'graph';

export const METHODS: { id: Method; label: string; note: string }[] = [
  { id: 'hybrid', label: 'Hybrid', note: 'BM25 and embeddings, merged by rank.' },
  {
    id: 'rerank',
    label: 'Reranked',
    note: 'Hybrid search, then a cross-encoder reads the best 20.',
  },
  {
    id: 'loop',
    label: 'Two searches',
    note: 'A model reads the best 3 results and writes a second search.',
  },
  {
    id: 'facts',
    label: 'Facts only',
    note: 'The facts closest to the question, and the paragraphs they came from. No links.',
  },
  { id: 'graph', label: 'Graph', note: 'The walk over the graph.' },
];

export const KIND_LABEL: Record<Kind, string> = {
  one: 'One paragraph',
  two_hop: 'Two paragraphs',
  list: 'Everything about X',
};
export const KINDS: Kind[] = ['one', 'two_hop', 'list'];

export interface Chunk {
  id: string;
  title: string;
  heading: string;
  text: string;
}

export interface Question {
  id: string;
  kind: Kind;
  question: string;
  answer: string | null;
  /** The paragraph that holds each fact the question needs. */
  evidence: number[];
  /** For each fact, the quotes that count. */
  quotes: string[][];
  top: Record<Method, number[]>;
  score: Record<Method, number>;
}

export interface MethodsData {
  chunks: Chunk[];
  questions: Question[];
  depth: Record<Kind, number>;
  counts: Record<Kind, number>;
  totals: Record<Method, Record<Kind, number>>;
}

export interface Walk {
  facts: { text: [string, string, string]; chunk: number }[];
  things: string[];
  mentions: number[];
  chunks: number[];
  /** Rank of each drawn paragraph in the final result, or null when the walk never gets there. */
  places: (number | null)[];
  /** Pairs of node positions: things first, then paragraphs. */
  links: [number, number][];
  /** visits[step][node] */
  visits: number[][];
}

export interface WalksData {
  steps: number[];
  walks: Record<string, Walk>;
}

/** "Boats · The fleet": where a paragraph stands in the handbook. */
export function place(chunk: Chunk): string {
  return chunk.heading ? `${chunk.title} · ${chunk.heading}` : chunk.title;
}

/** The share of time per node: this step's numbers, then a move to the next ones in its second half. */
export function visitsAt(visits: number[][], step: number, progress: number): number[] {
  const now = visits[step];
  const next = visits[Math.min(visits.length - 1, step + 1)];
  const t = easeOut(clamp(progress * 2 - 1, 0, 1));
  return now.map((value, i) => value + (next[i] - value) * t);
}

/** A paragraph cut at the first quote it contains, so the quote can be marked. */
export function markQuote(
  text: string,
  quotes: string[][],
): { before: string; quote: string; after: string } {
  for (const quote of quotes.flat()) {
    const at = text.indexOf(quote);
    if (at >= 0) return { before: text.slice(0, at), quote, after: text.slice(at + quote.length) };
  }
  return { before: text, quote: '', after: '' };
}

/** "14 of 24" for questions that are found or not, "92%" for the ones that count a share. */
export function total(data: MethodsData, method: Method, kind: Kind): string {
  const value = data.totals[method][kind];
  return kind === 'list'
    ? `${Math.round((100 * value) / data.counts[kind])}%`
    : `${value} of ${data.counts[kind]}`;
}
