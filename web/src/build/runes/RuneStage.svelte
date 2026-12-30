<!--
  RuneStage: the right side of "Draw a rune, cast a spell". A corridor in 3D, and a glass in front
  of it to draw on. From the first Run on, everything that reads or learns is the learner's own
  Python; only the ready-made network of step 1 is read in TypeScript until then.
-->
<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import {
    Button,
    ElementSize,
    LineChart,
    kindColor,
    kindVar,
    onThemeChange,
    readToken,
  } from '@kit';
  import type { DataKind } from '@kit/kinds';
  import { fmt } from '@core/format';
  import { clamp } from '@core/math';
  import type { Bench } from '../exercise';
  import Glyph from './Glyph.svelte';
  import Neurons from './Neurons.svelte';
  import { MORE, PASSES, best, dice, fresh, look, random, shuffled, type Net } from './network';
  import { EACH, type Notebook } from './notebook.svelte';
  import { FOES, Quest, ROUND } from './quest';
  import {
    ALL,
    BOOK,
    RUNES,
    SIDE,
    even,
    hand,
    hurried,
    lengthOf,
    moved,
    pixels,
    type Drawing,
    type Example,
    type Rune,
  } from './rune';
  import { READY, type RuneStageSpec } from './runes';
  import type { Corridor, Palette } from './world';

  let { bench, notebook }: { bench: Bench<RuneStageSpec>; notebook: Notebook } = $props();
  const show = $derived(bench.step.stage.show);

  /** 100 drawings by 25 made-up people, in any size and place. No network here learns from them. */
  const STRANGERS: Example[] = Array.from({ length: 25 }, (_, i) => hurried(501 + i, 4)).flat();
  /** The colors spells have in the corridor. They belong to the game, not to the data. */
  const SPELLS: readonly DataKind[] = ['grad', 'vector', 'token', 'attention'];

  type Mode = 'free' | 'round' | 'page';
  let mode = $state<Mode>('free');
  let status = $state('');
  let quest = new Quest(null, 3, 0);
  let wanted = $state<Rune>(0);
  let hud = $state<{ stopped: number; loaded: Rune | null }>({ stopped: 0, loaded: null });
  /** The last drawing and what was read in it. */
  let last = $state.raw<{ drawing: Drawing; meant: Rune; sure: number[] | null } | null>(null);
  let added = $state(false);
  /** Nobody has drawn in this step yet: the glass invites you. */
  let untouched = $state(true);
  let record = $state<number | null>(null);

  // ── Asking the learner's Python ──
  async function ask<T>(fn: string, rows: unknown[][]): Promise<T[] | null> {
    try {
      const got = await bench.python.draw({ ask: { a: [fn, rows] }, fast: true });
      return (got.a as T[] | undefined) ?? null;
    } catch {
      return null; // Python was stopped; the next run asks again.
    }
  }
  const isRow = (r: unknown, width: number) =>
    Array.isArray(r) && r.length === width && r.every((v) => typeof v === 'number');
  const isNet = (n: unknown): n is Net =>
    Array.isArray(n) &&
    n.length === 2 &&
    n[0].length === START[0].length &&
    n[0].every((r: unknown) => isRow(r, SIDE * SIDE + 1)) &&
    n[1].every((r: unknown) => isRow(r, START[0].length + 1));
  /** The four chances for each drawing, by the learner's `look`. */
  async function readings(net: Net, drawings: Drawing[]): Promise<number[][] | null> {
    const got = (await ask<number[][]>('readings', [[net, drawings]]))?.[0];
    return got?.every((r) => isRow(r, 4)) ? got : null;
  }

  // ── The networks ──
  const START = fresh();
  /** Step 3: the network that learns from one drawing. */
  let pupil = $state.raw<Net>(START);
  let lessons = $state(0);
  /** Steps 4 and 5: trained on the page as it is, and on varied versions. */
  let plain = $state.raw<Net | null>(null);
  let varied = $state.raw<Net | null>(null);
  type Marks = [pass: number, page: number, strangers: number][];
  let marks = $state.raw<Marks>([]);
  let scores = $state.raw<{ plain?: Marks[0]; varied?: Marks[0] }>({});
  let training = $state(false);
  let samples = $state.raw<Drawing[]>([]);
  let curve = $state.raw<[number, number][]>([]);
  let shock = $state<number | null>(null);

  /** Step 1 plays with a ready-made network until the learner's own neuron has run. */
  const byHand = $derived(show === 'neuron' && !bench.result);
  const reader = $derived(
    show === 'blame'
      ? pupil
      : show === 'train'
        ? plain
        : show === 'vary'
          ? (varied ?? plain)
          : READY,
  );
  const who = $derived(
    byHand
      ? 'A ready-made network reads'
      : show === 'neuron'
        ? 'Your neurons read'
        : show === 'surprise'
          ? 'The ready-made network reads'
          : 'Your network reads',
  );
  const canRead = $derived(byHand || (bench.version > 0 && reader !== null && !training));

  let job = 0;
  async function score(net: Net, pass: number): Promise<Marks[0] | null> {
    const page = notebook.page;
    const all = await readings(
      net,
      [...page, ...STRANGERS].map(([d]) => d),
    );
    if (!all) return null;
    const hits = [...page, ...STRANGERS].map(([, rune], i) => best(all[i]) === rune);
    const share = (list: boolean[]) => (100 * list.filter(Boolean).length) / list.length;
    return [pass, share(hits.slice(0, page.length)), share(hits.slice(page.length))];
  }
  /** Trains in short turns, so that you can watch the lines grow. */
  async function trainWith(fn: string, passes: number, mine: number): Promise<Net | null> {
    let net = START;
    const page = shuffled(notebook.page);
    const turn = Math.ceil(passes / 20);
    const from = await score(net, 0);
    if (mine !== job || !from) return null;
    marks = [from];
    for (let done = 0; done < passes; done += turn) {
      const got = (await ask('' + fn, [[net, page, turn]]))?.[0];
      if (mine !== job || !isNet(got)) return null;
      net = got;
      const mark = await score(net, done + turn);
      if (mine !== job || !mark) return null;
      marks = [...marks, mark];
    }
    return net;
  }
  async function train() {
    const mine = ++job;
    const both = show === 'vary';
    if (mode === 'round') leave();
    training = true;
    quest.loaded = null;
    plain = varied = null;
    scores = {};
    added = false;
    const first = await trainWith('train', PASSES, mine);
    if (mine !== job) return;
    plain = first;
    if (first) scores = { plain: marks.at(-1) };
    if (both && first) {
      const next = random(5);
      const some = ALL.slice(0, 3).flatMap((r) => {
        const d = notebook.page.find(([, rune]) => rune === r)![0];
        return [0, 1].map(() => [d, ...dice(next)]);
      });
      const got = await ask<Drawing>('vary', some);
      if (mine !== job) return;
      samples = got?.every((d) => Array.isArray(d) && d.every((p) => isRow(p, 2))) ? got : [];
      const second = await trainWith('train_varied', MORE, mine);
      if (mine !== job) return;
      varied = second;
      if (second) scores = { ...scores, varied: marks.at(-1) };
    }
    training = false;
    last = null;
    if (!first) status = '';
    else if (both && varied)
      status = 'Your network has learned. Draw small, draw crooked, or play a round.';
    else
      status =
        'Your network has learned your page. Play a round, and then draw a small one in a corner.';
  }

  /** Python holds new functions: do what this step shows. */
  async function renew() {
    const mine = ++job;
    training = false;
    if (show === 'neuron') {
      if (bench.result && !bench.result.error) demo();
    } else if (show === 'surprise') {
      const xs = Array.from({ length: 60 }, (_, i) => Math.max(0.001, (i / 59) ** 2));
      const got = await ask<number>(
        'surprise',
        xs.map((x) => [[x, 1 - x, 0, 0], 0]),
      );
      if (mine !== job) return;
      curve = got && isRow(got, 60) ? xs.map((x, i) => [x, got[i]]) : [];
      if (last) void measure();
    } else if (show === 'blame') {
      pupil = START;
      lessons = 0;
      if (last) void readAgain();
    } else if (bench.result && !bench.result.error) void train();
    else if (show === 'vary' || bench.version > 0) void train();
  }
  async function measure() {
    if (!last?.sure) return;
    const got = await ask<number>('surprise', [[last.sure, last.meant]]);
    shock = typeof got?.[0] === 'number' ? got[0] : null;
  }
  async function readAgain() {
    if (!last) return;
    const { drawing, meant } = last;
    const sure = (await readings(pupil, [drawing]))?.[0] ?? null;
    if (last?.drawing === drawing) last = { drawing, meant, sure };
  }
  async function teach(times: number) {
    if (!last) return;
    let net: Net = pupil;
    for (let i = 0; i < times; i++) {
      const got = (await ask('learn', [[net, pixels(last.drawing), last.meant]]))?.[0];
      if (!isNet(got)) return;
      net = got;
    }
    pupil = net;
    lessons += times;
    await readAgain();
    const sure = last?.sure;
    if (!sure) return;
    const now = best(sure);
    if (now === last!.meant && sure[now] > 0.5 && quest.foe === now && quest.open) {
      flying = last!.drawing;
      quest.load(now);
      status = `Now it says ${say(sure)}. Cast it.`;
    }
  }

  // ── A drawing is finished ──
  let flying = $state.raw<Drawing | null>(null);
  let squares: { ink: number[]; at: number } | null = null;
  let busy = false;
  let queued: Drawing | null = null;
  async function finish(drawing: Drawing) {
    untouched = false;
    if (mode === 'page') {
      const rune = notebook.wanted;
      if (rune === null) return;
      notebook.add(drawing, rune);
      squares = { ink: pixels(drawing), at: clock };
      if (notebook.own) {
        mode = 'free';
        status = 'Your page is full.';
        if (bench.version > 0) void train();
      }
      return;
    }
    if (!canRead || busy) return;
    if (!quest.open) {
      queued = drawing; // The last goblin is not done yet: this one is for the next.
      return;
    }
    const meant = quest.foe;
    squares = { ink: pixels(drawing), at: clock };
    busy = true;
    const net = reader!;
    const sure = byHand
      ? look(net, pixels(drawing))[1]
      : ((await readings(net, [drawing]))?.[0] ?? null);
    busy = false;
    added = false;
    last = { drawing, meant, sure };
    if (!sure) {
      status =
        'Your code gave no four chances for this drawing. Go back to step 1 and run it again.';
      return;
    }
    if (show === 'surprise') void measure();
    if (show === 'blame') {
      status = `You meant ${RUNES[meant]}. The network says ${say(sure)}.`;
      return;
    }
    const read = best(sure);
    if (!quest.load(read)) return;
    flying = drawing;
    status = even4(sure)
      ? 'Your neurons gave all four runes 25%, so the first one, fire, wins every time.'
      : `It reads ${say(sure)}. Cast it, or draw again.`;
  }
  /** Lets the waiting spell go. */
  function cast() {
    if (busy || !quest.cast()) return;
    status = '';
  }
  const even4 = (sure: number[]) => Math.max(...sure) - Math.min(...sure) < 1e-9;
  const say = (sure: number[]) => {
    const k = best(sure);
    return even4(sure)
      ? 'that all four are equally likely'
      : `${RUNES[k]}, and it is ${fmt(100 * sure[k], 0)}% sure`;
  };

  // ── Somebody else draws for you ──
  const helper = hand(77);
  const helperDice = random(8);
  let ghost: { line: Drawing; from: number } | null = null;
  function drawFor(rune: Rune, size = 0.85) {
    if (ghost || line) return;
    ghost = { line: moved(helper(rune, helperDice), size, 0, 0), from: clock };
  }
  /** After Run in step 1: a borrowed hand draws water for the burning goblin, and your neurons read it. */
  function demo() {
    leave();
    quest.call(1);
    last = null;
    setTimeout(() => drawFor(1), 500);
  }

  // ── The game ──
  function play() {
    (document.activeElement as HTMLElement | null)?.blur();
    quest = new Quest(show === 'vary' ? 10 : 14, Math.floor(clock * 10) + 1);
    mode = 'round';
    last = null;
    added = false;
    status = `${ROUND} goblins are coming. Draw the rune that stops each one, and cast it.`;
    box.element?.scrollIntoView({ block: 'nearest' });
  }
  function leave() {
    mode = 'free';
    queued = null;
    quest = new Quest(null, Math.floor(clock) + 2);
  }
  function over() {
    const { casts, hits, bumps, seconds } = quest;
    const quickest = record === null || seconds < record;
    if (quickest) record = seconds;
    status =
      `The corridor is clear in ${fmt(seconds, 0)} s. ${hits} of ${casts} spells were the right one` +
      (bumps
        ? `, and ${bumps} ${bumps === 1 ? 'goblin' : 'goblins'} reached you.`
        : ', and nobody reached you.') +
      (quickest ? ' That is your best time so far.' : ` Your best time is ${fmt(record!, 0)} s.`);
    leave();
  }
  function keep() {
    if (!last) return;
    notebook.addExtra(last.drawing, last.meant);
    added = true;
  }

  // ── The glass ──
  let canvas: HTMLCanvasElement | undefined = $state();
  let glass: HTMLCanvasElement | undefined = $state();
  let scene: Corridor | null = null;
  let flat = $state(false);
  let seen = true;
  let calm = false;
  let clock = 0;
  class Box extends ElementSize {
    element: HTMLElement | null = null;
  }
  const box = new Box(640, 420);
  const height = $derived(clamp(Math.round(box.width * (box.width < 520 ? 0.98 : 0.66)), 300, 480));
  /** The square you draw on: its left edge, top edge and side, in pixels of the page. */
  const pane = $derived.by(() => {
    const side = Math.min(height * 0.86, box.width * 0.92);
    return { x: (box.width - side) / 2, y: (height - side) * 0.55, side };
  });
  let line: Drawing | null = null;
  let pen: number | null = null;
  function at(event: PointerEvent): [number, number] {
    const r = glass!.getBoundingClientRect();
    const { x, y, side } = pane;
    return [
      ((event.clientX - r.left - x) / side) * 2 - 1,
      ((event.clientY - r.top - y) / side) * 2 - 1,
    ];
  }
  function down(event: PointerEvent) {
    if (event.button !== 0 || pen !== null || ghost) return;
    if (mode !== 'page' && !canRead) return;
    pen = event.pointerId;
    glass!.setPointerCapture(pen);
    line = [at(event)];
    squares = null;
  }
  function move(event: PointerEvent) {
    if (event.pointerId !== pen || !line) return;
    for (const e of event.getCoalescedEvents?.() ?? [event]) line.push(at(e));
    if (!event.getCoalescedEvents?.().length) line.push(at(event));
  }
  function up(event: PointerEvent, done = true) {
    if (event.pointerId !== pen) return;
    pen = null;
    const drawn = line;
    line = null;
    if (done && drawn) take(drawn);
  }
  function take(drawn: Drawing) {
    const inside = drawn.filter(([x, y]) => Math.abs(x) < 1 && Math.abs(y) < 1).length;
    if (lengthOf(drawn) < 0.35) {
      if (quest.loaded !== null) return cast();
      status = 'That was very short. Draw the whole rune in one stroke, without lifting the pen.';
      return;
    }
    if (inside < drawn.length / 2) {
      status = 'Most of that was outside the glass. Draw inside the four corners.';
      return;
    }
    void finish(even(drawn));
  }

  let ink = $state.raw<Record<string, string>>({});
  function paint() {
    const ctx = glass?.getContext('2d');
    if (!ctx || !glass) return;
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const [w, h] = [Math.round(box.width * ratio), Math.round(height * ratio)];
    if (glass.width !== w || glass.height !== h) [glass.width, glass.height] = [w, h];
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, box.width, height);
    const { x, y, side } = pane;
    const on = (p: readonly [number, number]) =>
      [x + ((p[0] + 1) / 2) * side, y + ((p[1] + 1) / 2) * side] as const;
    ctx.lineCap = ctx.lineJoin = 'round';

    // Four corners, so that you see where the glass is.
    ctx.strokeStyle = ink.light;
    ctx.globalAlpha = 0.55;
    ctx.lineWidth = 2;
    for (const [cx, cy] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ] as const) {
      const [px, py] = on([cx, cy]);
      ctx.beginPath();
      ctx.moveTo(px, py - cy * 16);
      ctx.lineTo(px, py);
      ctx.lineTo(px - cx * 16, py);
      ctx.stroke();
    }
    const stroke = (points: Drawing, width: number, alpha: number, color: string) => {
      if (!points.length) return;
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.beginPath();
      points.forEach((p, i) => (i ? ctx.lineTo(...on(p)) : ctx.moveTo(...on(p))));
      ctx.stroke();
    };
    const guide = mode === 'page' ? notebook.wanted : null;
    if (guide !== null && !line) {
      ctx.setLineDash([2, 12]);
      stroke(
        BOOK[guide].map(([a, b]) => [a * 0.93, b * 0.93]),
        3,
        0.6,
        ink.light,
      );
      ctx.setLineDash([]);
    }
    if (untouched && !line && !ghost && show === 'neuron' && quest.phase === 'come') {
      ctx.setLineDash([2, 12]);
      stroke([...BOOK[quest.foe]], 3, 0.55, ink.light);
      ctx.setLineDash([]);
    }
    let live = line;
    if (ghost) {
      const k = clamp((clock - ghost.from) / 0.7, 0, 1);
      live = ghost.line.slice(0, Math.max(2, Math.ceil(k * ghost.line.length)));
      if (k === 1) {
        const { line: whole } = ghost;
        ghost = null;
        void finish(even(whole));
      }
    }
    if (live) {
      stroke(live, 16, 0.25, ink.pen);
      stroke(live, 6, 1, ink.pen);
    }
    // What the network sees: the ink in each square.
    if (squares) {
      const k = (clock - squares.at) / 0.8;
      if (k > 1) squares = null;
      else {
        const cell = side / SIDE;
        ctx.fillStyle = ink.pen;
        squares.ink.slice(0, SIDE * SIDE).forEach((v, i) => {
          if (!v) return;
          ctx.globalAlpha = v * Math.min(1, 1.6 * (1 - k));
          ctx.fillRect(
            x + (i % SIDE) * cell + 1,
            y + Math.floor(i / SIDE) * cell + 1,
            cell - 2,
            cell - 2,
          );
        });
      }
    }
    ctx.globalAlpha = 1;
  }

  const palette = (el: Element): Palette => ({
    dark: readToken(el, '--inst-bg'),
    edge: readToken(el, '--inst-edge'),
    light: readToken(el, '--inst-ink'),
    dim: readToken(el, '--inst-ink-3'),
    spells: SPELLS.map((kind) => kindColor(el, kind)),
    skin: kindColor(el, 'prob'),
  });
  const inks = (el: Element) => ({
    light: readToken(el, '--inst-ink'),
    pen: kindColor(el, 'token'),
  });

  function frame(dt: number) {
    clock += dt;
    const what = mode === 'page' ? null : quest.tick(dt, line !== null || ghost !== null || busy);
    if (what) status = what;
    if (queued && quest.open) {
      const drawing = queued;
      queued = null;
      void finish(drawing);
    }
    if (quest.phase === 'over') over();
    // In step 3 the same one comes back, because the network is still learning that drawing.
    if (show === 'blame' && last && quest.open && quest.foe !== last.meant) quest.call(last.meant);
    if (wanted !== quest.foe) wanted = quest.foe;
    if (hud.stopped !== quest.stopped || hud.loaded !== quest.loaded)
      hud = { stopped: quest.stopped, loaded: quest.loaded };
    scene?.draw({ quest, drawing: flying, t: clock, dt, calm });
    paint();
  }

  onMount(() => {
    let gone = false;
    let raf = 0;
    let before = 0;
    calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const colors = () => {
      if (!canvas) return;
      ink = inks(canvas);
      scene?.setPalette(palette(canvas));
    };
    colors();
    const stopTheme = onThemeChange(colors);
    const eye = new IntersectionObserver(([e]) => (seen = e.isIntersecting));
    if (canvas) eye.observe(canvas);
    const loop = (now: number) => {
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.1, (now - before) / 1000 || 0);
      before = now;
      if (seen) frame(dt);
    };
    import('./world').then(({ Corridor, hasWebGL }) => {
      if (gone || !canvas) return;
      try {
        if (!hasWebGL()) throw new Error('no WebGL');
        scene = new Corridor(canvas, palette(canvas));
        scene.resize(box.width, height, window.devicePixelRatio || 1);
      } catch {
        flat = true;
      }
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

  // Another step: a new corridor.
  $effect(() => {
    void bench.step.id;
    untrack(() => {
      job++;
      training = added = false;
      untouched = true;
      last = null;
      shock = null;
      status = '';
      marks = [];
      samples = [];
      scores = {};
      plain = varied = null;
      pupil = START;
      lessons = 0;
      leave();
      if (show === 'neuron') quest.call(0);
    });
  });
  // Python holds new functions.
  $effect(() => {
    if (bench.version > 0) untrack(() => void renew());
  });

  /** Keys 1 to 4 draw a rune, for those who cannot or do not want to draw. The space bar casts. */
  function onkey(event: KeyboardEvent) {
    const k = '1234'.indexOf(event.key);
    if (!seen || mode === 'page' || !canRead || !quest.open) return;
    if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
    const target = event.target as Element | null;
    if (target?.closest?.('[contenteditable="true"], input, textarea, select')) return;
    if (event.key === ' ' && quest.loaded !== null && !target?.closest?.('button, a, summary')) {
      event.preventDefault();
      cast();
    } else if (k >= 0) drawFor(k as Rune);
  }
  const percent = (v: number) => `${fmt(100 * v, 0)}%`;
  const misread = $derived(
    last?.sure && best(last.sure) !== last.meant && (show === 'train' || show === 'vary'),
  );
  const trainer = $derived(show === 'train' || show === 'vary');
</script>

<svelte:window onkeydown={onkey} />

<div class="game" style:height="{height}px" use:box.observe bind:this={box.element}>
  <canvas
    class="corridor"
    bind:this={canvas}
    role="img"
    aria-label="A stone corridor with torches. In the way stands: the {FOES[wanted]}."
  ></canvas>
  {#if flat && mode !== 'page'}
    <p class="flat">In the way: the {FOES[wanted]}</p>
  {/if}
  <canvas
    class="glass"
    class:is-off={mode !== 'page' && !canRead}
    bind:this={glass}
    aria-hidden="true"
    onpointerdown={down}
    onpointermove={move}
    onpointerup={(e) => up(e)}
    onpointercancel={(e) => up(e, false)}
  ></canvas>
  <div class="top">
    {#if mode === 'page'}
      <b>Draw {notebook.wanted === null ? '' : RUNES[notebook.wanted]}</b>
      <span>{notebook.drawn.length + 1} of {4 * EACH}</span>
    {:else if training}
      <b>Your code is training…</b>
    {:else if canRead}
      <b>{who}</b>
      {#if mode === 'round'}<span>{hud.stopped} of {ROUND}</span>{/if}
    {/if}
  </div>
  {#if hud.loaded !== null && mode !== 'page'}
    <button type="button" class="cast" style:--spell={kindVar(SPELLS[hud.loaded])} onclick={cast}>
      Cast {RUNES[hud.loaded]}
    </button>
  {:else if untouched && mode === 'free' && canRead && !training && show === 'neuron'}
    <p class="invite">Draw the dotted rune on the glass, in one stroke</p>
  {/if}
</div>

<p class="status" role="status">
  {#if status}{status}{:else if show === 'neuron'}
    A frozen goblin is in the way. Draw fire, and then cast it.{:else if show === 'surprise'}
    Draw the rune for whoever is in the way, well or badly.{:else if show === 'blame'}
    A network that knows nothing. Draw the rune for the {FOES[wanted]}, and then teach it.{:else if training}
    Every drawing on the page goes through your learn, again and again.{:else if notebook.own}
    Your page is full: {notebook.page.length} drawings to learn from.{:else}
    A borrowed page is ready. Your own hand is more interesting.{/if}
</p>

<div class="actions">
  {#if mode === 'round'}
    <Button variant="quiet" onclick={leave}>Stop</Button>
  {:else if mode === 'page'}
    <Button variant="quiet" onclick={() => ((mode = 'free'), (status = ''))}>Later</Button>
    <Button variant="quiet" onclick={() => notebook.undo()} disabled={!notebook.drawn.length}>
      Undo the last one
    </Button>
  {:else if show === 'neuron' || trainer}
    {#if trainer && !notebook.own}
      <Button
        onclick={() => {
          job++;
          training = false;
          mode = 'page';
          last = null;
          status = 'Follow the dotted line loosely. Your own style is what it should learn.';
        }}
      >
        {notebook.drawn.length ? 'Go on with my page' : 'Fill in my page'}
      </Button>
    {/if}
    <Button
      variant={trainer && !notebook.own ? 'quiet' : 'solid'}
      onclick={play}
      disabled={!canRead}
    >
      Play a round
    </Button>
    {#if trainer && (plain || added)}
      <Button variant="quiet" onclick={train} disabled={training}>Train again</Button>
    {/if}
    {#if trainer && notebook.drawn.length}
      <button type="button" class="plain" onclick={() => notebook.clear()}>Empty my page</button>
    {/if}
  {:else}
    {#each ALL as rune (rune)}
      <Button
        variant={wanted === rune ? 'solid' : 'quiet'}
        onclick={() => {
          quest.call(rune);
          last = null;
          shock = null;
          pupil = START;
          lessons = 0;
          status = '';
        }}
      >
        The {FOES[rune]}
      </Button>
    {/each}
  {/if}
  {#if misread && mode !== 'page' && last}
    <Button variant="quiet" onclick={keep} disabled={added}>
      {added ? 'Added. Train again to use it' : `I meant ${RUNES[last.meant]}: add it to the page`}
    </Button>
  {/if}
</div>

<ul class="cards" role="list" aria-label="The four runes">
  {#each ALL as rune (rune)}
    {@const chance = last?.sure?.[rune]}
    <li class:is-wanted={mode === 'page' ? notebook.wanted === rune : wanted === rune}>
      <span class="glyph"><Glyph drawing={[...BOOK[rune]]} /></span>
      <span class="name"><b>{RUNES[rune]}</b> {FOES[rune]}</span>
      <span class="bar"><i style:width="{100 * (chance ?? 0)}%"></i></span>
      <span class="value">{chance === undefined ? '' : percent(chance)}</span>
    </li>
  {/each}
</ul>
{#if mode !== 'page'}
  <p class="note">
    Draw a rune, and it waits in front of you. Tap the glass or press the space bar to cast it, or
    draw again to replace it. Each rune stops the goblin named under it. The bars show how sure the
    network is. Keys <kbd>1</kbd> to <kbd>4</kbd> draw a rune for you.
  </p>
{/if}

{#if show === 'neuron'}
  <Neurons net={READY} />
{:else if show === 'surprise' && bench.version > 0}
  {#if curve.length}
    <div class="chart">
      <LineChart
        label="The surprise your function gives for each chance of the right rune"
        series={[{ name: 'surprise', kind: 'grad', points: curve }]}
        xLabel="chance of the right rune"
        yLabel="surprise"
        xDomain={[0, 1]}
        yDomain={[Math.min(0, ...curve.map(([, y]) => y)), Math.max(1, ...curve.map(([, y]) => y))]}
        height={190}
        legend="none"
        cursor={last?.sure ? Math.max(0.001, last.sure[last.meant]) : null}
      />
    </div>
  {/if}
  <p class="note">
    {last?.sure
      ? `You meant ${RUNES[last.meant]}, and it got ${percent(last.sure[last.meant])}. Your function says: surprise ${shock === null ? '…' : fmt(shock, 2)}.`
      : 'Draw something, and your surprise appears on the curve.'}
  </p>
{:else if show === 'blame'}
  <div class="actions">
    <Button onclick={() => teach(1)} disabled={!last?.sure}>Learn it once more</Button>
    <Button variant="quiet" onclick={() => teach(10)} disabled={!last?.sure}>Ten times</Button>
    <Button
      variant="quiet"
      disabled={!lessons}
      onclick={() => {
        pupil = START;
        lessons = 0;
        void readAgain();
      }}
    >
      Forget it
    </Button>
    <span class="value">{lessons} {lessons === 1 ? 'time' : 'times'}</span>
  </div>
  <Neurons net={pupil} from={START} />
{:else if trainer}
  {#if marks.length}
    <div class="chart">
      <LineChart
        label="Drawings read correctly while the network trains"
        series={[
          { name: 'its page', kind: 'prob', points: marks.map(([x, y]) => [x, y] as const) },
          {
            name: 'by strangers',
            kind: 'neutral',
            points: marks.map(([x, , y]) => [x, y] as const),
            dashed: true,
          },
        ]}
        xLabel="passes over the page"
        yLabel="read right, of 100"
        xDomain={[
          0,
          Math.max(PASSES, marks.at(-1)![0], show === 'vary' && scores.plain ? MORE : 0),
        ]}
        yDomain={[0, 100]}
        height={200}
      />
    </div>
  {/if}
  {#if show === 'vary' && scores.plain}
    <table>
      <thead><tr><th>Network</th><th>Its page</th><th>By strangers</th></tr></thead>
      <tbody>
        <tr>
          <th scope="row">step 4, the page as it is</th>
          <td>{fmt(scores.plain[1], 0)}%</td>
          <td>{fmt(scores.plain[2], 0)}%</td>
        </tr>
        <tr>
          <th scope="row">step 5, through your vary</th>
          <td>{scores.varied ? `${fmt(scores.varied[1], 0)}%` : '…'}</td>
          <td>{scores.varied ? `${fmt(scores.varied[2], 0)}%` : '…'}</td>
        </tr>
      </tbody>
    </table>
  {/if}
  {#if samples.length}
    <p class="note">Three drawings of the page, and what your vary made of each, twice:</p>
    <div class="samples">
      {#each samples as drawing, i (i)}<span>
          <Glyph {drawing} label="Varied drawing" />
        </span>{/each}
    </div>
  {/if}
  <p class="note">
    {notebook.own
      ? 'Your page.'
      : notebook.drawn.length
        ? 'Your page, not full yet.'
        : 'The borrowed page.'}
    “By strangers” are 100 drawings by made-up people, in any size and place. The network never learns
    from them.
  </p>
  <div class="sheet">
    {#each ALL as rune (rune)}
      {@const own = notebook.of(rune)}
      {@const borrowed = notebook.borrowed.filter(([, r]) => r === rune).map(([d]) => d)}
      {#each Array.from({ length: EACH }, (_, i) => i) as i (i)}
        {@const drawing = notebook.drawn.length ? own[i] : borrowed[i]}
        <span class:is-empty={!drawing}>
          {#if drawing}<Glyph {drawing} label="{RUNES[rune]}, drawing {i + 1}" />{/if}
        </span>
      {/each}
    {/each}
  </div>
  {#if notebook.extra.length}
    <p class="note">And {notebook.extra.length} from the game.</p>
  {/if}
  {#if reader}<Neurons net={reader} />{/if}
{/if}

<style>
  .game {
    position: relative;
    margin: calc(-1 * var(--sp-4)) calc(-1 * var(--sp-4)) 0;
    overflow: hidden;
    background: var(--surface-sunk);
    user-select: none;
    -webkit-user-select: none;
  }
  canvas {
    position: absolute;
    inset: 0;
    display: block;
    width: 100%;
    height: 100%;
  }
  .glass {
    cursor: crosshair;
    touch-action: none;
    -webkit-tap-highlight-color: transparent;
  }
  .glass.is-off {
    cursor: default;
    touch-action: auto;
  }
  .top {
    position: absolute;
    top: var(--sp-3);
    left: var(--sp-3);
    right: var(--sp-3);
    display: flex;
    justify-content: space-between;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    pointer-events: none;
  }
  .top > * {
    padding: 0.25em 0.6em;
    border-radius: var(--r-ctl);
    background: var(--surface);
  }
  .top b {
    font-weight: 600;
  }
  .invite,
  .flat {
    position: absolute;
    left: 50%;
    bottom: 3%;
    translate: -50% 0;
    width: max-content;
    max-width: 92%;
    padding: 0.3em 0.8em;
    border-radius: var(--r-ctl);
    background: var(--surface);
    font-size: var(--fs-1);
    text-align: center;
    pointer-events: none;
  }
  .cast {
    position: absolute;
    left: 50%;
    bottom: 3%;
    translate: -50% 0;
    min-height: 2.75rem;
    padding: 0.4em 1.6em;
    border: 2px solid var(--spell);
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text);
    font: inherit;
    font-weight: 600;
    cursor: pointer;
  }
  .cast:hover {
    background: color-mix(in oklab, var(--spell) 25%, var(--surface));
  }
  .flat {
    bottom: 45%;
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
  .cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(8.5rem, 1fr));
    gap: var(--sp-2);
    margin: var(--sp-4) 0 0;
    padding: 0;
    list-style: none;
  }
  .cards li {
    display: grid;
    grid-template-columns: 2.4rem 1fr auto;
    align-items: center;
    gap: var(--sp-1) var(--sp-2);
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
  }
  .cards .is-wanted {
    border-color: var(--text);
  }
  .glyph {
    grid-row: 1;
  }
  .name {
    grid-column: 2 / -1;
    font-size: var(--fs-0);
    line-height: 1.3;
    color: var(--text-2);
  }
  .name b {
    display: block;
    font-size: var(--fs-1);
    color: var(--text);
  }
  .bar {
    grid-column: 1 / 3;
    height: 0.5rem;
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    overflow: hidden;
  }
  .bar i {
    display: block;
    height: 100%;
    background: var(--c-prob);
    transition: width 0.25s;
  }
  .value {
    min-width: 2.6em;
    min-height: 1.6em;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    text-align: right;
    color: var(--text-2);
  }
  .note {
    margin-top: var(--sp-3);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  kbd {
    padding: 0.05em 0.45em;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    background: none;
    color: var(--text);
    font-family: var(--font-mono);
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
  .chart {
    margin-top: var(--sp-4);
  }
  .sheet {
    display: grid;
    grid-template-columns: repeat(10, 1fr);
    gap: var(--sp-1);
    margin-top: var(--sp-2);
  }
  .samples {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: var(--sp-1);
    margin-top: var(--sp-2);
  }
  .sheet span,
  .samples span {
    aspect-ratio: 1;
    padding: 2px;
    border-radius: var(--r-chip);
    background: var(--surface-raised);
    color: var(--c-token);
  }
  .sheet .is-empty {
    background: none;
    border: 1px dashed var(--line);
  }
  table {
    width: 100%;
    margin-top: var(--sp-4);
    border-collapse: collapse;
    font-size: var(--fs-0);
  }
  th,
  td {
    padding: var(--sp-2) var(--sp-2) var(--sp-2) 0;
    border-bottom: 1px solid var(--line);
    text-align: left;
    font-weight: 400;
  }
  td {
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
  }
  thead th {
    color: var(--text-2);
  }
  @media (prefers-reduced-motion: reduce) {
    .bar i {
      transition: none;
    }
  }
</style>
