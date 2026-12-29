import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseTensors } from '@core/data';
import {
  autopilot,
  pickNetwork,
  predict,
  render,
  Rollout,
  sameFrame,
  step,
  type Action,
  type State,
} from './world';

const DATA = '../../../../public/data/m09_generative_media/l07_video_and_world_models/';
const read = (name: string) => readFileSync(new URL(DATA + name, import.meta.url));
const check = JSON.parse(read('check.json').toString()).data;
const bytes = read('weights.bin');
const tensors = parseTensors(
  JSON.parse(read('weights.tensors.json').toString()),
  bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
);

describe('the toy world', () => {
  it('follows the same game as Python', () => {
    let state = check.start;
    check.actions.forEach((action: Action, i: number) => {
      state = step(state, action);
      expect([state.y, state.x]).toEqual(check.ball[i + 1]);
      expect(state.paddle).toBe(check.paddle[i + 1]);
    });
  });
});

describe('the dream', () => {
  it('gives the same pixels as PyTorch after 39 steps', () => {
    const network = pickNetwork(tensors, 'long');
    let before = render(check.start);
    let now = render(step(check.start, check.actions[0]));
    for (const action of check.actions.slice(1)) {
      [before, now] = [now, predict(network, before, now, action)];
    }
    now.forEach((v, i) => expect(v).toBeCloseTo(check.dream_last[i], 2));
  });

  it('breaks early for a player the network never watched', () => {
    const start = { x: 3, y: 2, vx: 1, vy: 1, paddle: 6 }; // where DreamGame starts
    const lasts = (play: (state: State, n: number) => Action) => {
      const rollout = new Rollout(start, pickNetwork(tensors, 'long'));
      rollout.ensure(120, play);
      const wrong = rollout.dream.findIndex((d, i) => !sameFrame(d, rollout.real[i]!));
      return wrong < 0 ? 120 : wrong;
    };
    expect(lasts(() => -1)).toBeLessThanOrEqual(10);
    expect(lasts(autopilot)).toBe(120);
  });

  it('can be rewound and played differently', () => {
    const rollout = new Rollout(check.start, pickNetwork(tensors, 'long'));
    rollout.ensure(20, autopilot);
    const first = rollout.states[12]!.paddle;
    rollout.rewind(8);
    expect(rollout.states).toHaveLength(9);
    rollout.ensure(12, () => -1);
    expect(rollout.states[12]!.paddle).toBeLessThan(first);
    expect(rollout.actions).toHaveLength(12);
  });
});
