/**
 * Types of lora.json (written by lessons/m05_llms/l04_fine_tuning_lora/export.py) and the small
 * pure functions the pieces of this lesson share.
 */

export const LESSON = 'm05_llms/l04_fine_tuning_lora';

export interface Curve {
  steps: number[];
  loss: number[];
}

/** One way of fine-tuning the same pretrained model. */
export interface Run {
  id: string;
  /** 0: no fine-tuning. null: full fine-tuning. Otherwise the LoRA rank. */
  rank: number | null;
  targets: string[];
  trainable_params: number;
  trainable_percent: number;
  /** Loss on held-out text of the new task (the plays in capital letters). */
  loss_new: number;
  /** Loss on held-out text of the old task (the plays as written). */
  loss_old: number;
  loss_old_without_adapter?: number;
  upper_rate: number;
  sample: string;
  curve: Curve;
  A?: number[][];
  B?: number[][];
  delta?: number[][];
  singular_values?: number[];
}

export interface LoraData {
  config: {
    n_params: number;
    n_layer: number;
    d_model: number;
    finetune_steps: number;
    alpha: number;
    ranks: number[];
    target_sets: Record<string, string[]>;
    shown_layer: string;
    prompt: string;
  };
  W0: number[][];
  base: Run;
  full: Run;
  lora: Record<string, Run[]>;
  full_delta_energy: { rank: number; share: number }[];
  full_delta_rank4_error: number;
  small_example: {
    W0: number[][];
    B: number[][];
    A: number[][];
    delta: number[][];
    x: number[];
    Ax: number[];
    BAx: number[];
    W0x: number[];
    Wx: number[];
    full_params: number;
    lora_params: number;
  };
  llm_matrix: { d: number; full_params: number; rows: { rank: number; params: number }[] };
}

export type StopKind = 'base' | 'lora' | 'full';

/** One stop of the scene: a run and what kind of fine-tuning it is. */
export interface Stop {
  kind: StopKind;
  /** Which matrices carry an adapter: a key of `config.target_sets`, or null. */
  where: string | null;
  run: Run;
}

/**
 * The stops of the scene, from fewest numbers trained to most: no fine-tuning, then every LoRA
 * run of the chosen target set by rising rank, then full fine-tuning.
 */
export function stopsFor(data: LoraData, where: string): Stop[] {
  return [
    { kind: 'base', where: null, run: data.base },
    ...data.lora[where].map((run): Stop => ({ kind: 'lora', where, run })),
    { kind: 'full', where: null, run: data.full },
  ];
}

/** Numbers to train for one adapted matrix of shape (dOut, dIn) at rank r: A and B. */
export function loraParamCount(dIn: number, dOut: number, r: number): number {
  return r * (dIn + dOut);
}

/** (alpha / r) · B A, the full-size change two thin matrices stand for. */
export function lowRankUpdate(B: number[][], A: number[][], alpha?: number): number[][] {
  const r = A.length;
  const scale = alpha === undefined ? 1 : alpha / r;
  return B.map((bRow) =>
    A[0].map((_, j) => scale * bRow.reduce((sum, b, k) => sum + b * A[k][j], 0)),
  );
}

/** Matrix times vector. */
export function matVec(M: number[][], x: number[]): number[] {
  return M.map((row) => row.reduce((sum, m, j) => sum + m * x[j], 0));
}

/** How much of the gap between no fine-tuning and full fine-tuning a run closes, 0 to 1. */
export function gapClosed(run: Run, base: Run, full: Run): number {
  return (base.loss_new - run.loss_new) / (base.loss_new - full.loss_new);
}

/** The largest absolute value of a matrix, for a shared color scale. */
export function maxAbs(...matrices: (number[][] | undefined)[]): number {
  let max = 0;
  for (const matrix of matrices)
    for (const row of matrix ?? []) for (const v of row) max = Math.max(max, Math.abs(v));
  return max;
}
