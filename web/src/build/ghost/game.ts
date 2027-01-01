/**
 * One car on the road with a few sheep: what the driver sees, what a key does, and how it ends.
 * No clock, no drawing and no random numbers, so the page, the bot driver and the tests agree.
 */
import {
  HALF,
  ROAD,
  STEP,
  DECISIONS,
  advance,
  look,
  place,
  startOf,
  type Car,
  type Key,
} from './track.ts';

export interface Sheep {
  x: number;
  y: number;
  /** Index along the road, and distance from the middle (positive: left). */
  index: number;
  side: number;
}
const flock = (spots: [share: number, side: number][]): Sheep[] =>
  spots.map(([share, side]) => {
    const index = Math.round(share * ROAD.middle.length);
    const { x, y } = startOf(ROAD, side, index);
    return { x, y, index, side };
  });

export const FLOCKS = {
  none: [] as Sheep[],
  /** Where you coach the ghost. */
  first: flock([
    [0.14, 1.2],
    [0.3, -1.2],
    [0.46, 1.2],
    [0.64, -1.2],
    [0.84, 1.2],
  ]),
  /** The same sheep, moved. Nobody trains here. */
  moved: flock([
    [0.1, -1.2],
    [0.25, 1.3],
    [0.4, -1.1],
    [0.55, 1.2],
    [0.75, -1.3],
  ]),
};
export type FlockName = keyof typeof FLOCKS;

const SIGHT = 18;
/** Four overlapping sectors ahead of the car, from left to right, in degrees. */
const SECTORS = [25, 8, -8, -25];
const SECTOR_WIDTH = 17;
export const TOUCH = 1.4;

/** How close the nearest sheep is in each sector: 0 is no sheep, 1 is touching it. */
export function sheepAhead(car: Car, sheep: readonly Sheep[]): number[] {
  const out = SECTORS.map(() => 0);
  for (const s of sheep) {
    const [dx, dy] = [s.x - car.x, s.y - car.y];
    const ahead = dx * Math.cos(car.heading) + dy * Math.sin(car.heading);
    const side = -dx * Math.sin(car.heading) + dy * Math.cos(car.heading);
    const far = Math.hypot(dx, dy);
    if (ahead < -0.5 || far > SIGHT) continue;
    const angle = (Math.atan2(side, ahead) * 180) / Math.PI;
    SECTORS.forEach((middle, k) => {
      const inside = Math.max(0, 1 - Math.abs(angle - middle) / SECTOR_WIDTH);
      out[k] = Math.max(out[k], (1 - far / SIGHT) * inside);
    });
  }
  return out.map((v) => Math.round(v * 1000) / 1000);
}

/** What the driver sees: five beams along the road, four sectors with sheep, and a 1. */
export const seeing = (car: Car, sheep: readonly Sheep[]) => [
  ...look(ROAD, car),
  ...sheepAhead(car, sheep),
  1,
];

/** One decision of a driver. */
export interface Moment {
  view: number[];
  /** The key that was down a moment before. */
  last: Key;
  key: Key;
}

/** Who drives a car. `rival` is the second ghost, which also knows the last key. */
export type Look = 'you' | 'ghost' | 'rival';
export type Ending = 'lap' | 'road' | 'sheep';

export class Run {
  car: Car = startOf(ROAD);
  /** Index of the closest point of the road. */
  near = 0;
  /** Meters driven along the road. */
  meters = 0;
  last: Key = 1;
  ended: Ending | null = null;
  /** The sheep it bumped into. */
  bumped: Sheep | null = null;
  decisions = 0;
  readonly sheep: readonly Sheep[];

  constructor(sheep: readonly Sheep[]) {
    this.sheep = sheep;
  }
  get share() {
    return Math.min(1, Math.max(0, this.meters / ROAD.length));
  }
  get seconds() {
    return this.decisions / DECISIONS;
  }
  view() {
    return seeing(this.car, this.sheep);
  }

  /** Holds a key for a tenth of a second. Gives back the car after each sixtieth. */
  press(key: Key): Car[] {
    const steps: Car[] = [];
    const n = ROAD.middle.length;
    this.last = key;
    this.decisions += 1;
    for (let i = 0; i < Math.round(1 / (STEP * DECISIONS)) && !this.ended; i++) {
      this.car = advance(this.car, key);
      steps.push(this.car);
      const at = place(ROAD, this.car.x, this.car.y, this.near);
      let moved = at.index - this.near;
      if (moved < -n / 2) moved += n;
      if (moved > n / 2) moved -= n;
      this.meters += moved;
      this.near = at.index;
      this.bumped =
        this.sheep.find((s) => Math.hypot(s.x - this.car.x, s.y - this.car.y) < TOUCH) ?? null;
      if (this.bumped) this.ended = 'sheep';
      else if (Math.abs(at.side) > HALF) this.ended = 'road';
      else if (this.meters >= n) this.ended = 'lap';
    }
    return steps;
  }

  /** Puts the car back in the middle of the road, past whatever stopped it. */
  putBack() {
    const jump = this.bumped ? 6 : 2;
    this.near = (this.near + jump) % ROAD.middle.length;
    this.meters += jump;
    this.car = startOf(ROAD, 0, this.near);
    this.last = 1;
    this.bumped = null;
    this.ended = this.meters >= ROAD.middle.length ? 'lap' : null;
  }
}
