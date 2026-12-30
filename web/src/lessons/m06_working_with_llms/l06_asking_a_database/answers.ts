/** The shape of answers.json, and small helpers the pieces of this lesson share. */
export const LESSON = 'm06_working_with_llms/l06_asking_a_database';

export type Cell = string | number | null;
export interface Shown {
  columns: string[];
  rows: Cell[][];
  /** How many rows there were. `rows` holds the first few. */
  n: number;
}
export type Verdict = 'right' | 'lucky' | 'wrong' | 'error';
export type Prompt = 'tables' | 'rows' | 'notes';
export interface Run {
  tries: { sql: string; error: string | null }[];
  verdict: Verdict;
  answer: Shown | null;
}
export interface Answers {
  models: string[];
  prompts: Record<Prompt | 'instruction', string>;
  questions: { id: string; text: string; sql: string; answer: Shown }[];
  runs: Record<string, Record<Prompt, Record<string, Run>>>;
  requests: { id: string; text: string; sql: Record<string, string> }[];
}

export const cell = (value: Cell): string =>
  value === null
    ? 'NULL'
    : typeof value === 'number'
      ? value.toLocaleString('en-US', { maximumFractionDigits: 2 })
      : value;

/** A lucky hit is right on this store and wrong on another one, so the query is wrong. */
export const isWrong = (v: Verdict) => v === 'wrong' || v === 'lucky';
