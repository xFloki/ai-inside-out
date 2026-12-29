/**
 * Small programs that drive a little like people: they look ahead, react late, hold a key for a
 * while and are never quite steady. They record the laps you can borrow, and they are the 60
 * drivers behind the numbers in measured.json.
 */
import { Run, type Moment, type Sheep } from './game.ts';
import { random } from './learner.ts';
import { ROAD, place, startOf, type Car, type Key } from './track.ts';

export interface Habits {
  /** Meters ahead it aims at, and where it starts to dodge a sheep. */
  ahead: number;
  notice: number;
  damping: number;
  shake: number;
  /** How far off it lets the car point before it presses a key, in radians. */
  slack: number;
  /** Decisions between seeing and doing. */
  delay: number;
  /** Decisions a key stays down at least. */
  hold: number;
}
export function someone(seed: number): Habits {
  const next = random(1000 + seed);
  return {
    notice: 13 + Math.floor(next() * 5),
    ahead: 6 + Math.floor(next() * 3),
    damping: 0.12 + 0.13 * next(),
    shake: 0.05 + 0.12 * next(),
    slack: 0.08 + 0.08 * next(),
    delay: next() < 0.5 ? 1 : 0,
    hold: 1 + Math.floor(next() * 3),
  };
}

const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const PASS_AT = 3;

export function driver(habits: Habits, seed: number, sheep: readonly Sheep[]) {
  const next = random(seed);
  const wanted: Key[] = [];
  let held = 0;
  let now: Key = 1;
  return (car: Car, near: number): Key => {
    const n = ROAD.middle.length;
    const { index } = place(ROAD, car.x, car.y, near);
    const goal = startOf(ROAD, 0, (index + habits.ahead) % n);
    let side = 0;
    for (const s of sheep) {
      const gap = (s.index - index + n) % n;
      if (gap < habits.notice || gap > n - 2)
        side = s.side > 0 ? s.side - PASS_AT : s.side + PASS_AT;
    }
    const x = goal.x - Math.sin(goal.heading) * side;
    const y = goal.y + Math.cos(goal.heading) * side;
    const off =
      wrap(Math.atan2(y - car.y, x - car.x) - car.heading) -
      car.turning * habits.damping +
      (next() - 0.5) * habits.shake;
    const slack = now === 1 ? habits.slack : habits.slack * 0.3;
    wanted.push(off > slack ? 0 : off < -slack ? 2 : 1);
    const key = wanted[wanted.length - 1 - habits.delay] ?? 1;
    if (key !== now) {
      if (held > 0) held -= 1;
      else {
        now = key;
        held = habits.hold;
      }
    }
    return now;
  };
}

const LONGEST = 900;
export interface Drive {
  run: Run;
  moments: Moment[];
}
/** Drives until the lap is done or something stops the car. */
export function drive(sheep: readonly Sheep[], pick: (run: Run, view: number[]) => Key): Drive {
  const run = new Run(sheep);
  const moments: Moment[] = [];
  while (!run.ended && run.decisions < LONGEST) {
    const view = run.view();
    const last = run.last;
    const key = pick(run, view);
    moments.push({ view, last, key });
    run.press(key);
  }
  return { run, moments };
}
export function lapOf(who: number, seed: number, sheep: readonly Sheep[] = []): Drive {
  const hands = driver(someone(who), seed, sheep);
  return drive(sheep, (run) => hands(run.car, run.near));
}

/**
 * A coached lap: the ghost drives, and the person takes the wheel near a sheep or near the edge.
 * Only the moments the person drove come back.
 */
export function coached(
  who: number,
  seed: number,
  sheep: readonly Sheep[],
  ghost: (view: number[], last: Key) => Key,
): Drive {
  const hands = driver(someone(who), seed, sheep);
  const mine: Moment[] = [];
  let left = 0;
  const { run } = drive(sheep, (r, view) => {
    const hand = hands(r.car, r.near);
    const { side } = place(ROAD, r.car.x, r.car.y, r.near);
    left = Math.max(...view.slice(5, 9)) > 0.05 || Math.abs(side) > 1.9 ? 6 : left - 1;
    if (left <= 0) return ghost(view, r.last);
    mine.push({ view, last: r.last, key: hand });
    return hand;
  });
  return { run, moments: mine };
}
