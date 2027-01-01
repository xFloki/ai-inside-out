/**
 * The game itself: who drives, what each tenth of a second does, and what it means when a car
 * stops. It knows nothing of the screen. Road.svelte calls `advance` on every frame and draws what
 * `look` gives back; the buttons call `driveLap`, `watch`, `coach`, `race`, `duel` and `stop`.
 *
 * A ghost's keys always come from the learner's own Python: `press(view, weights)`.
 */
import { fmt } from '@core/format';
import { clamp } from '@core/math';
import { FLOCKS, Run, seeing, type Look, type Moment, type Sheep } from './game';
import type { Garage } from './garage.svelte';
import { KEY_NAMES } from './ghost';
import { Hands } from './hands';
import { remembering, type Weights } from './learner';
import type { Still } from './practice.svelte';
import { Student, ask, type GhostBench } from './student.svelte';
import { BEAMS, DECISIONS, ROAD, startOf, type Car, type Key } from './track';

export type Mode = 'idle' | 'drive' | 'watch' | 'coach' | 'race' | 'duel';

type Pick = (view: number[], entry: Entry) => Key | null | Promise<Key | null>;
/** One car of this drive. */
interface Entry {
  run: Run;
  look: Look;
  /** The car after each sixtieth of the current decision. */
  path: Car[];
  from: Car;
  pick: Pick;
  /** It has stopped for good, and that is already told. */
  over: boolean;
}

/** What there is to see now. */
export interface Sight {
  cars: { car: Car; look: Look; key: Key }[];
  /** Which of `cars` the camera follows. */
  follow: number;
  /** The five beams of that car, or null when they would only be in the way. */
  beams: number[] | null;
}

const TICK = 1 / DECISIONS;

function between(a: Car, b: Car, t: number): Car {
  const mix = (k: keyof Car) => a[k] + (b[k] - a[k]) * t;
  return { x: mix('x'), y: mix('y'), heading: mix('heading'), turning: mix('turning') };
}

const where = (run: Run) => `${fmt(run.share * 100, 0)}% of the lap`;
const how = (run: Run) =>
  run.ended === 'lap'
    ? `finished the lap in ${fmt(run.seconds, 1)} s`
    : run.ended === 'sheep'
      ? `bumped into a sheep at ${where(run)}`
      : `left the road at ${where(run)}`;

export class GhostGame {
  mode = $state<Mode>('idle');
  /** What the line under the road says about this drive. Empty: nothing yet. */
  status = $state('');
  /** How the two ghosts of step 5 ended. */
  ends = $state.raw({ plain: '', last: '' });
  /** The key of the car you look at. */
  pressed = $state<Key>(1);
  /** Who has the wheel while you coach. */
  wheel = $state<'you' | 'ghost'>('ghost');
  /** Moments you took the wheel on this coached lap. */
  taken = $state(0);
  /** Ghosts drive three times faster. */
  quick = $state(false);
  /** Nobody has driven in this step yet: the road invites you. */
  fresh = $state(true);
  sheep = $state.raw<readonly Sheep[]>(FLOCKS.none);
  /** The sheep that was just bumped. */
  startled: Sheep | null = null;
  /** The next picture is somewhere else, so the camera should jump there. */
  cut = true;
  /** Called when a drive begins. */
  onbegin = () => {};

  readonly hands = new Hands();
  readonly student: Student;
  #bench: GhostBench;
  #garage: Garage;
  #entries: Entry[] = [];
  #moments: Moment[] = [];
  /** Seconds since the last decision. Below zero: the count before the start. */
  #clock = 0;
  #waiting = false;
  /** Decisions until the ghost takes the wheel back. */
  #grip = 0;
  /** The keys the program pressed on this drive, to explain why it left the road. */
  #used = new Set<Key>();

  constructor(bench: GhostBench, garage: Garage) {
    this.#bench = bench;
    this.#garage = garage;
    this.student = new Student(bench, garage);
  }

  get show() {
    return this.#bench.step.stage.show;
  }
  /** The arrow keys steer: a car of this drive is yours, or can be. */
  get steering() {
    return this.mode === 'drive' || this.mode === 'coach' || this.mode === 'race';
  }
  /** There is a ghost that can drive. */
  get canGhost() {
    const { weights, training } = this.student;
    return weights !== null && this.#bench.version > 0 && !training;
  }
  /** What an arrow key starts when you are not driving yet. */
  get yourTurn(): (() => void) | null {
    if (this.show === 'hand' || this.show === 'lap') return this.driveLap;
    if (!this.canGhost || this.show === 'moment') return null;
    return this.show === 'coach' ? this.coach : this.race;
  }

  /** Another step: the road is empty again. */
  newStep() {
    this.fresh = true;
    this.stop();
    this.student.newStep();
    this.ends = { plain: '', last: '' };
    this.sheep = this.#flock();
  }

  /** Trains on the laps in the garage. `announce`: the ghost shows at once what it learned. */
  async learn(announce = true) {
    if (!(await this.student.train()) || !announce) return;
    // Training takes a moment, and somebody may have started to drive. Step 1 trains nothing.
    if ((this.mode === 'idle' || this.show === 'hand') && this.#bench.result) this.watch();
  }

  // ── What the buttons start ──

  driveLap = () => {
    this.#begin('drive', FLOCKS.none, [
      [
        'you',
        (view, { run }) => {
          const key = this.hands.take();
          this.#moments.push({ view, last: run.last, key });
          return key;
        },
      ],
    ]);
    this.status =
      'You drive the yellow car. Steer with ← and →, or press the left or right half of the road. It goes forward by itself.';
  };
  watch = () => {
    const { weights } = this.student;
    if (!weights) return;
    this.#begin('watch', this.#flock(), [['ghost', this.#byWeights(weights)]]);
    this.status =
      this.show === 'hand'
        ? 'Your program drives the green car. Ten times a second it answers 0 (left), 1 (straight on) or 2 (right).'
        : 'Your ghost drives the green car.';
  };
  coach = () => {
    const { weights } = this.student;
    if (!weights) return;
    const ghost = this.#byWeights(weights);
    this.taken = 0;
    this.#begin('coach', FLOCKS.first, [
      [
        'ghost',
        (view, entry) => {
          this.#grip = this.hands.busy ? 5 : this.#grip - 1;
          this.wheel = entry.look = this.#grip > 0 ? 'you' : 'ghost';
          if (this.wheel === 'ghost') return ghost(view, entry);
          const key = this.hands.take();
          this.#moments.push({ view, last: entry.run.last, key });
          this.taken = this.#moments.length;
          return key;
        },
      ],
    ]);
    this.status = 'The ghost drives. Press ← or → to take the wheel, and let go when it is safe.';
  };
  race = () => {
    const { weights } = this.student;
    if (!weights) return;
    this.#begin('race', FLOCKS.moved, [
      ['you', () => this.hands.take()],
      ['ghost', this.#byWeights(weights)],
    ]);
    this.status = 'You against your ghost. The sheep have moved.';
  };
  duel = () => {
    const { weights, rival } = this.student;
    if (!weights || !rival) return;
    this.ends = { plain: '', last: '' };
    this.#begin('duel', FLOCKS.first, [
      ['ghost', this.#byWeights(weights)],
      ['rival', this.#byWeights(rival, true)],
    ]);
    this.status = 'Both ghosts start together.';
  };
  stop = () => {
    this.mode = 'idle';
    this.#entries = [];
    this.status = '';
    this.cut = true;
  };

  #flock() {
    return this.show === 'coach' || this.show === 'score' ? FLOCKS.first : FLOCKS.none;
  }
  #begin(mode: Mode, flock: readonly Sheep[], drivers: [look: Look, pick: Pick][]) {
    this.mode = mode;
    this.fresh = false;
    this.sheep = flock;
    this.startled = null;
    this.#used = new Set();
    this.#entries = drivers.map(([look, pick]) => {
      const run = new Run(flock);
      return { run, look, path: [run.car], from: run.car, pick, over: false };
    });
    this.#moments = [];
    this.#grip = 0;
    this.#clock = mode === 'drive' || mode === 'race' ? -1.6 : -0.5;
    this.cut = true;
    this.hands.reset();
    this.onbegin();
  }

  /** The learner's `press` decides. `memory`: it is also told which key was down before. */
  #byWeights(weights: Weights, memory = false): Pick {
    return async (view, { run }) => {
      const seen = memory ? remembering(view, run.last) : view;
      const key = (await ask<number>(this.#bench, 'press', [[seen, weights]]))?.[0];
      return key === 0 || key === 1 || key === 2 ? key : null;
    };
  }

  // ── The clock ──

  /** `dt` seconds go by. While Python thinks, the cars wait. */
  advance(dt: number) {
    if (this.mode === 'idle' || this.#waiting) return;
    const fast = this.quick && (this.mode === 'watch' || this.mode === 'duel') ? 3 : 1;
    const starting = this.#clock < 0;
    this.#clock = starting ? Math.min(0, this.#clock + dt) : this.#clock + dt * fast;
    if (starting ? this.#clock < 0 : this.#clock < TICK) return;
    this.#clock = starting ? 0 : TICK;
    for (const entry of this.#entries) {
      if (!entry.run.ended || entry.over) continue;
      entry.over = true;
      this.#stopped(entry);
      // It may have been put back on the road.
      entry.over = entry.run.ended !== null;
    }
    // `#stopped` may have finished the drive.
    if ((this.mode as Mode) !== 'idle') void this.#decide();
  }

  async #decide() {
    this.#waiting = true;
    const entries = this.#entries;
    const live = entries.filter((e) => !e.run.ended);
    const keys = await Promise.all(live.map((e) => e.pick(e.run.view(), e)));
    this.#waiting = false;
    if (entries !== this.#entries || this.mode === 'idle') return;
    if (keys.some((k) => k === null)) {
      this.status = 'The ghost got no key from your `press`. Go back to step 1 and run it again.';
      this.mode = 'idle';
      return;
    }
    live.forEach((e, i) => {
      this.#used.add(keys[i]!);
      e.from = e.run.car;
      e.path = e.run.press(keys[i]!);
    });
    this.#clock = 0;
  }

  // ── How a drive ends ──

  /** A car has stopped: what that means depends on who was driving. */
  #stopped(entry: Entry) {
    const { run } = entry;
    const { mode } = this;
    if (run.ended === 'sheep') this.startled = run.bumped;
    if (run.ended !== 'lap' && (mode === 'drive' || mode === 'coach')) return this.#again(entry);
    if (mode === 'duel')
      this.ends = { ...this.ends, [entry.look === 'rival' ? 'last' : 'plain']: how(run) };
    if (this.#entries.every((e) => e.run.ended)) return this.#finish();
    if (mode === 'race')
      this.status = entry.look === 'you' ? `You ${how(run)}.` : `Your ghost ${how(run)}. Go on!`;
  }
  /** A person gets another go from the same spot. The last second, which led here, is dropped. */
  #again(entry: Entry) {
    const { run } = entry;
    if (this.mode === 'drive' || this.wheel === 'you') this.#moments.splice(-DECISIONS);
    this.status =
      run.ended === 'sheep'
        ? 'It bumped a sheep, which is fine and a little offended. Take the wheel before the next one.'
        : this.mode === 'drive'
          ? 'Off the road. I put you back and forgot the last second.'
          : 'Off the road. I put it back.';
    run.putBack();
    entry.path = [run.car];
    entry.from = run.car;
    this.#grip = 0;
    this.cut = true;
    // So close to the finish, it was put back past it.
    if (run.ended) this.#finish();
  }
  #finish() {
    const [first, second] = this.#entries.map((e) => e.run);
    if (this.mode === 'drive') this.#keepLap();
    else if (this.mode === 'coach') this.#keepFixes();
    else if (this.mode === 'race') this.status = raceResult(first, second);
    else if (this.mode === 'duel')
      this.status = 'Now compare the scores with what happened on the road.';
    else this.status = this.#watched(first);
    this.mode = 'idle';
  }
  #keepLap() {
    this.#garage.keepLap(this.#moments);
    this.status =
      this.show === 'hand'
        ? `Lap done, and kept: your ghost learns from it in step 3. Now let a program drive: press Run.`
        : `Lap done: ${this.#moments.length} moments. Your code learns from them when you press Run.`;
    if (this.#bench.version > 0) void this.learn(false);
  }
  #keepFixes() {
    const count = this.#moments.length;
    if (!count) {
      this.status = 'You never took the wheel, so there is nothing new to learn from.';
      return;
    }
    this.#garage.addFixes(this.#moments);
    this.status = '';
    void this.learn(false).then(() => {
      const { weights } = this.student;
      if (this.mode !== 'idle' || !weights) return;
      const deaf = weights.every((row) => row.slice(5, 9).every((w) => w === 0));
      this.status = deaf
        ? `You took the wheel for ${count} moments. Your code does not learn from them yet: all sheep weights are still 0.`
        : `You took the wheel for ${count} moments, and the ghost has learned from them. Watch it.`;
    });
  }
  #watched(run: Run) {
    const said = `${this.show === 'hand' ? 'Your program' : 'The ghost'} ${how(run)}.`;
    if (run.ended === 'lap' || this.#used.size !== 1) return said;
    const [k] = this.#used;
    const why = ` It answered ${k} every time, and ${k} means “${KEY_NAMES[k]}”.`;
    const todo = ' Change the last line of the code, and press Run again.';
    return said + why + (this.show === 'hand' ? todo : '');
  }

  // ── What there is to see ──

  /** The cars now. `still`: a moment of step 2, which stands instead of a drive. */
  look(still: Still | null): Sight {
    const cars = still
      ? [{ car: still.car, look: 'you' as const, key: still.key }]
      : this.#entries.length
        ? this.#entries.map((e) => ({ car: this.#carNow(e), look: e.look, key: e.run.last }))
        : [{ car: startOf(ROAD), look: this.#parked(), key: 1 as const }];
    const [first, second] = this.#entries;
    const follow = second && first.run.ended && !second.run.ended ? 1 : 0;
    const lead = this.#entries[follow];
    if (lead) this.pressed = lead.run.last;
    const eyes = still || (lead && this.mode !== 'drive' && this.mode !== 'race');
    return {
      cars,
      follow,
      beams: eyes ? seeing(cars[follow].car, []).slice(0, BEAMS.length) : null,
    };
  }
  /** Whose car stands at the start. */
  #parked(): Look {
    return this.show === 'hand' || (this.show === 'lap' && !this.student.weights) ? 'you' : 'ghost';
  }
  /** Python answers ten times a second, and the picture moves sixty times. */
  #carNow(e: Entry): Car {
    const at = clamp((this.#clock / TICK) * 6, 0, e.path.length);
    const i = Math.min(e.path.length - 1, Math.floor(at));
    return between(i === 0 ? e.from : e.path[i - 1], e.path[i], clamp(at - i, 0, 1));
  }
}

function raceResult(you: Run, ghost: Run) {
  const line = `You ${how(you)}. Your ghost ${how(ghost)}.`;
  if (you.ended === 'lap' && ghost.ended !== 'lap') return `${line} The teacher still wins.`;
  if (ghost.ended === 'lap' && you.ended !== 'lap') return `${line} Your student has passed you.`;
  return line;
}
