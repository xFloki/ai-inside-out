/**
 * Types and small helpers for the evaluation dashboard. The data is written by
 * lessons/m07_rag/l06_evaluating_rag/export.py (eval.json).
 */
export const LESSON = 'm07_rag/l06_evaluating_rag';

export type Kind = 'keyword' | 'paraphrase' | 'plain' | 'unanswerable';
export type Diagnosis = 'correct' | 'retrieval' | 'generation';

export interface System {
  id: string;
  label: string;
  /** "dense", "lexical", or null for closed book. */
  retriever: string | null;
  /** How many chunks go into the prompt. */
  k: number;
}

export interface Question {
  id: string;
  kind: Kind;
  question: string;
  /** Reference answer; null when the handbook does not say. */
  answer: string | null;
  doc: string | null;
  evidence: string | null;
}

export interface EvalRecord {
  question: string;
  /** Ids of the top chunks, best first (empty for closed book). */
  ranking: number[];
  /** Position of the evidence in the ranking; null when it is not in it. */
  rank: number | null;
  answer: string;
  abstained: boolean;
  /** Rule-based: the key facts are in the answer. */
  correct: boolean;
  /** The judge model's opinion. */
  judged_correct: boolean;
  /** Share of the answer's sentences the judge finds in the context. */
  faithfulness: number;
  /** Share of the answer's content words found in the context. */
  groundedness: number;
  claims: { claim: string; supported: boolean }[];
  diagnosis: Diagnosis;
}

export interface Summary {
  recall_at_k: number;
  mrr: number;
  faithfulness: number;
  groundedness: number;
  correct: number;
  lost_in_retrieval: number;
  lost_in_generation: number;
  judged_correct: number;
  abstained_answerable: number;
  abstained_unanswerable: number;
}

export interface EvalData {
  llm: string;
  embedder: string;
  k_max: number;
  systems: System[];
  questions: Question[];
  chunks: { doc: string; text: string }[];
  records: Record<string, EvalRecord[]>;
  summary: Record<string, Summary>;
  curves: Record<'dense' | 'lexical', { recall: number[]; mrr: number }>;
  agreement: { n: number; agree: number; judge_only: number; rules_only: number };
  worked_example: {
    questions: string[];
    ranks: (number | null)[];
    recall_at_3: number;
    mrr: number;
  };
}

export const KIND_LABEL: Record<Kind, string> = {
  keyword: 'exact codes and names',
  paraphrase: 'reworded',
  plain: 'plain',
  unanswerable: 'no answer in the handbook',
};

export const KINDS: Kind[] = ['keyword', 'paraphrase', 'plain', 'unanswerable'];

/** The three questions the dashboard asks about every answer. */
export const ROWS = [
  { id: 'retrieved', label: 'evidence in the prompt' },
  { id: 'faithful', label: 'answer supported by the prompt' },
  { id: 'correct', label: 'answer correct' },
] as const;
export type RowId = (typeof ROWS)[number]['id'];

/** "full", "part", "none", or "na" when the row does not apply to this question. */
export type CellState = 'full' | 'part' | 'none' | 'na';

/** Did the evidence reach the prompt, that is, is it among the top k chunks? */
export function evidenceInPrompt(record: EvalRecord, k: number): boolean {
  return record.rank !== null && record.rank <= k;
}

export function cellState(
  row: RowId,
  record: EvalRecord,
  question: Question,
  k: number,
): CellState {
  if (row === 'retrieved') {
    if (question.answer === null) return 'na'; // nothing to find
    return evidenceInPrompt(record, k) ? 'full' : 'none';
  }
  if (row === 'faithful') {
    if (record.faithfulness >= 1) return 'full';
    return record.faithfulness > 0 ? 'part' : 'none';
  }
  return record.correct ? 'full' : 'none';
}

/** How the answerable questions of one system split: right, lost in retrieval, lost in generation. */
export function split(
  records: readonly EvalRecord[],
  questions: readonly Question[],
): Record<Diagnosis, number> {
  const answerable = new Set(questions.filter((q) => q.answer !== null).map((q) => q.id));
  const out: Record<Diagnosis, number> = { correct: 0, retrieval: 0, generation: 0 };
  for (const record of records) {
    if (answerable.has(record.question)) out[record.diagnosis] += 1;
  }
  return out;
}

/** One sentence that says what happened to this question on this system. */
export function explain(record: EvalRecord, question: Question, system: System): string {
  if (question.answer === null) {
    return record.abstained
      ? 'The handbook has no answer, and the model said so.'
      : 'The handbook has no answer, and the model answered anyway.';
  }
  if (record.diagnosis === 'correct') {
    return evidenceInPrompt(record, system.k)
      ? 'Correct, and the evidence was in the prompt.'
      : 'Correct, although the evidence was not in the prompt.';
  }
  if (record.diagnosis === 'retrieval') {
    if (system.k === 0) return 'Lost before it started: nothing was retrieved.';
    return record.rank === null
      ? `Lost in retrieval: the evidence is not in the top ${record.ranking.length}.`
      : `Lost in retrieval: the evidence was at rank ${record.rank}, and only the top ${system.k} went into the prompt.`;
  }
  return record.abstained
    ? 'Lost in generation: the evidence was in the prompt and the model said the handbook does not say.'
    : 'Lost in generation: the evidence was in the prompt and the answer is still wrong.';
}

export const questionsOfKind = (questions: readonly Question[], kind: Kind): Question[] =>
  questions.filter((q) => q.kind === kind);
