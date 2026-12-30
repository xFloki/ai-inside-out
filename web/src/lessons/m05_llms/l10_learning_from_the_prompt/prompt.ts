/** Types of the exported data of this lesson, and the small pieces of logic its pictures share. */
export const LESSON = 'm05_llms/l10_learning_from_the_prompt';

export type LabelSet = 'true' | 'invented' | 'swapped';

/** few_shot.json: words sorted into two groups after some examples. */
export interface FewShotFile {
  model: string;
  shots: number[];
  labels: Record<LabelSet, [string, string]>;
  results: Record<LabelSet, { right: number; of: number; prompt: string; answer: string }[]>;
}

export interface CopyRow {
  first_loss: number;
  repeat_loss: number;
  repeat_accuracy: number;
}

export interface CopyCheckpoint extends CopyRow {
  one_back: number;
  after_last_time: number;
  /** [layer][position that asks][position it looks at], for the example string. */
  attention: number[][][];
  /** The most likely next letter after each position. */
  guess: string[];
  p_guess: number[];
}

/** copy.json: a small attention model during training. */
export interface CopyFile {
  example: string;
  period: number;
  steps: number[];
  blind_loss: number;
  one_layer: CopyRow[];
  two_layers: CopyCheckpoint[];
  without: CopyRow[];
}

export interface SecondCopy {
  first_loss: number;
  second_loss: number;
  second_right: number;
}

/** gpt2.json: the copying heads of GPT-2, and what is left without them. */
export interface Gpt2File {
  /** [layer][head]: attention on the token that followed last time. */
  scores: number[][];
  heads_off: number[];
  best: [number, number][];
  random: [number, number][][];
  off_best: SecondCopy[];
  off_random: SecondCopy[][];
}

/** Scores with the heads that are off taken out, so that they are drawn as holes. */
export function withHoles(
  scores: readonly (readonly number[])[],
  off: readonly (readonly [number, number])[],
): number[][] {
  const out = scores.map((row) => [...row]);
  for (const [layer, head] of off) out[layer][head] = NaN;
  return out;
}

export const mean = (values: readonly number[]) =>
  values.reduce((sum, v) => sum + v, 0) / values.length;

/** Splits a few-shot prompt into its solved examples and the word that is left to the model. */
export function promptLines(prompt: string): { examples: string[]; question: string } {
  const lines = prompt.split('\n');
  return { examples: lines.slice(0, -1), question: lines[lines.length - 1] };
}
