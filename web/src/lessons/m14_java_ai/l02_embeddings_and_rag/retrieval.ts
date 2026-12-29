/** Types and small helpers for the data written by Export.java of this lesson. */

export interface Chunk {
  id: number;
  title: string;
  text: string;
}
export interface Ranked {
  id: number;
  score: number;
}
export interface Asked {
  k: number;
  inputTokens: number;
  answer: string;
}
export interface Search {
  ranking: Ranked[];
  asked: Asked[];
}
export type EmbedderName = 'words' | 'minilm';
export interface Question {
  text: string;
  /** The chunk with the answer, or null when the runbook does not have it. */
  answerChunk: number | null;
  evidence: string | null;
  search: Record<EmbedderName, Search>;
}
export interface Retrieval {
  system: string;
  chunks: Chunk[];
  allChunksTokens: number;
  questions: Question[];
  vectors: { question: number; questionStart: number[]; chunkStart: number[]; length: number };
}

export const LESSON = 'm14_java_ai/l02_embeddings_and_rag';

/** The position of the chunk with the answer, from 1, or null when there is none. */
export function answerRank(question: Question, embedder: EmbedderName): number | null {
  const i = question.search[embedder].ranking.findIndex((r) => r.id === question.answerChunk);
  return i < 0 ? null : i + 1;
}

/** Splits a text around the words that hold the answer, so they can be marked. */
export function splitEvidence(text: string, evidence: string | null): [string, string, string] {
  const at = evidence ? text.indexOf(evidence) : -1;
  if (!evidence || at < 0) return [text, '', ''];
  return [text.slice(0, at), evidence, text.slice(at + evidence.length)];
}

/** How many answerable questions have their chunk among the k best. */
export function found(questions: readonly Question[], embedder: EmbedderName, k: number): number {
  return questions.filter((q) => (answerRank(q, embedder) ?? Infinity) <= k).length;
}
