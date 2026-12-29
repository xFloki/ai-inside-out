/**
 * The road, the car and what the car sees, for "Teach a ghost to drive like you".
 * Pure functions: the game, the tests and the bot driver all use this one file.
 */
export type Key = 0 | 1 | 2;
/** What the driver can press, in the order of the three rows of weights. */
export const KEYS = ['left', 'straight', 'right'] as const;

export interface Car {
  x: number;
  y: number;
  /** Direction it points, in radians. */
  heading: number;
  /** How fast it is turning, in radians per second. A key takes a moment to bite. */
  turning: number;
}

export type Vec = [x: number, y: number];
export interface Track {
  /** The middle of the road, closed, one point about every meter. */
  middle: Vec[];
  /** Distance along the road at each point of `middle`. */
  along: number[];
  length: number;
}

/** Half the width of the road. */
export const HALF = 4.2;
export const SPEED = 9.5;
export const TURN = 1.4;
const BITE = 0.12;
/** The driver decides this many times per second. */
export const DECISIONS = 10;
const SUB = 6;
export const STEP = 1 / (DECISIONS * SUB);

/** Where the five beams point, from the left to the right of the car. */
export const BEAMS = [70, 35, 0, -35, -70].map((d) => (d * Math.PI) / 180);
/** How far a beam reaches, in meters. */
export const REACH = 24;

function spline(points: Vec[]): Track {
  const n = points.length;
  const raw: Vec[] = [];
  for (let i = 0; i < n; i++) {
    const [a, b, c, d] = [-1, 0, 1, 2].map((k) => points[(i + k + n) % n]);
    for (let j = 0; j < 60; j++) {
      const t = j / 60;
      const at = (k: 0 | 1) =>
        0.5 *
        (2 * b[k] +
          (c[k] - a[k]) * t +
          (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t +
          (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t);
      raw.push([at(0), at(1)]);
    }
  }
  // One point about every meter, evenly spaced, so that an index is a distance.
  const lengths = raw.map((p, i) => {
    const q = raw[(i + 1) % raw.length];
    return Math.hypot(q[0] - p[0], q[1] - p[1]);
  });
  const length = lengths.reduce((s, l) => s + l, 0);
  const count = Math.round(length);
  const middle: Vec[] = [];
  let i = 0;
  let before = 0;
  for (let k = 0; k < count; k++) {
    const want = (k * length) / count;
    while (before + lengths[i] < want) before += lengths[i++];
    const t = (want - before) / lengths[i];
    const [p, q] = [raw[i], raw[(i + 1) % raw.length]];
    middle.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]);
  }
  return { middle, along: middle.map((_, k) => (k * length) / count), length };
}

const oval = spline([
  [-30, -20],
  [0, -23],
  [30, -20],
  [43, -2],
  [33, 17],
  [10, 15],
  [-8, 22],
  [-30, 20],
  [-42, 1],
]);
export const ROAD = oval;

export interface Place {
  /** Index of the closest point of the middle line. */
  index: number;
  /** Distance to the middle: positive on its left. */
  side: number;
}
/** Where a point is, relative to the road. `near` limits the search around an index. */
export function place(track: Track, x: number, y: number, near?: number): Place {
  const { middle } = track;
  const n = middle.length;
  let best = Infinity;
  let index = 0;
  const from = near === undefined ? 0 : near - 14;
  const to = near === undefined ? n : near + 15;
  for (let k = from; k < to; k++) {
    const i = ((k % n) + n) % n;
    const d = (middle[i][0] - x) ** 2 + (middle[i][1] - y) ** 2;
    if (d < best) [best, index] = [d, i];
  }
  const [ax, ay] = middle[(index - 1 + n) % n];
  const [bx, by] = middle[(index + 1) % n];
  const l = Math.hypot(bx - ax, by - ay);
  const side = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / l;
  return { index, side };
}
const CELL = 4;
const grids = new WeakMap<Vec[], Map<number, Vec[]>>();
const cellOf = (x: number, y: number) => Math.floor(x / CELL) * 1000 + Math.floor(y / CELL);
/** The points of the middle line that a spot in each cell of the map could be close to. */
function grid(middle: Vec[]) {
  let cells = grids.get(middle);
  if (cells) return cells;
  cells = new Map();
  for (const p of middle)
    for (const dx of [-CELL, 0, CELL])
      for (const dy of [-CELL, 0, CELL]) {
        const id = cellOf(p[0] + dx, p[1] + dy);
        cells.set(id, [...(cells.get(id) ?? []), p]);
      }
  grids.set(middle, cells);
  return cells;
}
const onRoad = (track: Track, x: number, y: number) =>
  (grid(track.middle).get(cellOf(x, y)) ?? []).some(
    ([mx, my]) => (mx - x) ** 2 + (my - y) ** 2 <= HALF * HALF,
  );

/** How far the road goes in each direction, from 0 (the edge is here) to 1 (`REACH` meters or more). */
export function look(track: Track, car: Car): number[] {
  return BEAMS.map((angle) => {
    const [dx, dy] = [Math.cos(car.heading + angle), Math.sin(car.heading + angle)];
    let far = 0;
    while (far < REACH && onRoad(track, car.x + dx * (far + 1), car.y + dy * (far + 1))) far += 1;
    let step = 0.5;
    for (let i = 0; i < 4 && far < REACH; i++, step /= 2)
      if (onRoad(track, car.x + dx * (far + step), car.y + dy * (far + step))) far += step;
    return Math.round((Math.min(far, REACH) / REACH) * 1000) / 1000;
  });
}

export function startOf(track: Track, side = 0, index = 0): Car {
  const n = track.middle.length;
  const [x, y] = track.middle[index % n];
  const [nx, ny] = track.middle[(index + 2) % n];
  const heading = Math.atan2(ny - y, nx - x);
  return { x: x - Math.sin(heading) * side, y: y + Math.cos(heading) * side, heading, turning: 0 };
}

/** One sixtieth of a second of driving with a key held. */
export function advance(car: Car, key: Key): Car {
  const want = (1 - key) * TURN;
  const turning = car.turning + ((want - car.turning) * STEP) / BITE;
  const heading = car.heading + turning * STEP;
  return {
    x: car.x + Math.cos(heading) * SPEED * STEP,
    y: car.y + Math.sin(heading) * SPEED * STEP,
    heading,
    turning,
  };
}
/** One decision: the key stays down for a tenth of a second. */
export function decide(car: Car, key: Key): Car {
  let next = car;
  for (let i = 0; i < SUB; i++) next = advance(next, key);
  return next;
}
