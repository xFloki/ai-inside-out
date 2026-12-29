/**
 * Types and small helpers for the pattern explorer. The data is written by
 * lessons/m07_rag/l05_advanced_rag/export.py (patterns.json).
 */
import type { FlowEdge, FlowNode } from '@kit';

export const LESSON = 'm07_rag/l05_advanced_rag';

export type PatternId = 'baseline' | 'hyde' | 'contextual' | 'multi_hop';
export type Kind = 'keyword' | 'paraphrase' | 'plain' | 'multihop';

export interface Chunk {
  doc: string;
  title: string;
  heading: string;
  text: string;
  /** The sentence the language model wrote to situate the chunk in its page. */
  context: string;
}

export interface Question {
  id: string;
  kind: Kind;
  question: string;
  answer: string;
  hops: { doc: string; evidence: string[] }[];
}

export interface Result {
  chunk: number;
  score: number;
  /** Index of the hop whose evidence this chunk holds, or -1. */
  hop: number;
}

export interface Run {
  /** Every text that was embedded and searched with. */
  queries: string[];
  /** Multi-hop only: how many results came from the first search. */
  first: number | null;
  results: Result[];
  /** One flag per hop of the question. */
  found: boolean[];
  hit: boolean;
}

export interface PatternsData {
  llm: string;
  embedder: string;
  k: number;
  patterns: PatternId[];
  kinds: Kind[];
  chunks: Chunk[];
  questions: Question[];
  runs: Record<PatternId, Record<string, Run>>;
  summary: Record<PatternId, Record<Kind | 'all', { hits: number; n: number }>>;
}

export interface PatternInfo {
  id: PatternId;
  label: string;
  /** Which part of the pipeline it changes. */
  changes: 'nothing' | 'the query' | 'the index' | 'the loop';
  /** Id of the diagram node the pattern adds, if any. */
  node: string | null;
  /** One line under the diagram. */
  note: string;
}

export const PATTERNS: PatternInfo[] = [
  {
    id: 'baseline',
    label: 'Basic',
    changes: 'nothing',
    node: null,
    note: 'Embed the question, return the 5 nearest chunks.',
  },
  {
    id: 'hyde',
    label: 'HyDE',
    changes: 'the query',
    node: 'hyde',
    note: 'The model writes a made-up answer first. The search uses that text, not the question.',
  },
  {
    id: 'contextual',
    label: 'Contextual',
    changes: 'the index',
    node: 'context',
    note: 'Before indexing, the model writes one sentence per chunk that says where it is from.',
  },
  {
    id: 'multi_hop',
    label: 'Multi-hop',
    changes: 'the loop',
    node: 'read',
    note: 'The model reads the first 3 results and writes a second query for what is still missing.',
  },
];

export const KIND_LABEL: Record<Kind, string> = {
  keyword: 'keyword',
  paraphrase: 'paraphrase',
  plain: 'plain',
  multihop: 'multi-hop',
};

export function patternInfo(id: PatternId): PatternInfo {
  return PATTERNS.find((p) => p.id === id) ?? PATTERNS[0];
}

/**
 * The pipeline as a diagram. The index is built once (top row); a question travels the
 * bottom row. A pattern adds exactly one box, and the arrows route through it.
 */
export function pipeline(pattern: PatternId): { nodes: FlowNode[]; edges: FlowEdge[] } {
  const nodes: FlowNode[] = [
    {
      id: 'pages',
      label: 'handbook',
      sub: '24 pages',
      kind: 'token',
      shape: 'pill',
      x: 0,
      y: 0,
      cx: 0,
      cy: 0,
    },
    { id: 'chunks', label: 'chunk', sub: '209 chunks', kind: 'token', x: 1, y: 0, cx: 0, cy: 1 },
    {
      id: 'index',
      label: 'index',
      sub: 'one vector each',
      kind: 'vector',
      shape: 'store',
      x: 3,
      y: 0,
      cx: 0,
      cy: 3,
    },
    { id: 'question', label: 'question', kind: 'token', shape: 'pill', x: 0, y: 1, cx: 1, cy: 0 },
    {
      id: 'search',
      label: 'search',
      sub: 'nearest 5',
      kind: 'attention',
      x: 3,
      y: 1,
      cx: 1,
      cy: 3,
    },
    { id: 'answer', label: 'model', sub: 'reads, answers', kind: 'prob', x: 5, y: 1, cx: 1, cy: 5 },
  ];
  const edges: FlowEdge[] = [{ from: 'pages', to: 'chunks' }];

  if (pattern === 'contextual') {
    nodes.push({
      id: 'context',
      label: 'add context',
      sub: '1 sentence each',
      kind: 'prob',
      x: 2,
      y: 0,
      cx: 0,
      cy: 2,
    });
    edges.push({ from: 'chunks', to: 'context' }, { from: 'context', to: 'index' });
  } else {
    edges.push({ from: 'chunks', to: 'index' });
  }

  if (pattern === 'hyde') {
    nodes.push({
      id: 'hyde',
      label: 'made-up answer',
      sub: 'written by model',
      kind: 'prob',
      x: 1.5,
      y: 1,
      cx: 1,
      cy: 1.5,
    });
    edges.push({ from: 'question', to: 'hyde' }, { from: 'hyde', to: 'search' });
  } else {
    edges.push({ from: 'question', to: 'search' });
  }

  edges.push({ from: 'index', to: 'search', kind: 'vector' });

  if (pattern === 'multi_hop') {
    nodes.push({
      id: 'read',
      label: 'read, ask again',
      sub: 'second query',
      kind: 'prob',
      x: 4,
      y: 1,
      cx: 1,
      cy: 4,
    });
    edges.push(
      { from: 'search', to: 'read' },
      { from: 'read', to: 'search', curve: 0.45, dashed: true, kind: 'prob' },
      { from: 'read', to: 'answer' },
    );
  } else {
    edges.push({ from: 'search', to: 'answer' });
  }
  return { nodes, edges };
}

/** "2 of 2", or "1 of 1": how much of the evidence a run found. */
export function foundCount(run: Run): { found: number; needed: number } {
  return { found: run.found.filter(Boolean).length, needed: run.found.length };
}

/** Questions of one kind, in the order of the data file. */
export function questionsOfKind(questions: readonly Question[], kind: Kind): Question[] {
  return questions.filter((q) => q.kind === kind);
}

/** Questions that a pattern answers and the basic pipeline misses, and the other way round. */
export function gainsAndLosses(
  data: PatternsData,
  pattern: PatternId,
): { gained: string[]; lost: string[] } {
  const gained: string[] = [];
  const lost: string[] = [];
  for (const q of data.questions) {
    const base = data.runs.baseline[q.id].hit;
    const now = data.runs[pattern][q.id].hit;
    if (now && !base) gained.push(q.id);
    if (base && !now) lost.push(q.id);
  }
  return { gained, lost };
}

/** Short reference to where a chunk comes from: "Power system › Fault codes". */
export function chunkPlace(chunk: Chunk): string {
  return chunk.heading ? `${chunk.title} › ${chunk.heading}` : chunk.title;
}

/** Cut a chunk around the first evidence quote it holds, to highlight it. */
export function splitEvidence(
  text: string,
  quotes: readonly string[],
): { before: string; quote: string; after: string } {
  for (const quote of quotes) {
    const at = text.indexOf(quote);
    if (at >= 0) {
      return { before: text.slice(0, at), quote, after: text.slice(at + quote.length) };
    }
  }
  return { before: text, quote: '', after: '' };
}
