/**
 * The cart-pole physics and the policy of lessons/m10_reinforcement_learning/l02_policy_gradients,
 * so that the page can play new games with the trained policies. policy.test.ts replays the
 * exported Python games and compares them.
 */
import { createRng } from '@core/rng';

/** Position, speed, angle, angular speed. */
export type State = [number, number, number, number];

const DT = 0.02;
const MAX_X = 2.4;
const MAX_ANGLE = (12 * Math.PI) / 180;
export const MAX_STEPS = 500;
export const TRACK = MAX_X;
export const sigmoid = (z: number) => 1 / (1 + Math.exp(-z));

export function step([x, v, angle, spin]: State, action: number): [State, boolean] {
  const force = action === 1 ? 10 : -10;
  const [sin, cos, total] = [Math.sin(angle), Math.cos(angle), 1.1];
  const push = (force + 0.05 * spin ** 2 * sin) / total;
  const angleAcc = (9.8 * sin - cos * push) / (0.5 * (4 / 3 - (0.1 * cos ** 2) / total));
  const xAcc = push - (0.05 * angleAcc * cos) / total;
  const next: State = [x + DT * v, v + DT * xAcc, angle + DT * spin, spin + DT * angleAcc];
  return [next, Math.abs(next[0]) > MAX_X || Math.abs(next[2]) > MAX_ANGLE];
}

export function probRight(theta: readonly number[], [x, v, angle, spin]: State): number {
  return sigmoid(
    (theta[0] * x) / 2.4 +
      (theta[1] * v) / 2 +
      (theta[2] * angle) / 0.21 +
      (theta[3] * spin) / 2 +
      theta[4],
  );
}

export interface Play {
  /** The state before every move, and the state after the last one. */
  states: State[];
  /** The probability of pushing right at every move. */
  p: number[];
  actions: number[];
  /** False when the pole was still up at the end. */
  lost: boolean;
}

/** Plays one game. A shove adds `shove` radians per second to the pole at move `shoveAt`. */
export function play(theta: readonly number[], seed: number, shove = 0, shoveAt = 150): Play {
  const rng = createRng(seed);
  let state = [0, 0, 0, 0].map(() => 0.1 * rng() - 0.05) as State;
  const out: Play = { states: [state], p: [], actions: [], lost: false };
  for (let t = 0; t < MAX_STEPS && !out.lost; t++) {
    if (t === shoveAt && shove) state = [state[0], state[1], state[2], state[3] + shove];
    const p = probRight(theta, state);
    const action = rng() < p ? 1 : 0;
    const [next, lost] = step(state, action);
    out.p.push(p);
    out.actions.push(action);
    out.states.push(next);
    out.lost = lost;
    state = next;
  }
  return out;
}

/** The two buttons of the Intuition section: the logit after one press. */
export function pressButton(
  z: number,
  action: 0 | 1,
  reward: number,
  baseline: number,
  lr = 0.5,
): number {
  return z + lr * (reward - baseline) * (action - sigmoid(z));
}
