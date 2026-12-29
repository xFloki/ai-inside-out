/**
 * The same three rules as lessons/m15_ai_engineering/l01_choosing_a_model/choosing_a_model.py,
 * so the pieces can answer while a slider moves. choose.test.ts compares both on the real export.
 */

export type SetId = 'plain' | 'mixed';

export interface SetRun {
  right: number;
  /** Typical (median) time of one message. */
  ms: number;
  /** Index of the queue answered, or -1 when the answer is not a queue name. */
  answers: number[];
  confidence: number[];
  times: number[];
}

export interface Model {
  id: string;
  name: string;
  maker: string;
  released: string;
  license: string;
  /** The license does not cover commercial use by large companies. */
  limited: boolean;
  file_mb: number;
  memory_mb: number;
  sets: Record<SetId, SetRun>;
  with_examples: Record<SetId, number>;
}

export interface Message {
  text: string;
  queue: number;
}

export interface Models {
  queues: string[];
  messages: Record<SetId, Message[]>;
  models: Model[];
  picks: Record<SetId, (string | null)[]>;
}

export interface Needs {
  set: SetId;
  /** Right answers needed, of 40. */
  bar: number;
  maxMemoryMb: number;
  /** A company above the revenue limit of the restricted license. */
  large: boolean;
}

/** Why a candidate is out, in the order the page checks, or null while it stands. */
export type Reason = 'license' | 'memory' | 'bar' | null;

export function reasonOut(model: Model, needs: Needs): Reason {
  if (needs.large && model.limited) return 'license';
  if (model.memory_mb > needs.maxMemoryMb) return 'memory';
  if (model.sets[needs.set].right < needs.bar) return 'bar';
  return null;
}

export const bySpeed = (models: readonly Model[], set: SetId): Model[] =>
  [...models].sort((a, b) => a.sets[set].ms - b.sets[set].ms);

/** The fastest candidate that clears the bar and fits. */
export function choose(models: readonly Model[], needs: Needs): Model | null {
  return bySpeed(models, needs.set).find((model) => reasonOut(model, needs) === null) ?? null;
}

/** The messages a model gets wrong, with what it answered. */
export function mistakes(data: Models, model: Model, set: SetId) {
  return data.messages[set]
    .map((message, i) => ({ ...message, answer: model.sets[set].answers[i], index: i }))
    .filter((row) => row.answer !== row.queue);
}

export interface CascadeRow {
  index: number;
  confidence: number;
  smallRight: boolean;
  largeRight: boolean;
}

/** One row per message, from the least sure to the surest answer of the small model. */
export function cascadeRows(data: Models, small: Model, large: Model, set: SetId): CascadeRow[] {
  return data.messages[set]
    .map((message, index) => ({
      index,
      confidence: small.sets[set].confidence[index],
      smallRight: small.sets[set].answers[index] === message.queue,
      largeRight: large.sets[set].answers[index] === message.queue,
    }))
    .sort((a, b) => a.confidence - b.confidence || a.index - b.index);
}

/** Right answers and average time when the `handed` least sure messages go to the large model. */
export function cascade(
  small: Model,
  large: Model,
  set: SetId,
  rows: CascadeRow[],
  handed: number,
) {
  let right = 0;
  let ms = 0;
  for (const [i, row] of rows.entries()) {
    ms += small.sets[set].times[row.index];
    if (i >= handed) {
      right += Number(row.smallRight);
    } else {
      ms += large.sets[set].times[row.index];
      right += Number(row.largeRight);
    }
  }
  return { right, handed, ms: ms / rows.length };
}

/**
 * A percentage that splits the two: above the last confidence handed over, at most the first one
 * kept, with as few digits as that allows. Two answers can be so close that the page cannot show it.
 */
export function cutoff(lastHanded: number, firstKept: number): string {
  for (let digits = 0; digits <= 6; digits++) {
    const text = (Math.floor(firstKept * 100 * 10 ** digits + 1e-9) / 10 ** digits).toFixed(digits);
    if (Number(text) > lastHanded * 100) return `${text}%`;
  }
  return 'a tie';
}
