<!--
  GhostStage: the right side of "Teach a ghost to drive like you". It is the game: you drive, a
  ghost drives, or you share the wheel. A ghost's keys always come from the learner's own Python:
  the stage asks `press(view, weights)` ten times a second, and the weights from their `train`.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { Button, ElementSize, kindColor, onThemeChange, readToken } from '@kit';
  import { fmt } from '@core/format';
  import { clamp } from '@core/math';
  import type { Bench } from '../exercise';
  import { drive, driver, someone } from './drivers';
  import { FLOCKS, Run, seeing, type Moment, type Sheep } from './game';
  import type { Garage } from './garage.svelte';
  import { BLANK, HAND, KEY_NAMES, LINES, type GhostStageSpec } from './ghost';
  import { PASSES, pairOf, pairWithLast, remembering, shuffled, type Weights } from './learner';
  import MiniMap from './MiniMap.svelte';
  import { BEAMS, DECISIONS, startOf, ROAD, type Car, type Key } from './track';
  import WeightTable from './WeightTable.svelte';
  import type { CarState, Palette, Scene3D } from './world';

  let { bench, garage }: { bench: Bench<GhostStageSpec>; garage: Garage } = $props();
  const show = $derived(bench.step.stage.show);

  type Mode = 'idle' | 'drive' | 'watch' | 'coach' | 'race' | 'duel';
  type Look = CarState['look'];
  interface Entry {
    run: Run;
    look: Look;
    /** The car after each sixtieth of the current decision. */
    path: Car[];
    from: Car;
    pick: (view: number[]) => Key | null | Promise<Key | null>;
    over: number;
  }

  let mode = $state<Mode>('idle');
  let status = $state('');
  let entries: Entry[] = [];
  let weights = $state.raw<Weights | null>(null);
  let rival = $state.raw<Weights | null>(null);
  let scores = $state.raw<{ plain: number; last: number } | null>(null);
  let ends = $state<{ plain: string; last: string }>({ plain: '', last: '' });
  let training = $state(false);
  let pressed = $state<Key>(1);
  let wheel = $state<'you' | 'ghost'>('ghost');
  let share = $state(0);
  let dots = $state.raw<{ x: number; y: number; look: Look }[]>([]);
  let quick = $state(false);
  /** The keys the program pressed on this drive, to explain why it left the road. */
  let used = new Set<Key>();
  /** Nobody has driven in this step yet: the road invites you. */
  let fresh = $state(true);
  let sheep = $state.raw<readonly Sheep[]>(FLOCKS.none);
  let startled: Sheep | null = null;
  let taken = $state(0);

  // ── Three moments for step 2, from a real lap ──
  const film = (() => {
    const hands = driver(someone(44), 44, []);
    const cars: Car[] = [];
    const { moments } = drive([], (run) => (cars.push(run.car), hands(run.car, run.near)));
    // The middle of the longest time each key was held.
    return ([0, 1, 2] as Key[]).map((key) => {
      let best = [0, 0];
      for (let i = 0, from = 0; i <= moments.length; i++)
        if (moments[i]?.key !== key) {
          if (i - from > best[1] - best[0]) best = [from, i];
          from = i + 1;
        }
      const at = (best[0] + best[1]) >> 1;
      return { car: cars[at], view: moments[at].view, key };
    });
  })();
  let chosen = $state(0);
  let rows = $state.raw<Weights>(BLANK);
  let sure = $state.raw<number[] | null>(null);
  let lessons = $state(0);
  const moment = $derived(film[chosen]);

  async function ask<T>(fn: string, args: unknown[][]): Promise<T[] | null> {
    try {
      const got = await bench.python.draw({ ask: { a: [fn, args] }, limit: LINES });
      return (got.a as T[] | undefined) ?? null;
    } catch {
      return null; // Python was stopped; the next run asks again.
    }
  }
  const isWeights = (w: unknown, width: number): w is Weights =>
    Array.isArray(w) &&
    w.length === 3 &&
    w.every((r) => Array.isArray(r) && r.length === width && r.every((v) => typeof v === 'number'));

  async function readChances() {
    const { view } = moment;
    const got = await ask<number>(
      'score',
      rows.map((r) => [r, view]),
    );
    const c = got && (await ask<number[]>('chances', [[got]]));
    sure = c?.[0]?.every((v) => typeof v === 'number') ? c[0] : null;
  }
  async function learnOnce() {
    const got = await ask<Weights>('learn', [[moment.view, moment.key, rows]]);
    if (!got || !isWeights(got[0], 10)) return;
    rows = got[0];
    lessons += 1;
    await readChances();
  }
  function choose(k: number) {
    chosen = k;
    rows = BLANK;
    lessons = 0;
    sheep = FLOCKS.none;
    cut = true;
    void readChances();
  }

  // ── Training with the learner's functions ──
  let job = 0;
  async function build(announce = true) {
    const mine = ++job;
    const kind = show;
    if (kind === 'hand') {
      weights = HAND;
      if (announce && bench.result) watch();
      return;
    }
    if (kind === 'moment') return void readChances();
    training = true;
    const lap = shuffled(garage.lap.map(pairOf));
    const fixes = shuffled(garage.fixes.map(pairOf));
    let got: unknown[] | null = null;
    if (kind !== 'lap') got = await ask('coach', [[lap, fixes, PASSES]]);
    got ??= await ask('train', [[lap, PASSES]]);
    if (mine !== job) return;
    weights = isWeights(got?.[0], 10) ? got[0] : null;
    if (kind === 'score') {
      const all = [...garage.lap, ...garage.fixes];
      const other = await ask('train', [[shuffled(all.map(pairWithLast)), PASSES]]);
      if (mine !== job) return;
      rival = isWeights(other?.[0], 13) ? other[0] : null;
      if (weights && rival) {
        const a = await ask<number>('accuracy', [
          [all.map(pairOf), weights],
          [all.map(pairWithLast), rival],
        ]);
        if (mine !== job) return;
        const [plain, last] = a ?? [];
        scores = typeof plain === 'number' && typeof last === 'number' ? { plain, last } : null;
      }
    }
    training = false;
    if (announce && weights && mode === 'idle' && bench.result) watch();
  }

  // ── Who presses what ──
  const byWeights = (w: Weights, memory = false) => {
    return async function pick(this: Entry, view: number[]): Promise<Key | null> {
      const seen = memory ? remembering(view, this.run.last) : view;
      const k = (await ask<number>('press', [[seen, w]]))?.[0];
      return k === 0 || k === 1 || k === 2 ? k : null;
    };
  };
  const held = { left: false, right: false, straight: false };
  let tapped: Key | null = null;
  function hand(): Key {
    const tap = tapped;
    tapped = null;
    if (held.left !== held.right) return held.left ? 0 : 2;
    return tap ?? 1;
  }

  let moments: Moment[] = [];
  let grip = 0;
  function enter(look: Look, pick: Entry['pick']): Entry {
    const run = new Run(sheep);
    const entry: Entry = { run, look, path: [run.car], from: run.car, pick, over: 0 };
    entry.pick = pick.bind(entry);
    return entry;
  }
  function begin(next: Mode, flock: readonly Sheep[], cars: () => Entry[]) {
    mode = next;
    fresh = false;
    used = new Set();
    sheep = flock;
    startled = null;
    entries = cars();
    moments = [];
    grip = 0;
    clock = next === 'drive' || next === 'race' ? -1.6 : -0.5;
    share = 0;
    cut = true;
    // A button that was down when the last drive ended never told us it came up.
    letGo();
    tapped = null;
    box.element?.scrollIntoView({ block: 'nearest' });
  }
  const flockNow = () => (show === 'coach' || show === 'score' ? FLOCKS.first : FLOCKS.none);

  function driveLap() {
    begin('drive', FLOCKS.none, () => [
      enter('you', function (this: Entry, view) {
        const key = hand();
        moments.push({ view, last: this.run.last, key });
        return key;
      }),
    ]);
    status =
      'You drive the yellow car. Steer with ← and →, or press the left or right half of the road. It goes forward by itself.';
  }
  function watch() {
    if (!weights) return;
    const w = weights;
    begin('watch', flockNow(), () => [enter('ghost', byWeights(w))]);
    status =
      show === 'hand'
        ? 'Your program drives the green car. Ten times a second it answers 0 (left), 1 (straight on) or 2 (right).'
        : 'Your ghost drives the green car.';
  }
  function coach() {
    if (!weights) return;
    const ghost = byWeights(weights);
    taken = 0;
    begin('coach', FLOCKS.first, () => [
      enter('ghost', function (this: Entry, view) {
        const now = held.left || held.right || held.straight || tapped !== null;
        grip = now ? 5 : grip - 1;
        if (grip <= 0) {
          wheel = 'ghost';
          this.look = 'ghost';
          return ghost.call(this, view);
        }
        wheel = 'you';
        this.look = 'you';
        const key = hand();
        moments.push({ view, last: this.run.last, key });
        taken = moments.length;
        return key;
      }),
    ]);
    status = 'The ghost drives. Press ← or → to take the wheel, and let go when it is safe.';
  }
  function race() {
    if (!weights) return;
    const w = weights;
    begin('race', FLOCKS.moved, () => [enter('you', () => hand()), enter('ghost', byWeights(w))]);
    status = 'You against your ghost. The sheep have moved.';
  }
  function duel() {
    if (!weights || !rival) return;
    const [a, b] = [weights, rival];
    ends = { plain: '', last: '' };
    begin('duel', FLOCKS.first, () => [
      enter('ghost', byWeights(a)),
      enter('rival', byWeights(b, true)),
    ]);
    status = 'Both ghosts start together.';
  }
  function stop() {
    mode = 'idle';
    entries = [];
    status = '';
    cut = true;
  }

  const where = (run: Run) => `${fmt(run.share * 100, 0)}% of the lap`;
  const how = (run: Run) =>
    run.ended === 'lap'
      ? `finished the lap in ${fmt(run.seconds, 1)} s`
      : run.ended === 'sheep'
        ? `bumped into a sheep at ${where(run)}`
        : `left the road at ${where(run)}`;

  /** A car has stopped: what that means depends on who was driving. */
  function ended(entry: Entry) {
    const { run } = entry;
    if (run.ended === 'sheep') startled = run.bumped;
    if (run.ended !== 'lap' && (mode === 'drive' || mode === 'coach')) {
      // A person gets another go from the same spot. The last second, which led here, is dropped.
      if (mode === 'drive' || wheel === 'you') moments.splice(-DECISIONS);
      status =
        run.ended === 'sheep'
          ? 'It bumped a sheep, which is fine and a little offended. Take the wheel before the next one.'
          : mode === 'drive'
            ? 'Off the road. I put you back and forgot the last second.'
            : 'Off the road. I put it back.';
      run.putBack();
      entry.path = [run.car];
      entry.from = run.car;
      grip = 0;
      cut = true;
      return;
    }
    if (mode === 'duel') ends[entry.look === 'rival' ? 'last' : 'plain'] = how(run);
    if (entries.some((e) => !e.run.ended)) {
      if (mode === 'race')
        status = entry.look === 'you' ? `You ${how(run)}.` : `Your ghost ${how(run)}. Go on!`;
      return;
    }
    finish();
  }
  function finish() {
    const [first, second] = entries;
    if (mode === 'drive') {
      garage.keepLap(moments);
      status =
        show === 'hand'
          ? `Lap done, and kept: your ghost learns from it in step 3. Now let a program drive: press Run.`
          : `Lap done: ${moments.length} moments. Your code learns from them when you press Run.`;
      if (bench.version > 0) void build(false);
    } else if (mode === 'coach') {
      if (moments.length) {
        garage.addFixes(moments);
        const count = moments.length;
        status = '';
        void build(false).then(() => {
          if (mode !== 'idle' || !weights) return;
          const deaf = weights.every((row) => row.slice(5, 9).every((w) => w === 0));
          status = deaf
            ? `You took the wheel for ${count} moments. Your code does not learn from them yet: all sheep weights are still 0.`
            : `You took the wheel for ${count} moments, and the ghost has learned from them. Watch it.`;
        });
      } else status = 'You never took the wheel, so there is nothing new to learn from.';
    } else if (mode === 'race') {
      const [you, ghost] = [first.run, second.run];
      const line = `You ${how(you)}. Your ghost ${how(ghost)}.`;
      status =
        you.ended === 'lap' && ghost.ended !== 'lap'
          ? `${line} The teacher still wins.`
          : ghost.ended === 'lap' && you.ended !== 'lap'
            ? `${line} Your student has passed you.`
            : line;
    } else if (mode === 'duel') status = 'Now compare the scores with what happened on the road.';
    else {
      status = `${show === 'hand' ? 'Your program' : 'The ghost'} ${how(first.run)}.`;
      if (first.run.ended !== 'lap' && used.size === 1) {
        const [k] = used;
        status += ` It answered ${k} every time, and ${k} means “${KEY_NAMES[k]}”.`;
        if (show === 'hand') status += ' Change the last line of the code, and press Run again.';
      }
    }
    mode = 'idle';
  }

  // ── The loop ──
  let clock = 0;
  let cut = true;
  let waiting = false;
  const TICK = 1 / DECISIONS;
  async function decideAll() {
    waiting = true;
    const live = entries.filter((e) => !e.run.ended);
    const mine = entries;
    const keys = await Promise.all(live.map((e) => e.pick(e.run.view())));
    waiting = false;
    if (mine !== entries || mode === 'idle') return;
    if (keys.some((k) => k === null)) {
      status = 'The ghost got no key from your `press`. Go back to step 1 and run it again.';
      mode = 'idle';
      return;
    }
    live.forEach((e, i) => {
      used.add(keys[i]!);
      e.from = e.run.car;
      e.path = e.run.press(keys[i]!);
    });
    clock = 0;
  }
  function between(a: Car, b: Car, t: number): Car {
    const mix = (k: keyof Car) => a[k] + (b[k] - a[k]) * t;
    return { x: mix('x'), y: mix('y'), heading: mix('heading'), turning: mix('turning') };
  }
  function carNow(e: Entry): Car {
    const at = clamp((clock / TICK) * 6, 0, e.path.length);
    const i = Math.min(e.path.length - 1, Math.floor(at));
    return between(i === 0 ? e.from : e.path[i - 1], e.path[i], clamp(at - i, 0, 1));
  }

  let canvas: HTMLCanvasElement | undefined = $state();
  let scene: Scene3D | null = null;
  let flat = $state(false);
  let seen = true;
  class Box extends ElementSize {
    element: HTMLElement | null = null;
  }
  const box = new Box(640, 400);
  const height = $derived(clamp(Math.round(box.width * (box.width < 520 ? 0.95 : 0.62)), 300, 460));

  const palette = (el: Element): Palette => ({
    sky: readToken(el, '--inst-panel'),
    dark: readToken(el, '--inst-bg'),
    edge: readToken(el, '--inst-edge'),
    light: readToken(el, '--inst-ink'),
    dim: readToken(el, '--inst-ink-3'),
    you: kindColor(el, 'token'),
    ghost: kindColor(el, 'prob'),
    rival: kindColor(el, 'attention'),
    beam: kindColor(el, 'vector'),
  });

  function frame(dt: number, t: number) {
    const fast = quick && (mode === 'watch' || mode === 'duel') ? 3 : 1;
    if (mode !== 'idle' && !waiting) {
      const starting = clock < 0;
      clock = starting ? Math.min(0, clock + dt) : clock + dt * fast;
      if (starting ? clock === 0 : clock >= TICK) {
        clock = Math.max(0, starting ? 0 : TICK);
        for (const e of entries) {
          if (!e.run.ended || e.over) continue;
          e.over = 1;
          ended(e);
          if (!e.run.ended) e.over = 0;
        }
        // `ended` may have finished the drive.
        if ((mode as Mode) !== 'idle') void decideAll();
      }
    }
    const still = show === 'moment' ? moment : null;
    const cars: CarState[] = still
      ? [{ car: still.car, look: 'you', key: still.key }]
      : entries.length
        ? entries.map((e) => ({ car: carNow(e), look: e.look, key: e.run.last }))
        : [{ car: startOf(ROAD), look: idleLook, key: 1 }];
    let follow = 0;
    if (entries.length > 1 && entries[0].run.ended && !entries[1].run.ended) follow = 1;
    const lead = entries[follow];
    if (lead) {
      if (pressed !== lead.run.last) pressed = lead.run.last;
      const s = Math.round(lead.run.share * 100) / 100;
      if (s !== share) share = s;
    }
    if (t - drawnMap > 0.09) {
      drawnMap = t;
      dots = cars.map(({ car, look }) => ({ x: car.x, y: car.y, look }));
    }
    const eyes = still || (lead && mode !== 'drive' && mode !== 'race');
    scene?.draw({
      t,
      dt,
      cars,
      follow,
      sheep,
      startled,
      beams: eyes ? seeing(cars[follow].car, []).slice(0, BEAMS.length) : null,
      cut,
    });
    cut = false;
  }
  let drawnMap = 0;

  onMount(() => {
    let gone = false;
    let raf = 0;
    let before = 0;
    const stopTheme = onThemeChange(() => canvas && scene?.setPalette(palette(canvas)));
    const eye = new IntersectionObserver(([e]) => (seen = e.isIntersecting));
    if (canvas) eye.observe(canvas);
    const loop = (now: number) => {
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.1, (now - before) / 1000 || 0);
      before = now;
      if (seen || mode !== 'idle') frame(dt, now / 1000);
    };
    import('./world').then(({ Scene3D, hasWebGL }) => {
      if (gone || !canvas) return;
      if (hasWebGL()) {
        try {
          scene = new Scene3D(canvas, palette(canvas));
          scene.resize(box.width, height, window.devicePixelRatio || 1);
        } catch {
          flat = true;
        }
      } else flat = true;
      raf = requestAnimationFrame(loop);
    });
    return () => {
      gone = true;
      job++;
      cancelAnimationFrame(raf);
      eye.disconnect();
      stopTheme();
      scene?.dispose();
    };
  });
  $effect(() => {
    scene?.resize(box.width, height, window.devicePixelRatio || 1);
  });

  // Another step: the road is empty again.
  $effect(() => {
    void bench.step.id;
    untrack(() => {
      fresh = true;
      job++;
      stop();
      training = false;
      weights = show === 'hand' ? null : weights;
      rival = scores = null;
      ends = { plain: '', last: '' };
      sheep = flockNow();
      if (show === 'moment') choose(0);
    });
  });
  // Python holds new functions.
  $effect(() => {
    if (bench.version > 0) untrack(() => void build());
  });
  // The code changed or failed: what is on the road belongs to the old code.
  $effect(() => {
    if (bench.result?.error) untrack(stop);
  });

  // ── Hands ──
  const canGhost = $derived(weights !== null && bench.version > 0 && !training);
  const idleLook: Look = $derived(
    show === 'hand' || (show === 'lap' && !weights) ? 'you' : 'ghost',
  );
  const steering = $derived(mode === 'drive' || mode === 'coach' || mode === 'race');
  const KEYMAP: Record<string, keyof typeof held> = {
    ArrowLeft: 'left',
    a: 'left',
    A: 'left',
    ArrowRight: 'right',
    d: 'right',
    D: 'right',
    ArrowUp: 'straight',
    w: 'straight',
    W: 'straight',
  };
  function hold(side: keyof typeof held, down: boolean) {
    held[side] = down;
    if (down) tapped = side === 'left' ? 0 : side === 'right' ? 2 : 1;
  }
  function onkey(event: KeyboardEvent, down: boolean) {
    const side = KEYMAP[event.key];
    if (down && !event.repeat && takesOver(event)) start(yourTurn!);
    if (!side || !steering || event.ctrlKey || event.metaKey || event.altKey) {
      if (side && !down) held[side] = false;
      return;
    }
    event.preventDefault();
    if (!event.repeat) hold(side, down);
  }
  /** What an arrow key starts when you are not driving yet. */
  const yourTurn = $derived(
    show === 'hand' || show === 'lap'
      ? driveLap
      : !canGhost || show === 'moment'
        ? null
        : show === 'coach'
          ? coach
          : race,
  );
  /** An arrow key drives whenever a car is in sight, unless you are writing code. */
  function takesOver(event: KeyboardEvent) {
    const { key, target } = event;
    if (key !== 'ArrowLeft' && key !== 'ArrowRight') return false;
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return false;
    if (!seen || !yourTurn || (mode !== 'idle' && mode !== 'watch')) return false;
    return !(target as Element | null)?.closest?.(
      '[contenteditable="true"], input, textarea, select',
    );
  }
  function letGo() {
    held.left = held.right = held.straight = false;
  }
  function start(action: () => void) {
    // The arrow keys should steer, not move a cursor in the editor.
    (document.activeElement as HTMLElement | null)?.blur();
    action();
  }
  const who = $derived(
    mode === 'drive'
      ? 'You drive'
      : mode === 'coach'
        ? wheel === 'you'
          ? 'You drive'
          : 'Ghost drives'
        : mode === 'watch'
          ? show === 'hand'
            ? `Your program drives: ${pressed}, ${KEY_NAMES[pressed]}`
            : 'Ghost drives'
          : '',
  );
  const percent = (v: number) => `${fmt(100 * v, 1)}%`;
</script>

<svelte:window onkeydown={(e) => onkey(e, true)} onkeyup={(e) => onkey(e, false)} onblur={letGo} />

<div class="game" style:height="{height}px" use:box.observe bind:this={box.element}>
  <canvas
    bind:this={canvas}
    class:is-hidden={flat}
    role="img"
    aria-label="A road through a meadow at dusk, seen from behind a small car."
  ></canvas>
  <div class="map" class:is-big={flat}>
    <MiniMap {sheep} {dots} />
  </div>
  {#if show !== 'moment' && mode !== 'idle'}
    <div class="lamps" aria-hidden="true">
      {#each ['←', '↑', '→'] as arrow, k (k)}
        <span class:is-on={pressed === k}>{arrow}</span>
      {/each}
      {#if who}<b class:is-you={who.startsWith('You ')}>{who}</b>{/if}
    </div>
  {/if}
  {#if mode === 'idle' && fresh && (show === 'hand' || (show === 'lap' && !garage.ownLap))}
    <div class="invite">
      <Button onclick={() => start(driveLap)}>Drive the car</Button>
      <p>
        <span class="by-key">Press <kbd>←</kbd> or <kbd>→</kbd> to start. </span>No code needed.
      </p>
    </div>
  {/if}
  {#if steering}
    {#each ['left', 'right'] as const as side (side)}
      <button
        type="button"
        class="pad is-{side}"
        aria-label="Steer {side}"
        onpointerdown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          hold(side, true);
        }}
        onpointerup={() => hold(side, false)}
        onpointercancel={() => hold(side, false)}
        oncontextmenu={(e) => e.preventDefault()}
      >
        {side === 'left' ? '←' : '→'}
      </button>
    {/each}
  {/if}
</div>

<p class="status" role="status">
  {#if training}Training with your code…{:else if status}{status}{:else if show === 'moment'}
    The person at the wheel pressed “{KEY_NAMES[moment.key]}” here.{:else if show === 'hand'}
    This is your car. Take it for a lap, and then press Run to see your program drive.{:else if show === 'lap'}
    {garage.ownLap
      ? `Your lap is ready: ${garage.lap.length} moments.`
      : `A borrowed lap is ready: ${garage.lap.length} moments. Your own is more fun.`}{:else if show === 'coach'}
    Your ghost from step 3, and five sheep.{:else}
    Two ghosts, trained on the same moments.{/if}
</p>

<div class="actions">
  {#if mode !== 'idle'}
    <Button variant="quiet" onclick={stop}>Stop</Button>
    {#if mode === 'watch' || mode === 'duel'}
      <Button variant="quiet" onclick={() => (quick = !quick)}>
        {quick ? 'Normal speed' : 'Three times faster'}
      </Button>
    {:else if mode === 'coach'}
      <span class="note">{taken} moments at the wheel</span>
    {/if}
  {:else if show === 'hand' && fresh}
    <!-- The button on the road is enough. -->
  {:else if show === 'hand'}
    <Button onclick={() => start(driveLap)}>Drive it yourself</Button>
    <Button variant="quiet" onclick={watch} disabled={!canGhost || !bench.result}>
      Let my program drive
    </Button>
  {:else if show === 'moment'}
    {#each film as { key }, k (k)}
      <Button variant={k === chosen ? undefined : 'quiet'} onclick={() => choose(k)}>
        {['Bend to the left', 'Straight on', 'A touch to the right'][key]}
      </Button>
    {/each}
  {:else if show === 'lap'}
    <Button onclick={() => start(driveLap)}>
      {garage.ownLap ? 'Drive a new lap' : 'Drive a lap'}
    </Button>
    <Button variant="quiet" onclick={watch} disabled={!canGhost}>Watch the ghost</Button>
  {:else if show === 'coach'}
    <Button variant="quiet" onclick={watch} disabled={!canGhost}>Watch the ghost</Button>
    <Button onclick={() => start(coach)} disabled={!canGhost}>
      {garage.ownFixes ? 'Coach it again' : 'Coach it'}
    </Button>
    <Button variant="quiet" onclick={() => start(race)} disabled={!canGhost}>Race it</Button>
    {#if garage.ownFixes}
      <button
        type="button"
        class="plain"
        onclick={() => {
          garage.dropFixes();
          void build(false);
        }}
      >
        Forget my corrections
      </button>
    {/if}
  {:else}
    <Button onclick={duel} disabled={!canGhost || !rival}>Let them race</Button>
    <Button variant="quiet" onclick={() => start(race)} disabled={!canGhost}>
      Race the first one
    </Button>
  {/if}
</div>

{#if show === 'moment'}
  <div class="chances">
    {#each KEY_NAMES as name, k (k)}
      <div class="row" class:is-key={k === moment.key}>
        <span>{name}{k === moment.key ? ', pressed' : ''}</span>
        <span class="bar"><i style:width="{100 * (sure?.[k] ?? 0)}%"></i></span>
        <span class="value">{sure ? percent(sure[k]) : ''}</span>
      </div>
    {/each}
    <div class="actions">
      <Button onclick={learnOnce} disabled={!sure || !bench.version}>Learn it once more</Button>
      <Button variant="quiet" onclick={() => choose(chosen)} disabled={!lessons}>Forget it</Button>
      <span class="note">{lessons} {lessons === 1 ? 'time' : 'times'}</span>
    </div>
  </div>
{:else if show === 'score'}
  <table>
    <thead><tr><th>Ghost</th><th>Score</th><th>On the road</th></tr></thead>
    <tbody>
      <tr>
        <th scope="row"><i class="dot is-ghost"></i>sees the road and the sheep</th>
        <td>{scores ? percent(scores.plain) : ''}</td>
        <td>{ends.plain || '?'}</td>
      </tr>
      <tr>
        <th scope="row"><i class="dot is-rival"></i>also knows the last key</th>
        <td>{scores ? percent(scores.last) : ''}</td>
        <td>{ends.last || '?'}</td>
      </tr>
    </tbody>
  </table>
{:else if show !== 'hand' && weights && bench.version > 0}
  <WeightTable {weights} />
{/if}

<style>
  .game {
    position: relative;
    margin: calc(-1 * var(--sp-4)) calc(-1 * var(--sp-4)) 0;
    overflow: hidden;
    background: var(--surface-sunk);
    touch-action: manipulation;
    user-select: none;
    -webkit-user-select: none;
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
  }
  .is-hidden {
    visibility: hidden;
  }
  .map {
    position: absolute;
    top: var(--sp-3);
    right: var(--sp-3);
    width: clamp(6rem, 22%, 9.5rem);
  }
  .map.is-big {
    inset: var(--sp-4);
    width: auto;
  }
  .lamps {
    position: absolute;
    top: var(--sp-3);
    left: var(--sp-3);
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-1);
  }
  .lamps span {
    display: grid;
    place-items: center;
    width: 2rem;
    height: 2rem;
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text-2);
  }
  .lamps .is-on {
    background: var(--text);
    color: var(--surface);
  }
  .lamps b {
    margin-left: var(--sp-2);
    padding: 0.25em 0.6em;
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--c-prob);
    font-size: var(--fs-0);
    font-weight: 600;
  }
  .lamps .is-you {
    color: var(--c-token);
  }
  .invite {
    position: absolute;
    inset: auto 0 4%;
    display: grid;
    justify-items: center;
    gap: var(--sp-2);
    font-size: var(--fs-1);
    text-align: center;
  }
  .invite p {
    padding: 0.3em 0.8em;
    border-radius: var(--r-ctl);
    background: var(--surface);
  }
  @media (hover: none) {
    .by-key {
      display: none;
    }
  }
  kbd {
    padding: 0.05em 0.45em;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
  }
  .pad {
    position: absolute;
    bottom: 0;
    display: flex;
    align-items: flex-end;
    width: 50%;
    height: 72%;
    padding: var(--sp-4);
    border: 0;
    background: none;
    color: var(--text);
    font-size: 2rem;
    line-height: 1;
    opacity: 0.65;
    cursor: pointer;
    touch-action: none;
    -webkit-tap-highlight-color: transparent;
  }
  .pad.is-left {
    left: 0;
  }
  .pad.is-right {
    right: 0;
    justify-content: flex-end;
  }
  .pad:active {
    opacity: 1;
  }
  .status {
    min-height: 3em;
    margin-top: var(--sp-3);
    font-size: var(--fs-1);
    line-height: 1.5;
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2) var(--sp-3);
    margin-top: var(--sp-2);
  }
  .note,
  .value {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text-2);
  }
  .plain {
    min-height: 2rem;
    padding: 0;
    border: 0;
    background: none;
    color: var(--text-2);
    font: inherit;
    font-size: var(--fs-0);
    text-decoration: underline;
    text-underline-offset: 0.2em;
    cursor: pointer;
  }
  .chances {
    display: grid;
    gap: var(--sp-2);
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
    font-size: var(--fs-1);
  }
  .row {
    display: grid;
    grid-template-columns: 9.5rem minmax(0, 1fr) 3.6rem;
    align-items: center;
    gap: var(--sp-3);
    color: var(--text-2);
  }
  .is-key {
    color: var(--text);
    font-weight: 600;
  }
  .bar {
    height: 0.75rem;
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    overflow: hidden;
  }
  .bar i {
    display: block;
    height: 100%;
    background: var(--c-prob);
    transition: width var(--t-med) var(--ease);
  }
  .value {
    text-align: right;
  }
  table {
    width: 100%;
    margin-top: var(--sp-4);
    border-collapse: collapse;
    font-size: var(--fs-1);
  }
  th,
  td {
    padding: var(--sp-2) var(--sp-3) var(--sp-2) 0;
    border-top: 1px solid var(--line);
    text-align: left;
    vertical-align: top;
    font-weight: 400;
  }
  thead th {
    border: 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  td {
    font-variant-numeric: tabular-nums;
  }
  .dot {
    display: inline-block;
    width: 0.65em;
    height: 0.65em;
    margin-right: 0.5em;
    border-radius: 50%;
  }
  .is-ghost {
    background: var(--c-prob);
  }
  .is-rival {
    background: var(--c-attention);
  }
</style>
