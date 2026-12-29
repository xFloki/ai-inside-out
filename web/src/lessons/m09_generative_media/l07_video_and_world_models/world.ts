/**
 * The toy world of world.py and the world model of model.py, for the browser. Both are checked
 * against Python in world.test.ts.
 */
import type { Tensor } from '@core/data';

export const LESSON = 'm09_generative_media/l07_video_and_world_models';
export const SIZE = 16;
export const PADDLE = 4;
export type Action = -1 | 0 | 1;
export type ModelName = 'one_frame' | 'short' | 'long';

export interface State {
  x: number;
  y: number;
  vx: number;
  vy: number;
  paddle: number;
  /** What just happened to the ball, for the score. Not part of the rules. */
  event?: 'caught' | 'missed';
}

/** The rules of the game: `step` in world.py. */
export function step(state: State, action: Action): State {
  const paddle = Math.min(Math.max(state.paddle + action, 0), SIZE - PADDLE);
  const nextX = state.x + state.vx;
  let vx = nextX < 0 || nextX >= SIZE ? -state.vx : state.vx;
  let vy = state.y + state.vy < 0 ? -state.vy : state.vy;
  const x = state.x + vx;
  let y = state.y + vy;
  if (y === SIZE - 1) {
    const hit = x - paddle;
    if (hit < 0 || hit >= PADDLE)
      return { x: SIZE / 2, y: 0, vx: 1, vy: 1, paddle, event: 'missed' };
    vx = hit < PADDLE / 2 ? -1 : 1;
    vy = -1;
    y = SIZE - 2;
    return { x, y, vx, vy, paddle, event: 'caught' };
  }
  return { x, y, vx, vy, paddle };
}

export function render(state: State): Float32Array {
  const frame = new Float32Array(SIZE * SIZE);
  frame[state.y * SIZE + state.x] = 1;
  for (let i = 0; i < PADDLE; i++) frame[(SIZE - 1) * SIZE + state.paddle + i] = 1;
  return frame;
}

/** The three layers of one model, taken out of the exported file. */
export interface Network {
  layers: { weight: Float32Array; bias: Float32Array }[];
  frames: 1 | 2;
}

export function pickNetwork(tensors: Record<string, Tensor>, name: ModelName): Network {
  return {
    frames: name === 'one_frame' ? 1 : 2,
    layers: [0, 1, 2].map((i) => ({
      weight: tensors[`${name}.${i}.weight`]!.data as Float32Array,
      bias: tensors[`${name}.${i}.bias`]!.data as Float32Array,
    })),
  };
}

/** One step of the dream: `WorldModel.forward` in model.py, followed by the sigmoid. */
export function predict(
  network: Network,
  before: Float32Array,
  now: Float32Array,
  action: Action,
): Float32Array {
  const pixels = SIZE * SIZE;
  let x = new Float32Array(2 * pixels + 3);
  if (network.frames === 2) x.set(before, 0);
  x.set(now, pixels);
  x[2 * pixels + 1 + action] = 1;
  network.layers.forEach(({ weight, bias }, l) => {
    const out = new Float32Array(bias.length);
    for (let i = 0; i < out.length; i++) {
      let sum = bias[i]!;
      const row = i * x.length;
      for (let j = 0; j < x.length; j++) sum += weight[row + j]! * x[j]!;
      out[i] = l === 2 ? 1 / (1 + Math.exp(-sum)) : Math.max(0, sum);
    }
    x = out;
  });
  return x;
}

/** Right in every pixel, when each one is rounded to on or off. */
export function sameFrame(a: Float32Array, b: Float32Array): boolean {
  return a.every((v, i) => v > 0.5 === b[i]! > 0.5);
}

/** A number in 0..1 that depends only on `n`, so that the autopilot plays the same every time. */
function noise(n: number): number {
  const v = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return v - Math.floor(v);
}

/** Plays a little better than the player of the recorded games: mostly follows the ball, sometimes does something else. */
export function autopilot(state: State, n: number): Action {
  if (noise(n) < 0.2) return (Math.floor(noise(n + 0.5) * 3) - 1) as Action;
  return Math.sign(state.x - (state.paddle + PADDLE / 2 - 1)) as Action;
}

/**
 * The real game and the dream side by side. Both get the same actions. The dream starts from two
 * real frames and then only ever sees its own predictions. Frames are computed when first asked for.
 */
export class Rollout {
  states: State[];
  actions: Action[] = [];
  real: Float32Array[];
  dream: Float32Array[];
  network: Network;

  constructor(start: State, network: Network) {
    this.network = network;
    const second = step(start, 0);
    this.states = [start, second];
    this.actions = [0];
    this.real = this.states.map(render);
    this.dream = [...this.real];
  }

  /** Makes frames up to `n`, asking `choose` for every action that was not played yet. */
  ensure(n: number, choose: (state: State, n: number) => Action): void {
    while (this.states.length <= n) {
      const at = this.states.length - 1;
      const action = (this.actions[at] ??= choose(this.states[at]!, at));
      const next = step(this.states[at]!, action);
      this.states.push(next);
      this.real.push(render(next));
    }
    while (this.dream.length <= n) {
      const at = this.dream.length - 1;
      this.dream.push(
        predict(this.network, this.dream[at - 1]!, this.dream[at]!, this.actions[at]!),
      );
    }
  }

  /** Forgets everything after frame `n`, so that another action can be taken there. */
  rewind(n: number): void {
    const keep = Math.max(1, n);
    this.states.length = Math.min(this.states.length, keep + 1);
    this.real.length = this.states.length;
    this.dream.length = Math.min(this.dream.length, keep + 1);
    this.actions.length = Math.min(this.actions.length, keep);
  }

  /** Dreams the same game again with another model. */
  swap(network: Network): void {
    this.network = network;
    this.dream.length = 2;
  }
}
