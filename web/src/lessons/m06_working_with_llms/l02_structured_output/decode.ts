/**
 * Browser side of the structured output lesson: the shapes of the exported data
 * and the masked softmax, small enough to run on every click.
 *
 * Python: lessons/m06_working_with_llms/l02_structured_output/constrain.py
 */

export interface Row {
  token: string;
  /** Probability the model gave the token. */
  p: number;
  /** Does the grammar allow it here? */
  ok: boolean;
  /** Probability after the forbidden tokens are gone. */
  after: number;
}

export interface Step {
  place: string;
  next_chars: string;
  allowed: number;
  /** Probability on allowed tokens before the mask. */
  kept: number;
  picked: string;
  /** 1 when the model's favorite was picked. */
  rank: number;
  rows: Row[];
}

export interface SceneData {
  id: string;
  told: boolean;
  message: string;
  free: string;
  free_grade: { parses: boolean; valid: boolean };
  constrained: string;
  steps: Step[];
}

export interface Decoding {
  model: string;
  text_tokens: number;
  states: number;
  scenes: SceneData[];
}

export interface Toy {
  vocab: string[];
  steps: { logits: number[]; allowed: number[]; next_chars: string; picked: number }[];
}

/** Tokens in each scene of decoding.json. A timeline needs its length before the data arrives. */
export const SCENE_STEPS: Record<string, number> = { country: 31, charged: 37, untold: 48 };

export const SUMMARY_LIMIT = 60;

/** Softmax over the allowed entries; the others count as minus infinity and get 0. */
export function maskedSoftmax(logits: readonly number[], allowed: readonly boolean[]): number[] {
  const best = Math.max(...logits.filter((_, i) => allowed[i]));
  const exp = logits.map((z, i) => (allowed[i] ? Math.exp(z - best) : 0));
  const total = exp.reduce((a, b) => a + b, 0);
  return exp.map((e) => (total > 0 ? e / total : 0));
}

/** Characters the summary can still take after `text`, or null outside the summary. */
export function roomLeft(text: string): number | null {
  const opening = '"summary": "';
  const at = text.indexOf(opening);
  if (at < 0) return null;
  const inside = text.slice(at + opening.length);
  return inside.includes('"') ? null : SUMMARY_LIMIT - [...inside].length;
}

/** A probability as people read it: never "0.0%" for something that is not zero. */
export function pct(p: number): string {
  if (p <= 0) return '0%';
  if (p < 0.001) return '<0.1%';
  if (p > 0.999 && p < 1) return '>99.9%';
  return `${(p * 100).toFixed(p === 1 ? 0 : 1)}%`;
}

/** The same for recorded values, which were rounded to four decimals: a softmax never gives 0 or 1. */
export function recordedPct(p: number): string {
  return pct(Math.min(0.99995, Math.max(0.00001, p)));
}

/** A token with its invisible characters drawn: a space as ·, a line break as ↵. */
export function show(token: string): string {
  return token.replaceAll(' ', '·').replaceAll('\n', '↵').replaceAll('\t', '⇥');
}

export interface MaskCheck {
  /** Struck out although it fits. */
  tooStrict: number[];
  /** Left in although it breaks the format. */
  tooLoose: number[];
}

/** Compare a learner's mask with the grammar's. */
export function checkMask(mine: readonly boolean[], allowed: readonly number[]): MaskCheck {
  const right = new Set(allowed);
  const indexes = mine.map((_, i) => i);
  return {
    tooStrict: indexes.filter((i) => !mine[i] && right.has(i)),
    tooLoose: indexes.filter((i) => mine[i] && !right.has(i)),
  };
}

/** One sentence about the first mistake, or null when the mask is right. */
export function hintFor(check: MaskCheck, vocab: readonly string[], next: string): string | null {
  if (check.tooLoose.length) {
    const token = vocab[check.tooLoose[0]];
    return next.includes(token[0])
      ? `${show(token)} starts well, but its next character breaks the format. A token goes in whole or not at all.`
      : `${show(token)} can't come here: the next character has to be ${[...next].map(show).join(' or ')}.`;
  }
  if (check.tooStrict.length) {
    const token = vocab[check.tooStrict[0]];
    return `${show(token)} would fit: every one of its characters follows the format.`;
  }
  return null;
}
