import type { GPTConfig } from '@lessons/m04_transformer/_shared/gpt';
import type { SamplingConfig } from './sampling';

export const LESSON = 'm04_transformer/l06_generation';

/** Payload of model.json, written by lessons/m04_transformer/l06_generation/export.py. */
export interface ModelInfo {
  config: GPTConfig;
  n_params: number;
  vocab: string[];
  step: number;
  val_loss: number;
}

/** Payload of sweep.json: the same prompt generated at each temperature, measured. */
export interface Sweep {
  prompt: string;
  length: number;
  rows: {
    temperature: number;
    text: string;
    entropy_bits: number;
    log_prob_per_char: number;
    real_word_rate: number;
    repeat_rate: number;
  }[];
}

export interface BeamCandidate {
  /** Index of the beam (in the previous step's survivors) this candidate extends. */
  parent: number;
  token: number;
  char: string;
  /** Total log-probability of the sequence so far. */
  score: number;
  kept: boolean;
}

/** Payload of beam.json. */
export interface BeamData {
  prompt: string;
  tree: { width: number; steps: BeamCandidate[][] };
  length: number;
  comparison: {
    kind: 'beam' | 'sample';
    text: string;
    log_prob: number;
    real_word_rate: number;
    repeat_rate: number;
    width?: number;
    temperature?: number;
    seed?: number;
  }[];
}

export interface Preset {
  name: string;
  config: SamplingConfig;
}

export const PRESETS: Preset[] = [
  {
    name: 'Greedy',
    config: { temperature: 0, top_k: 0, top_p: 1, repetition_penalty: 1, penalty_window: 64 },
  },
  {
    name: 'Focused',
    config: { temperature: 0.6, top_k: 0, top_p: 0.9, repetition_penalty: 1, penalty_window: 64 },
  },
  {
    name: 'Plain',
    config: { temperature: 1, top_k: 0, top_p: 1, repetition_penalty: 1, penalty_window: 64 },
  },
  {
    name: 'Wild',
    config: { temperature: 1.6, top_k: 0, top_p: 1, repetition_penalty: 1, penalty_window: 64 },
  },
];
