// The rules of the game, without a screen: the loop, whose key counts, and how a drive ends.
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { driver, lapOf, someone } from './drivers';
import { Run } from './game';
import type { Garage } from './garage.svelte';
import type { GhostStageSpec } from './ghost';
import type { GhostGame as GhostGameClass } from './ghost-game.svelte';
import { Hands, sideOf } from './hands';
import { accuracy, press, train, type Pair, type Weights } from './learner';
import type { Practice as PracticeClass } from './practice.svelte';
import type { GhostBench } from './student.svelte';
import { ROAD, type Car, type Key } from './track';

// Vitest runs without the Svelte compiler, so `$state(x)` is a plain call: give the value back.
let GhostGame: typeof GhostGameClass;
let Practice: typeof PracticeClass;
beforeAll(async () => {
  const state = <T>(value: T) => value;
  vi.stubGlobal('$state', Object.assign(state, { raw: state }));
  ({ GhostGame } = await import('./ghost-game.svelte'));
  ({ Practice } = await import('./practice.svelte'));
});

/** Plays the learner's Python, with the right answers unless a test replaces one. */
let python: Record<string, (...args: never[]) => unknown>;
let bench: GhostBench & { version: number };
let garage: Garage & { keepLap: ReturnType<typeof vi.fn>; addFixes: ReturnType<typeof vi.fn> };
const lap = lapOf(44, 44).moments;

function open(show: GhostStageSpec['show']) {
  python = {
    press: (view: number[], weights: Weights) => press(view, weights),
    train: (pairs: Pair[], passes: number) => train(pairs, passes),
    coach: (mine: Pair[], fixes: Pair[], passes: number) => train([...mine, ...fixes], passes),
    accuracy: (pairs: Pair[], weights: Weights) => accuracy(pairs, weights),
  };
  bench = {
    step: { stage: { show } },
    result: {},
    version: 1,
    python: {
      draw: async ({ ask }: { ask: { a: [string, never[][]] } }) => {
        const [fn, rows] = ask.a;
        return { a: rows.map((row) => python[fn](...row)) };
      },
    },
  } as unknown as typeof bench;
  garage = { lap, fixes: lap.slice(0, 5), keepLap: vi.fn(), addFixes: vi.fn() } as never;
  const game = new GhostGame(bench, garage);
  game.newStep();
  return game;
}
/** Sixtieths of a second go by until the drive is over, or `until` says stop. */
async function play(game: GhostGameClass, each?: (car: Car) => void, until = () => false) {
  for (let i = 0; i < 12_000 && game.mode !== 'idle' && !until(); i++) {
    each?.(game.look(null).cars[0].car);
    game.advance(1 / 60);
    for (let k = 0; k < 12; k++) await Promise.resolve();
  }
}
/** Somebody who drives well, with real key presses. */
function steady(game: GhostGameClass) {
  const choose = driver(someone(44), 44, []);
  let near = 0;
  let frame = 0;
  return (car: Car) => {
    if (frame++ % 6) return;
    const key = choose(car, near);
    near = (near + 1) % 200;
    hold(game.hands, key);
  };
}
function hold(hands: Hands, key: Key) {
  hands.letGo();
  if (key !== 1) hands.hold(key === 0 ? 'left' : 'right', true);
}

describe('hands', () => {
  let hands: Hands;
  beforeEach(() => (hands = new Hands()));

  it('a held key counts every time, a tap once, and both sides cancel out', () => {
    hands.hold('left', true);
    expect([hands.take(), hands.take()]).toEqual([0, 0]);
    hands.hold('right', true);
    hands.take();
    expect(hands.take()).toBe(1);
    hands.letGo();
    hands.hold('right', true);
    hands.hold('right', false);
    expect(hands.busy).toBe(true);
    expect([hands.take(), hands.take()]).toEqual([2, 1]);
    expect(hands.busy).toBe(false);
  });
  it('knows the arrows and A, W, D', () => {
    expect(['ArrowLeft', 'D', 'w', 'x'].map(sideOf)).toEqual([
      'left',
      'right',
      'straight',
      undefined,
    ]);
  });
});

describe('a drive of yours', () => {
  it('waits 1.6 seconds, and then decides ten times a second', async () => {
    const game = open('hand');
    game.driveLap();
    const take = vi.spyOn(game.hands, 'take');
    for (let i = 0; i < 90; i++) game.advance(1 / 60);
    expect(take).not.toHaveBeenCalled();
    let frames = 0;
    await play(
      game,
      () => frames++,
      () => take.mock.calls.length === 11,
    );
    // Ten decisions after the first. A frame more or less in each is the rounding of the clock.
    expect(frames / 60).toBeGreaterThan(1);
    expect(frames / 60).toBeLessThan(1.3);
  });
  it('puts you back on the road, forgets the last second, and keeps the lap', async () => {
    const game = open('hand');
    game.driveLap();
    game.hands.hold('left', true);
    await play(game, undefined, () => game.status.startsWith('Off the road'));
    expect(game.mode).toBe('drive');
    expect(game.cut).toBe(true);
    await play(game, steady(game));
    expect(game.mode).toBe('idle');
    expect(game.status).toMatch(/^Lap done, and kept/);
    const [kept] = garage.keepLap.mock.calls[0];
    expect(kept.length).toBeGreaterThan(150);
    // Nobody holds left for a whole second in the lap that is kept.
    expect(kept.slice(0, 10).every((m: { key: Key }) => m.key === 0)).toBe(false);
  });
  it.each(['drive', 'coach'] as const)(
    'ends the lap when a car leaves the road so late that it is put back past the finish: %s',
    async (mode) => {
      const game = open(mode === 'drive' ? 'hand' : 'coach');
      await game.learn(false);
      const press = vi.spyOn(Run.prototype, 'press').mockImplementationOnce(function (this: Run) {
        this.meters = ROAD.middle.length - 1;
        this.ended = 'road';
        return [this.car];
      });
      if (mode === 'drive') game.driveLap();
      else game.coach();
      await play(game);
      expect(press).toHaveBeenCalledOnce();
      expect(game.mode).toBe('idle');
      expect(game.status).toMatch(mode === 'drive' ? /^Lap done/ : /^You never took the wheel/);
      expect(garage.keepLap).toHaveBeenCalledTimes(mode === 'drive' ? 1 : 0);
      press.mockRestore();
    },
  );
  it('stops at once, and a late answer changes nothing', async () => {
    const game = open('hand');
    game.driveLap();
    game.stop();
    await play(game);
    expect([game.mode, game.status]).toEqual(['idle', '']);
    expect(game.look(null)).toMatchObject({ follow: 0, beams: null, cars: [{ look: 'you' }] });
  });
});

describe('a ghost', () => {
  it('trains on the lap, drives by itself and finishes', async () => {
    const game = open('lap');
    await game.learn();
    expect(game.mode).toBe('watch');
    await play(game);
    expect(game.status).toMatch(/^The ghost finished the lap in \d+\.\d s\.$/);
  });
  it('says so when `press` gives no key', async () => {
    const game = open('lap');
    python.press = () => 'left';
    await game.learn();
    await play(game);
    expect(game.status).toMatch(/^The ghost got no key from your `press`/);
  });
  it('explains a program that always gives the same key', async () => {
    const game = open('hand');
    python.press = () => 0;
    await game.learn();
    await play(game);
    expect(game.status).toMatch(
      /^Your program left the road at \d+% of the lap\. It answered 0 every time, and 0 means “left”\. Change/,
    );
  });
  it('cannot drive with something that is not three rows of weights', async () => {
    const game = open('lap');
    python.train = () => [1, 2, 3];
    await game.learn();
    expect([game.student.weights, game.canGhost, game.mode]).toEqual([null, false, 'idle']);
  });
  it('forgets a training when another step begins', async () => {
    const game = open('lap');
    const training = game.learn();
    expect(game.student.training).toBe(true);
    game.newStep();
    await training;
    expect([game.student.weights, game.student.training, game.mode]).toEqual([null, false, 'idle']);
  });
  it('drives on while you race it, and the camera goes with whoever is left', async () => {
    const game = open('coach');
    await game.learn(false);
    game.race();
    game.hands.hold('left', true);
    await play(game, undefined, () => game.status.startsWith('You left the road'));
    expect(game.look(null)).toMatchObject({
      follow: 1,
      cars: [{ look: 'you' }, { look: 'ghost' }],
    });
    await play(game);
    expect(game.status).toMatch(/^You left the road at .* Your ghost /);
  });
});

it('the wheel is yours while you press and half a second more', async () => {
  const game = open('coach');
  await game.learn(false);
  game.coach();
  await play(game, undefined, () => game.look(null).cars[0].car.x !== 0 && game.pressed >= 0);
  expect(game.wheel).toBe('ghost');
  game.hands.hold('right', true);
  game.hands.hold('right', false);
  await play(game, undefined, () => game.taken === 5);
  expect(game.wheel).toBe('you');
  await play(game, undefined, () => game.wheel === 'ghost');
  expect(game.taken).toBe(5);
  await play(game);
  expect(garage.addFixes).toHaveBeenCalledOnce();
});

it('step 5 trains two ghosts, scores them and lets them race', async () => {
  const game = open('score');
  await game.learn(false);
  const { weights, rival, scores } = game.student;
  expect([weights![0].length, rival![0].length]).toEqual([10, 13]);
  expect(scores!.last).toBeGreaterThan(0.5);
  game.duel();
  await play(game);
  expect(game.ends.plain).toMatch(/lap/);
  expect(game.ends.last).toMatch(/lap/);
});

it('practice learns from one moment and forgets it again', async () => {
  open('moment');
  python.score = () => 0;
  python.chances = () => [0.2, 0.3, 0.5];
  python.learn = () => [0, 1, 2].map(() => Array(10).fill(1));
  const practice = new Practice(bench);
  expect(practice.film.map((m) => m.key)).toEqual([0, 1, 2]);
  await practice.learn();
  expect([practice.lessons, practice.sure]).toEqual([1, [0.2, 0.3, 0.5]]);
  practice.choose(2);
  expect([practice.lessons, practice.moment.key]).toEqual([0, 2]);
});
