/**
 * Types of the l06_reasoning exports, and the small computations the pieces
 * do on them. The shell game itself (`move`, `follow`) mirrors
 * lessons/m05_llms/l06_reasoning/shell_game.py.
 */

export const LESSON = 'm05_llms/l06_reasoning';

/** budget.json */
export interface BudgetData {
  n_problems: number;
  n_swaps: number;
  n_cups: number;
  chance: number;
  depths: number[];
  parameters: Record<string, number>;
  voters: number[];
  budgets: {
    stride: number;
    thinking_tokens: number;
    /** Accuracy of one greedy chain, by number of blocks ("1", "2", "3"). */
    greedy: Record<string, number>;
    /** Accuracy when `voters[i]` sampled chains vote (3-block model). */
    votes: number[];
  }[];
}

export type Swap = [number, number];

export interface Chains {
  greedy: number[];
  confidence: number[];
  sampled: number[][];
}

/** examples.json */
export interface ExamplesData {
  strides: Record<string, number>;
  examples: {
    start: number;
    swaps: Swap[];
    positions: number[];
    chains: Record<string, Chains>;
  }[];
}

/** Where the ball is after cups i and j trade places. */
export function move(ball: number, [i, j]: Swap): number {
  if (ball === i) return j;
  if (ball === j) return i;
  return ball;
}

/** The ball's position after every swap. The last entry is the answer. */
export function follow(start: number, swaps: readonly Swap[]): number[] {
  const positions: number[] = [];
  let ball = start;
  for (const swap of swaps) {
    ball = move(ball, swap);
    positions.push(ball);
  }
  return positions;
}

/**
 * The swap index (1-based count of swaps done) each written token refers to:
 * with a stride of 4 over 12 swaps the model writes after swaps 4, 8 and 12.
 */
export function checkpoints(stride: number, nSwaps: number): number[] {
  const out: number[] = [];
  for (let k = stride; k <= nSwaps; k += stride) out.push(k);
  return out;
}

/** How many chains gave each answer, indexed by cup (index 0 unused). */
export function tally(answers: readonly number[], nCups: number): number[] {
  const counts = new Array<number>(nCups + 1).fill(0);
  for (const answer of answers) counts[answer] += 1;
  return counts;
}

/** The most common answer; ties go to the answer that appeared first (as in reasoning.py). */
export function majorityVote(answers: readonly number[]): number {
  const counts = new Map<number, number>();
  for (const answer of answers) counts.set(answer, (counts.get(answer) ?? 0) + 1);
  let best = answers[0];
  for (const [answer, count] of counts) if (count > (counts.get(best) ?? 0)) best = answer;
  return best;
}

/** Tokens the model writes for one question: thoughts plus the answer, for every chain. */
export function tokensWritten(thinkingTokens: number, chains: number): number {
  return chains * (thinkingTokens + 1);
}
