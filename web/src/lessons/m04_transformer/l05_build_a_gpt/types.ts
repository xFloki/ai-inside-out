import type { GPTConfig } from '@lessons/m04_transformer/_shared/gpt';

export const LESSON = 'm04_transformer/l05_build_a_gpt';

export interface CheckpointInfo {
  /** File name of the weights, e.g. "step_00250". */
  name: string;
  step: number;
  train_loss: number;
  /** Loss on held-out text, measured during training. */
  val_loss: number;
  /** Loss on one fixed set of held-out windows with the float32 weights... */
  val_loss_float32: number;
  /** ...and with the int8 weights the page runs. */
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

/** Payload of anatomy.json, written by export.py from anatomy.py. */
export interface Anatomy {
  windows: number;
  window_length: number;
  /** Share of the characters that are line breaks. */
  newline_rate: number;
  /** How many positions back each entry of `by_offset` looks: 0, 1, 2, ... */
  offsets: number[];
  heads: { layer: number; head: number; by_offset: number[]; to_newline: number }[];
  stops: { label: string; loss: number; accuracy: number }[];
  /** The whole model with one sublayer switched off, one row per sublayer. */
  without: { label: string; loss: number; accuracy: number }[];
}
