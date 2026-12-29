import type { TestQuestion } from '@kit/exercises/questions';

/** A question of a final test: a module test question that says which lesson teaches it. */
export type FinalQuestion = TestQuestion & {
  /** The lesson to review after a wrong answer, e.g. "m04_transformer/l06_generation". */
  lesson: string;
  /** A run of runs.json, drawn under the question. */
  run?: RunName;
};

export type RunName =
  | 'healthy'
  | 'lr_too_high'
  | 'lr_too_low'
  | 'overfit'
  | 'zero_init'
  | 'shuffled_labels'
  | 'sorted_batches';

/** The curves of one training run, written by lessons/common/final_tests/export.py. */
export interface RunLog {
  step: number[];
  train: number[];
  val: number[];
  train_accuracy: number[];
  val_accuracy: number[];
}

/** One open problem of the test "Think it through yourself". */
export interface ThinkProblem {
  /** Unique in the test. Lowercase letters, digits and dashes: answers are saved under it. */
  id: string;
  title: string;
  /** The situation, one paragraph per entry. */
  situation: string[];
  /** What to do, in one or two sentences. */
  task: string;
  /** Opened one at a time, from a nudge to almost the answer. */
  hints: string[];
  /** One way to answer well, one paragraph per entry. */
  answer: string[];
  /** What a good answer mentions. The learner ticks these against their own answer. */
  points: string[];
  /** The mistake many people make here. */
  trap: string;
  /** Lessons that prepare for it. */
  lessons: string[];
}
