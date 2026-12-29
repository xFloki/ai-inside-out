<!--
  LineStage: the right side of "Write gradient descent yourself". It asks the learner's functions
  for numbers, draws them, and plays the path of training.
-->
<script lang="ts">
  import { onDestroy, untrack } from 'svelte';
  import { Button, Slider, prefersReducedMotion } from '@kit';
  import { fmt, fmtAuto } from '@core/format';
  import type { Bench } from './exercise';
  import type { LineStageSpec } from './line-fit';
  import Picture from './Picture.svelte';
  import { VIEWS, askFor, mapRows, numbers, readDrawing } from './view';

  let { bench }: { bench: Bench<LineStageSpec> } = $props();

  const stage = $derived(bench.step.stage);
  const points = $derived(stage.points);
  const view = $derived(VIEWS[stage.view]);

  let knobs = $state({ w: 0, b: 0 });
  let map = $state.raw<(number | null)[] | null>(null);
  let drawing = $state.raw<ReturnType<typeof readDrawing>>({
    curve: null,
    heights: null,
    loss: null,
    slope: null,
  });
  let path = $state.raw<[number, number][]>([]);
  let walked = $state(0);
  let walking = $state(false);

  let drawBusy = false;
  let drawAgain = false;
  /** Asks the learner's functions for the current knobs. While one answer is on its way, only the newest question waits. */
  async function redraw() {
    if (drawBusy) return void (drawAgain = true);
    drawBusy = true;
    try {
      const { w, b } = knobs;
      const xs = points.map((p) => p[0]);
      drawing = readDrawing(await bench.python.draw({ ask: askFor(view, xs, w, b) }));
    } catch {
      // The worker was stopped; the next run draws again.
    }
    drawBusy = false;
    if (drawAgain) {
      drawAgain = false;
      redraw();
    }
  }
  async function repaint() {
    redraw();
    if (!stage.map) return;
    const { id } = bench.step;
    const got = await bench.python
      .draw({ ask: { map: ['loss', mapRows(view)] } })
      .catch(() => null);
    if (got && id === bench.step.id) map = numbers(got.map);
  }
  function turn(next: Partial<typeof knobs>) {
    knobs = { ...knobs, ...next };
    redraw();
  }

  function walkTo(k: number) {
    walked = Math.min(path.length - 1, Math.max(0, Math.round(k)));
    const [w, b] = path[walked];
    turn({ w, b });
  }
  let timer: ReturnType<typeof setInterval> | undefined;
  function stopWalking() {
    clearInterval(timer);
    walking = false;
  }
  function walk() {
    if (prefersReducedMotion()) return walkTo(path.length - 1);
    if (walked >= path.length - 1) walkTo(0);
    walking = true;
    clearInterval(timer);
    timer = setInterval(() => {
      if (walked >= path.length - 1) stopWalking();
      else walkTo(walked + 1);
    }, 110);
  }

  /** The point the running line is about. */
  const focus = $derived.by(() => {
    const l = bench.frame?.locals;
    if (!l) return null;
    const hit = points.findIndex(([x, y]) => l.x === x && l.y === y);
    if (hit >= 0) return hit;
    return typeof l.i === 'number' && points[l.i] ? l.i : null;
  });

  // Another step: everything starts again.
  $effect(() => {
    void bench.step.id;
    untrack(() => {
      map = null;
      drawing = { curve: null, heights: null, loss: null, slope: null };
      knobs = { ...stage.knobs };
    });
  });
  // The code ran: training leaves a path, anything else leaves none.
  $effect(() => {
    const { result } = bench;
    untrack(() => {
      stopWalking();
      const visited = (result?.spied ?? []).map(([, w, b]) => [w, b]);
      const whole = [...visited, result?.watched].filter(
        (p): p is [number, number] => Array.isArray(p) && p.every((v) => typeof v === 'number'),
      );
      path = visited.length && !result?.error && whole.length > 1 ? whole : [];
      if (path.length) {
        walkTo(0);
        walk();
      }
    });
  });
  $effect(() => {
    if (bench.version > 0) untrack(repaint);
  });
  // While the code is watched, the picture follows its variables.
  $effect(() => {
    const { frame } = bench;
    if (!frame) return;
    untrack(() => {
      stopWalking();
      path = [];
      const { w, b } = frame.locals ?? {};
      if (typeof w === 'number' && typeof b === 'number' && (w !== knobs.w || b !== knobs.b))
        turn({ w, b });
    });
  });
  onDestroy(() => stopWalking());
</script>

<Picture
  {points}
  {view}
  {knobs}
  {map}
  {...drawing}
  {path}
  {walked}
  {focus}
  showMap={stage.map}
  showSquares={stage.squares}
/>
<div class="readouts">
  {#if path.length > 1}
    <Button variant="quiet" onclick={() => (walking ? stopWalking() : walk())}>
      {walking ? 'Pause' : 'Play'}
    </Button>
    <Slider
      label="Training step"
      value={walked}
      min={0}
      max={path.length - 1}
      step={1}
      format={(v) => `${v} of ${path.length - 1}`}
      oninput={(v) => {
        stopWalking();
        walkTo(v);
      }}
    />
    <p class="now">
      w {fmtAuto(knobs.w)}, b {fmtAuto(knobs.b)}{drawing.loss === null
        ? ''
        : `, loss ${fmtAuto(drawing.loss)}`}
    </p>
  {:else}
    <Slider
      label="w"
      kind="param"
      value={knobs.w}
      min={view.w[0]}
      max={view.w[1]}
      step={0.05}
      format={(v) => fmt(v, 2)}
      oninput={(w) => turn({ w })}
    />
    <Slider
      label="b"
      kind="param"
      value={knobs.b}
      min={view.b[0]}
      max={view.b[1]}
      step={0.05}
      format={(v) => fmt(v, 2)}
      oninput={(b) => turn({ b })}
    />
    {#if drawing.loss !== null}
      <p class="now">loss {fmt(drawing.loss, 2)}</p>
    {/if}
  {/if}
</div>

<style>
  .readouts {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-3) var(--sp-5);
    margin-top: var(--sp-4);
    padding-top: var(--sp-3);
    border-top: 1px solid var(--line);
  }
  .now {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
  }
</style>
