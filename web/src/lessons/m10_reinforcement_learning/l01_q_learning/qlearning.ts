/**
 * Q-learning on the dungeon level, move for move the same as
 * lessons/m10_reinforcement_learning/l01_q_learning/q_learning.py (qlearning.test.ts replays the
 * exported Python run and compares every number).
 */
import { createRng } from '@core/rng';

/** Row and column change of each action: up, right, down, left. */
export const MOVES = [
  [-1, 0],
  [0, 1],
  [1, 0],
  [0, -1],
] as const;
export const ACTION_NAMES = ['up', 'right', 'down', 'left'] as const;
const MAX_STEPS = 100;

export interface World {
  level: readonly string[];
  rewards: Record<string, number>;
}

export interface Settings {
  epsilon: number;
  fade: boolean;
  alpha: number;
  gamma: number;
  episodes: number;
  seed: number;
}

export interface Move {
  state: number;
  action: number;
  /** The new value of Q[state][action] after the update. */
  value: number;
  explored: boolean;
  next: number;
}

/** One game kept in full, so the scene can draw any moment of it. */
export interface Game {
  /** Counted from 1. */
  number: number;
  /** The table when the game starts. */
  q: number[][];
  moves: Move[];
  epsilon: number;
  total: number;
}

export interface Run {
  q: number[][];
  returns: number[];
  lengths: number[];
  games: Game[];
}

export const cols = (world: World) => world.level[0].length;
export const tileAt = (world: World, state: number) =>
  world.level[Math.floor(state / cols(world))][state % cols(world)];
export const startOf = (world: World) => world.level.join('').indexOf('S');

export function step(world: World, state: number, action: number): [number, number, boolean] {
  const n = cols(world);
  const row = Math.floor(state / n) + MOVES[action][0];
  const col = (state % n) + MOVES[action][1];
  const inside = row >= 0 && row < world.level.length && col >= 0 && col < n;
  if (!inside || world.level[row][col] === '#') return [state, 0, false];
  const next = row * n + col;
  const reward = world.rewards[tileAt(world, next)] ?? 0;
  return [next, reward, reward !== 0];
}

/** Trains one agent. The games whose numbers are in `keep` are recorded move by move. */
export function train(world: World, settings: Settings, keep: readonly number[]): Run {
  const { epsilon, fade, alpha, gamma, episodes, seed } = settings;
  const rng = createRng(seed);
  const q = Array.from({ length: world.level.length * cols(world) }, () => [0, 0, 0, 0]);
  const kept = new Set(keep);
  const run: Run = { q, returns: [], lengths: [], games: [] };
  for (let episode = 0; episode < episodes; episode++) {
    const explore = fade ? epsilon * (1 - episode / episodes) : epsilon;
    const game: Game | null = kept.has(episode + 1)
      ? {
          number: episode + 1,
          q: q.map((row) => row.slice()),
          moves: [],
          epsilon: explore,
          total: 0,
        }
      : null;
    let state = startOf(world);
    let total = 0;
    let length = 0;
    for (; length < MAX_STEPS;) {
      const row = q[state];
      const explored = rng() < explore;
      let action: number;
      if (explored) {
        action = Math.floor(rng() * 4);
      } else {
        const top = Math.max(...row);
        const best = [0, 1, 2, 3].filter((a) => row[a] === top);
        action = best[Math.floor(rng() * best.length)];
      }
      const [next, reward, done] = step(world, state, action);
      const target = reward + gamma * (done ? 0 : Math.max(...q[next]));
      row[action] += alpha * (target - row[action]);
      game?.moves.push({ state, action, value: row[action], explored, next });
      state = next;
      total += reward;
      length += 1;
      if (done) break;
    }
    run.returns.push(total);
    run.lengths.push(length);
    if (game) run.games.push({ ...game, total });
  }
  return run;
}

/** The table after the first `count` moves of a recorded game. */
export function tableAt(game: Game, count: number): number[][] {
  const q = game.q.map((row) => row.slice());
  for (const move of game.moves.slice(0, count)) q[move.state][move.action] = move.value;
  return q;
}

/** Follows the best action in every cell, with no exploring. */
export function greedyPath(world: World, q: readonly (readonly number[])[], limit = 40): number[] {
  let state = startOf(world);
  const path = [state];
  for (let i = 0; i < limit; i++) {
    const row = q[state];
    const [next, , done] = step(world, state, row.indexOf(Math.max(...row)));
    state = next;
    path.push(state);
    if (done) break;
  }
  return path;
}

export type Outcome = 'big' | 'small' | 'lava' | 'none';
export function outcomeOf(world: World, total: number): Outcome {
  if (total === world.rewards.C) return 'big';
  if (total === world.rewards.c) return 'small';
  return total === world.rewards.L ? 'lava' : 'none';
}

/** Outcomes counted in blocks of `size` games. */
export function outcomeBlocks(world: World, returns: readonly number[], size: number) {
  const blocks: Record<Outcome, number>[] = [];
  returns.forEach((total, i) => {
    if (i % size === 0) blocks.push({ big: 0, small: 0, lava: 0, none: 0 });
    blocks[blocks.length - 1][outcomeOf(world, total)] += 1;
  });
  return blocks;
}

/** The corridor of the Intuition section: values after `games` games walked to the treasure. */
export function corridor(games: number, alpha = 0.5, gamma = 0.9, prize = 10): number[] {
  const q = [0, 0, 0, 0];
  for (let g = 0; g < games; g++) {
    for (let s = 0; s < 3; s++) {
      q[s] += alpha * ((s === 2 ? prize : 0) + gamma * q[s + 1] - q[s]);
    }
  }
  return q.slice(0, 3);
}
