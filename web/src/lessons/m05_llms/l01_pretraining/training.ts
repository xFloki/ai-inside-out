/**
 * The shape of training.json, exactly as lessons/m05_llms/l01_pretraining/export.py writes it,
 * and the small pure helpers the two pieces of the lesson share.
 */
export const LESSON = 'm05_llms/l01_pretraining';

export interface Checkpoint {
  step: number;
  train_loss: number;
  val_loss: number;
  /** Share of the words in `sample` that occur in the corpus. */
  word_rate: number;
  sample: string;
  /** `[start, end]` of each word of `sample` that occurs in the corpus. */
  known_spans: [number, number][];
  /** For each position of the example window, p(true next character). */
  window_probs: number[];
  /** The distribution over the next character after `context`, one value per `vocab` entry. */
  probs: number[];
}

export interface Training {
  config: {
    n_params: number;
    n_layer: number;
    n_head: number;
    d_model: number;
    block_size: number;
    batch_size: number;
    max_steps: number;
    vocab_size: number;
    corpus_chars: number;
    train_chars: number;
    tokens_per_step: number;
    seconds: number;
    hardware: string;
  };
  vocab: string[];
  prompt: string;
  context: string;
  context_next: string;
  window: string;
  baselines: { uniform: number; unigram: number; bigram: number };
  steps: number[];
  train_loss: number[];
  eval_steps: number[];
  eval_train: number[];
  eval_val: number[];
  checkpoints: Checkpoint[];
}

/** Index of the checkpoint whose step is closest to `step`. */
export function nearestCheckpoint(checkpoints: readonly { step: number }[], step: number): number {
  let best = 0;
  for (let i = 1; i < checkpoints.length; i++) {
    if (Math.abs(checkpoints[i].step - step) < Math.abs(checkpoints[best].step - step)) best = i;
  }
  return best;
}

export interface Run {
  text: string;
  /** True when the run is a word that occurs in the corpus. */
  known: boolean;
}

/** Cuts `sample` into runs of text that are, or are not, words found in the corpus. */
export function splitKnown(sample: string, spans: readonly (readonly [number, number])[]): Run[] {
  const runs: Run[] = [];
  let at = 0;
  for (const [start, end] of spans) {
    if (start > at) runs.push({ text: sample.slice(at, start), known: false });
    runs.push({ text: sample.slice(start, end), known: true });
    at = end;
  }
  if (at < sample.length) runs.push({ text: sample.slice(at), known: false });
  return runs;
}

/** The next-token loss of a window: the mean of −ln p over its positions, in nats. */
export function windowLoss(probs: readonly number[]): number {
  if (probs.length === 0) return 0;
  // A probability exported as 0.0000 is below 0.00005; count it as that, not as infinite loss.
  return probs.reduce((sum, p) => sum - Math.log(Math.max(p, 5e-5)), 0) / probs.length;
}

/** Which of the lesson's landmarks the validation loss has passed. */
export type Stage = 'random' | 'frequencies' | 'pairs' | 'words' | 'fluent';

export function stageOf(checkpoint: Checkpoint, baselines: Training['baselines']): Stage {
  if (checkpoint.step === 0) return 'random';
  if (checkpoint.val_loss > baselines.unigram) return 'frequencies';
  if (checkpoint.val_loss > baselines.bigram) return 'pairs';
  if (checkpoint.word_rate < 0.8) return 'words';
  return 'fluent';
}
