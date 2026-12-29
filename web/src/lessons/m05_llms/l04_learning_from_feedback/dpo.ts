/**
 * Direct Preference Optimization on the toy policy of the lesson, in the browser.
 *
 * A line-by-line port of train_dpo in
 * lessons/m05_llms/l04_learning_from_feedback/learning_from_feedback.py, so the piece can retrain
 * when the learner changes the pairs or β. dpo.test.ts checks it against the Python export.
 */
export const LESSON = 'm05_llms/l04_learning_from_feedback';

/** A preference: `[winner, loser]`, as indices into the list of replies. */
export type Pair = readonly [number, number];

export interface History {
  /** Per step, step 0 included: the logits of the policy. */
  logits: number[][];
  /** Per step: the probabilities of the policy. */
  probs: number[][];
  /** Per step: the mean DPO loss over the pairs. */
  loss: number[];
  /** Per step: KL(π ‖ π_ref), how far the policy has moved from the reference. */
  kl: number[];
  /** Per step: the margin h of every pair. */
  margins: number[][];
}

export function logSoftmax(logits: readonly number[]): number[] {
  const max = Math.max(...logits);
  const logSum = Math.log(logits.reduce((sum, z) => sum + Math.exp(z - max), 0));
  return logits.map((z) => z - max - logSum);
}

export function softmax(logits: readonly number[]): number[] {
  return logSoftmax(logits).map(Math.exp);
}

export const sigmoid = (z: number): number => 1 / (1 + Math.exp(-z));

/** −log σ(z), computed without overflow. */
export const softplusNeg = (z: number): number =>
  Math.max(-z, 0) + Math.log1p(Math.exp(-Math.abs(z)));

/** h: how much more the policy favors the winner over the loser than the reference does. */
export function dpoMargin(
  logits: readonly number[],
  refLogits: readonly number[],
  [winner, loser]: Pair,
): number {
  const logPi = logSoftmax(logits);
  const logRef = logSoftmax(refLogits);
  return logPi[winner] - logRef[winner] - (logPi[loser] - logRef[loser]);
}

/** One step of gradient descent on the mean DPO loss over the pairs. Returns new logits. */
export function dpoStep(
  logits: readonly number[],
  refLogits: readonly number[],
  pairs: readonly Pair[],
  beta: number,
  lr: number,
): number[] {
  const grad = logits.map(() => 0);
  for (const pair of pairs) {
    const push = (beta * (1 - sigmoid(beta * dpoMargin(logits, refLogits, pair)))) / pairs.length;
    grad[pair[0]] -= push; // descent subtracts this: the winner's logit goes up
    grad[pair[1]] += push; // and the loser's goes down by the same amount
  }
  return logits.map((z, i) => z - lr * grad[i]);
}

export function klDivergence(logits: readonly number[], refLogits: readonly number[]): number {
  const logPi = logSoftmax(logits);
  const logRef = logSoftmax(refLogits);
  return logPi.reduce((sum, lp, i) => sum + Math.exp(lp) * (lp - logRef[i]), 0);
}

export interface TrainOptions {
  beta: number;
  lr: number;
  steps: number;
  /** Where the policy starts. Default: at the reference. */
  logits?: readonly number[];
}

/** Train the policy on the pairs and record every step, step 0 included. */
export function trainDpo(
  refLogits: readonly number[],
  pairs: readonly Pair[],
  { beta, lr, steps, logits: start }: TrainOptions,
): History {
  let logits = [...(start ?? refLogits)];
  const history: History = { logits: [], probs: [], loss: [], kl: [], margins: [] };
  for (let step = 0; step <= steps; step++) {
    const margins = pairs.map((pair) => dpoMargin(logits, refLogits, pair));
    history.logits.push(logits);
    history.probs.push(softmax(logits));
    history.loss.push(
      pairs.length === 0
        ? 0
        : margins.reduce((sum, h) => sum + softplusNeg(beta * h), 0) / pairs.length,
    );
    history.kl.push(klDivergence(logits, refLogits));
    history.margins.push(margins);
    if (step < steps && pairs.length > 0) logits = dpoStep(logits, refLogits, pairs, beta, lr);
  }
  return history;
}
