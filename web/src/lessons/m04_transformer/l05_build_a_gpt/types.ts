import type { GPTConfig } from '@lessons/m04_transformer/_shared/gpt';

export const LESSON = 'm04_transformer/l05_build_a_gpt';

export interface CheckpointInfo {
  /** File name of the weights, e.g. "step_00250". */
  name: string;
  step: number;
  train_loss: number;
  val_loss: number;
  /** Validation loss of the int8 weights the page runs. */
  val_loss_int8: number;
  /** Text written by Python from this checkpoint. */
  sample: string;
}

/** Payload of model.json, written by lessons/m04_transformer/l05_build_a_gpt/export.py. */
export interface ModelInfo {
  config: GPTConfig;
  n_params: number;
  vocab: string[];
  training: { batch_size: number; max_steps: number; seconds: number };
  sample_prompt: string;
  sample_temperature: number;
  checkpoints: CheckpointInfo[];
  train_curve: { step: number[]; loss: number[] };
  evals: { step: number[]; train_loss: number[]; val_loss: number[] };
}
