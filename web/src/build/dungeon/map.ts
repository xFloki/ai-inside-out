/**
 * Maps, and two ways to make one: from rules, or from the habits of an example. No drawing and no
 * clock here: the same seed always gives the same map.
 */
import { createRng } from '../../lib/core/rng.ts';

export const COLS = 25;
export const ROWS = 15;
export type Dice = () => number;
export const dice = (seed: number): Dice => createRng(seed);

/** One cell per entry, row by row: true where you can walk. */
export type Floor = readonly boolean[];
export const at = (x: number, y: number) => y * COLS + x;
export const isEdge = (i: number) => {
  const [x, y] = [i % COLS, Math.floor(i / COLS)];
  return x === 0 || y === 0 || x === COLS - 1 || y === ROWS - 1;
};
export const read = (rows: readonly string[]): boolean[] =>
  rows.flatMap((row) => [...row].map((c) => c === '.'));
export const write = (floor: Floor): string[] =>
  Array.from({ length: ROWS }, (_, y) =>
    Array.from({ length: COLS }, (_, x) => (floor[at(x, y)] ? '.' : '#')).join(''),
  );

/** Up, right, down, left, as steps in the list of cells. The edge is wall, so none falls off. */
export const STEPS = [-COLS, 1, COLS, -1] as const;

/** Steps from every cell to `goal`, or -1 where there is no way or it is further than `most`. */
export function distances(floor: Floor, goal: number, most = Infinity): Int16Array {
  const far = new Int16Array(floor.length).fill(-1);
  const queue = [goal];
  far[goal] = 0;
  for (let k = 0; k < queue.length && far[queue[k]] < most; k++)
    for (const step of STEPS) {
      const next = queue[k] + step;
      if (floor[next] && far[next] < 0) {
        far[next] = far[queue[k]] + 1;
        queue.push(next);
      }
    }
  return far;
}

/** You come in at the leftmost cell you can stand on, and the way out is the rightmost. */
export function doors(floor: Floor): { start: number; exit: number } | null {
  let start = -1;
  let exit = -1;
  for (let x = 1; x < COLS - 1; x++)
    for (let y = 1; y < ROWS - 1; y++)
      if (floor[at(x, y)]) {
        if (start < 0) start = at(x, y);
        exit = at(x, y);
      }
  return start < 0 || start === exit ? null : { start, exit };
}

/** The shortest number of steps from the door to the way out, or null if there is none. */
export function route(floor: Floor): number | null {
  const ends = doors(floor);
  if (!ends) return null;
  const steps = distances(floor, ends.exit)[ends.start];
  return steps < 0 ? null : steps;
}

const between = (next: Dice, low: number, high: number) =>
  low + Math.floor(next() * (high - low + 1));

/**
 * Rules and dice. Put down up to nine rooms that do not touch, and dig a corridor from each room to
 * the one before it. Every room is joined to the next, so there is always a way through.
 */
export function byRules(seed: number): boolean[] {
  const next = dice(seed);
  const floor = new Array<boolean>(COLS * ROWS).fill(false);
  const rooms: { x: number; y: number; w: number; h: number }[] = [];
  for (let tries = 0; tries < 60 && rooms.length < 9; tries++) {
    const w = between(next, 3, 6);
    const h = between(next, 3, 4);
    const x = between(next, 1, COLS - 1 - w);
    const y = between(next, 1, ROWS - 1 - h);
    if (rooms.some((r) => x <= r.x + r.w && r.x <= x + w && y <= r.y + r.h && r.y <= y + h))
      continue;
    rooms.push({ x, y, w, h });
  }
  // From left to right, so that corridors are short.
  rooms.sort((a, b) => a.x - b.x);
  let from: [number, number] | null = null;
  for (const { x, y, w, h } of rooms) {
    for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) floor[at(i, j)] = true;
    const to: [number, number] = [x + (w >> 1), y + (h >> 1)];
    if (from) {
      let [i, j] = from;
      while (i !== to[0]) floor[at((i += Math.sign(to[0] - i)), j)] = true;
      while (j !== to[1]) floor[at(i, (j += Math.sign(to[1] - j)))] = true;
    }
    from = to;
  }
  return floor;
}

/** The cells already decided when a map is written from left to right, nearest first. */
export const NEAR = [
  [-1, 0],
  [0, -1],
  [-1, -1],
  [1, -1],
  [-2, 0],
  [0, -2],
  [-2, -1],
  [2, -1],
  [-1, -2],
  [1, -2],
] as const;

/** What stood in a cell, counted for every pattern of cells before it: [wall, floor]. */
export type Habits = Map<string, [number, number]>;

function pattern(floor: Floor, x: number, y: number, look: number): string {
  let key = '';
  for (let k = 0; k < look; k++) {
    const [i, j] = [x + NEAR[k][0], y + NEAR[k][1]];
    key += i >= 0 && j >= 0 && i < COLS && floor[at(i, j)] ? '.' : '#';
  }
  return key;
}

const mirrored = (floor: Floor, across: boolean, down: boolean): boolean[] =>
  floor.map((_, i) => {
    const [x, y] = [i % COLS, Math.floor(i / COLS)];
    return floor[at(across ? COLS - 1 - x : x, down ? ROWS - 1 - y : y)];
  });

/** Training. Read the example and its three mirror images, and count. */
export function learn(example: Floor, look: number): Habits {
  const habits: Habits = new Map();
  for (const across of [false, true])
    for (const down of [false, true]) {
      const floor = mirrored(example, across, down);
      for (let y = 1; y < ROWS - 1; y++)
        for (let x = 1; x < COLS - 1; x++)
          for (let size = 0; size <= look; size++) {
            const key = pattern(floor, x, y, size);
            const seen = habits.get(key) ?? [0, 0];
            seen[floor[at(x, y)] ? 1 : 0]++;
            habits.set(key, seen);
          }
    }
  return habits;
}

/** The chance of floor here. A pattern the example never had is looked up with fewer cells. */
export function chance(habits: Habits, floor: Floor, x: number, y: number, look: number): number {
  for (let size = look; size >= 0; size--) {
    const seen = habits.get(pattern(floor, x, y, size));
    if (seen) return seen[1] / (seen[0] + seen[1]);
  }
  return 0.5;
}

/** Writes a new map cell by cell, the way a language model writes word by word. */
export function byExample(habits: Habits, look: number, seed: number): boolean[] {
  const next = dice(seed);
  const floor = new Array<boolean>(COLS * ROWS).fill(false);
  for (let y = 1; y < ROWS - 1; y++)
    for (let x = 1; x < COLS - 1; x++) floor[at(x, y)] = next() < chance(habits, floor, x, y, look);
  return floor;
}
