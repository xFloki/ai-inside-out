/**
 * The shape of scaling.json, exactly as lessons/m05_llms/l09_scaling/export.py writes it from
 * scaling.py, and the small pure helpers the scaling piece uses.
 */
export const LESSON = 'm05_llms/l09_scaling';

export interface ScalingRun {
  layers: number;
  width: number;
  params: number;
  budget: number;
  steps: number;
  tokens: number;
  tokens_per_param: number;
  val_loss: number;
  seconds: number;
}

export interface BestAtBudget {
  budget: number;
  /** Size at the bottom of a parabola fitted to loss against log(size). */
  best_params: number;
  best_loss: number;
  best_tokens_per_param: number;
  measured_best_params: number;
  measured_best_loss: number;
}

export interface Scaling {
  runs: ScalingRun[];
  summary: {
    best: BestAtBudget[];
    fit_budgets: number[];
    size_law: { k: number; exponent: number };
    loss_law: { k: number; exponent: number };
  };
  hardware: string;
}

const SUPERSCRIPT = '⁰¹²³⁴⁵⁶⁷⁸⁹';

/** 3e11 as "3 × 10¹¹", 1e12 as "10¹²". */
export function sci(x: number): string {
  const exponent = Math.floor(Math.log10(x) + 1e-9);
  const mantissa = Math.round((x / 10 ** exponent) * 10) / 10;
  const power =
    '10' +
    String(exponent)
      .split('')
      .map((d) => SUPERSCRIPT[Number(d)])
      .join('');
  return mantissa === 1 ? power : `${mantissa} × ${power}`;
}

/** A power law `k * x ** exponent`. */
export function powerLaw(law: { k: number; exponent: number }, x: number): number {
  return law.k * x ** law.exponent;
}

/** The runs of one budget, smallest model first. */
export function runsAt(runs: readonly ScalingRun[], budget: number): ScalingRun[] {
  return runs.filter((r) => r.budget === budget).sort((a, b) => a.params - b.params);
}

/** One training run of the contamination experiment. */
export interface LeakRun {
  name: string;
  /** Next-character accuracy on the 100 passages that were pasted into the training text. */
  leaked_score: number;
  /** The same on the 100 passages that were not. */
  other_score: number;
  score: number;
  /** Passages that share a run of `ngram` characters with the training text. */
  flagged: number;
  flagged_leaked: number;
}

export interface Contamination {
  passages: number;
  leaked: number;
  passage_chars: number;
  ngram: number;
  example: string;
  runs: LeakRun[];
}

/**
 * How many points (in percent) the leaked half gained over the clean run. The two halves of the
 * exam differ a little even when nothing leaked, so the clean run is the fair baseline.
 */
export function leakGain(run: LeakRun, clean: LeakRun): number {
  return 100 * (run.leaked_score - clean.leaked_score);
}
