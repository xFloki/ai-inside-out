import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { play, pressButton, sigmoid } from './policy';

interface Checkpoint {
  game: number;
  theta: number[];
  moves: number;
  last_state: number[];
}
const { data } = JSON.parse(
  readFileSync(
    new URL(
      '../../../../public/data/m10_reinforcement_learning/l02_policy_gradients/policies.json',
      import.meta.url,
    ),
    'utf8',
  ),
);

describe('cart-pole in the browser', () => {
  for (const [method, checkpoints] of Object.entries<Checkpoint[]>(data.policies)) {
    it(`plays the same games as Python: ${method}`, () => {
      for (const { theta, moves, last_state } of checkpoints) {
        const game = play(theta, 1);
        expect(game.actions).toHaveLength(moves);
        game.states[moves - 1].forEach((v, i) => expect(v).toBeCloseTo(last_state[i], 4));
      }
    });
  }
});

it('a paid button gets likelier, and a baseline makes the worse one less likely', () => {
  expect(sigmoid(pressButton(0, 1, 3, 0))).toBeCloseTo(0.679, 3);
  expect(sigmoid(pressButton(0, 0, 1, 0))).toBeCloseTo(0.438, 3);
  expect(sigmoid(pressButton(0, 0, 1, 2))).toBeCloseTo(0.562, 3);
});
