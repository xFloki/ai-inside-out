/**
 * Types and small helpers for the chat replay. The data is written by
 * lessons/m13_capstones/c01_chat_with_your_documents/export.py.
 */
import type { FlowEdge, FlowMessage, FlowNode } from '@kit';

export const LESSON = 'm13_capstones/c01_chat_with_your_documents';

export interface Hit {
  chunk: number;
  score: number;
  /** 1 = best in the dense ranking; null when outside its candidates. */
  dense_rank: number | null;
  bm25_rank: number | null;
}

export interface Turn {
  /** What the user typed. */
  message: string;
  /** The standalone question that was searched and answered. */
  question: string;
  /** Top chunk ids by meaning (dense vectors). */
  dense: number[];
  /** Top chunk ids by shared words (BM25). */
  keyword: number[];
  /** The fused ranking that goes on. */
  hits: Hit[];
  /** Chunk ids in the prompt, in order: source 1, 2, … */
  sources: number[];
  prompt: string;
  prompt_tokens: number;
  answer: string;
  /** Source numbers the answer cites. */
  cited: number[];
  /** Sentences of the answer with no citation. */
  uncited: string[];
}

export interface Conversation {
  llm: string;
  embedder: string;
  n_files: number;
  n_chunks: number;
  k: number;
  max_context_tokens: number;
  system: string;
  turns: Turn[];
  chunks: Record<string, { source: string; headings: string; text: string }>;
}

export interface Retrieval {
  n: number;
  ks: number[];
  hits: Record<'dense' | 'bm25' | 'hybrid', number[]>;
}

/** The five things that happen in one turn, in order. One scene step each. */
export const STAGES = [
  { id: 'message', label: 'Message' },
  { id: 'rewrite', label: 'Rewrite' },
  { id: 'search', label: 'Search' },
  { id: 'prompt', label: 'Prompt' },
  { id: 'answer', label: 'Answer' },
] as const;
export type StageId = (typeof STAGES)[number]['id'];

/** Seconds per stage when the replay plays. */
export const STAGE_SECONDS = 2.4;

export const NODES: FlowNode[] = [
  { id: 'message', label: 'message', kind: 'token', shape: 'pill', x: 0, y: 0, cx: 0, cy: 0 },
  {
    id: 'rewrite',
    label: 'rewrite',
    sub: 'standalone question',
    kind: 'prob',
    x: 1,
    y: 0,
    cx: 1,
    cy: 0,
  },
  {
    id: 'search',
    label: 'search',
    sub: 'meaning + words',
    kind: 'attention',
    x: 2,
    y: 0,
    cx: 1,
    cy: 1,
  },
  {
    id: 'prompt',
    label: 'prompt',
    sub: 'numbered sources',
    kind: 'token',
    x: 3,
    y: 0,
    cx: 0,
    cy: 1,
  },
  {
    id: 'answer',
    label: 'answer',
    sub: 'with citations',
    kind: 'prob',
    shape: 'pill',
    x: 4,
    y: 0,
    cx: 0,
    cy: 2,
  },
];

export const EDGES: FlowEdge[] = [
  { from: 'message', to: 'rewrite' },
  { from: 'rewrite', to: 'search' },
  { from: 'search', to: 'prompt' },
  { from: 'prompt', to: 'answer' },
];

const TRAVELS: Omit<FlowMessage, 'at' | 'duration'>[] = [
  { edge: ['message', 'rewrite'], label: 'text' },
  { edge: ['rewrite', 'search'], label: 'question' },
  { edge: ['search', 'prompt'], label: 'top chunks', kind: 'attention' },
  { edge: ['prompt', 'answer'], label: 'tokens', kind: 'prob' },
];

/** What travels into each stage, timed so it arrives while that stage is the current step. */
export const MESSAGES: FlowMessage[] = TRAVELS.map((message, i) => ({
  ...message,
  at: (i + 1) * STAGE_SECONDS,
  duration: STAGE_SECONDS * 0.45,
}));

export type AnswerPart = { text: string } | { cite: number };

/** Cut an answer into text and citation marks: "At 9:00 [1]." → text, cite 1, text. */
export function splitCitations(answer: string): AnswerPart[] {
  const parts: AnswerPart[] = [];
  let last = 0;
  for (const match of answer.matchAll(/\[(\d+)\]/g)) {
    if (match.index > last) parts.push({ text: answer.slice(last, match.index) });
    parts.push({ cite: Number(match[1]) });
    last = match.index + match[0].length;
  }
  if (last < answer.length) parts.push({ text: answer.slice(last) });
  return parts;
}

/** Source number (1, 2, …) of a chunk in the prompt of a turn, or null when it was not used. */
export function sourceNumber(turn: Turn, chunk: number): number | null {
  const at = turn.sources.indexOf(chunk);
  return at < 0 ? null : at + 1;
}

/** True when the question that was searched differs from what the user typed. */
export function wasRewritten(turn: Turn): boolean {
  return turn.question.trim() !== turn.message.trim();
}

/** File name without its number and extension: "04_power_system.md" → "power system". */
export function sourceName(file: string): string {
  return file
    .replace(/\.(md|txt)$/i, '')
    .replace(/^\d+_/, '')
    .replaceAll('_', ' ');
}
