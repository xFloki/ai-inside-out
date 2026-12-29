<!--
  OptimizerRace: SGD, momentum and Adam start from the same point on the same
  loss surface. Trails on a contour map, loss against step beside it. The
  optimizers run in the browser (optimizers.ts), so the start and the learning
  rates can be dragged.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Slider,
    Toggle,
    Readout,
    Legend,
    LineChart,
    Timeline,
    ElementSize,
    kindVar,
    niceTicks,
    type ColorKind,
  } from '@kit';
  import { loadData } from '@core/data';
  import { clamp } from '@core/math';
  import { fmt, fmtAuto } from '@core/format';
  import PixelMap from './PixelMap.svelte';
  import {
    LESSON,
    contourBands,
    lossAlong,
    lossGrid,
    makeBatches,
    makeSurface,
    race,
    stepsToReach,
    type OptimizerName,
    type SurfaceData,
    type SurfaceName,
  } from './optimizers';

  type Choice = 'ravine' | 'saddle' | 'banana' | 'regression';

  // All three trails are the same kind of thing, a pair of parameters on the move, so they share
  // the parameter color: plain SGD is the gray baseline, and a dashed stroke with a hollow dot tells Adam from momentum.
  // `dx`, `dy` place each name beside its dot without covering the other two.
  const RACERS: {
    name: OptimizerName;
    label: string;
    kind: ColorKind;
    dashed: boolean;
    dx: number;
    dy: number;
  }[] = [
    { name: 'sgd', label: 'SGD', kind: 'neutral', dashed: false, dx: -10, dy: -10 },
    { name: 'momentum', label: 'momentum', kind: 'param', dashed: false, dx: 10, dy: -10 },
    { name: 'adam', label: 'Adam', kind: 'param', dashed: true, dx: 10, dy: 18 },
  ];
  const STEPS = 150;
  const COLS = 192;
  const ROWS = 144;
  const N_POINTS = 64;
  const tl = new Timeline({ duration: 10, steps: STEPS + 1 });
  const box = new ElementSize(560, 420);

  let data = $state.raw<SurfaceData | null>(null);
  let failed = $state('');

  let choice = $state<Choice>('ravine');
  let standardize = $state(false);
  let lr = $state(0.015);
  let lrAdam = $state(0.1);
  let decay = $state(false);
  let batchExp = $state(6); // batch size 2^6 = 64: every point, the exact gradient
  let start = $state<[number, number] | null>(null);

  onMount(() => {
    loadData<SurfaceData>(LESSON, 'surfaces')
      .then((d) => (data = d))
      .catch((error: Error) => (failed = error.message));
  });

  const name = $derived<SurfaceName>(
    choice === 'regression' && standardize ? 'regression_standardized' : choice,
  );
  const info = $derived(data ? data.surfaces[name] : null);
  const surface = $derived(data ? makeSurface(name, data) : null);
  const batchSize = $derived(2 ** batchExp);
  const batches = $derived(
    choice === 'regression' && batchSize < N_POINTS
      ? makeBatches(N_POINTS, batchSize, STEPS)
      : undefined,
  );
  const origin = $derived<[number, number]>(start ?? info?.start ?? [0, 0]);

  const runs = $derived.by(() => {
    if (!surface || !info) return [];
    return RACERS.map((racer) => {
      const path = race(surface, {
        optimizer: racer.name,
        lr: racer.name === 'adam' ? lrAdam : lr,
        start: origin,
        steps: STEPS,
        decay,
        batches,
      });
      const losses = lossAlong(surface, path);
      return { ...racer, path, losses, reached: stepsToReach(losses, info.min_loss) };
    });
  });

  const bands = $derived(
    surface && info
      ? contourBands(lossGrid(surface, info.domain, COLS, ROWS), info.min_loss)
      : new Float32Array(COLS * ROWS),
  );

  // Everything drawn is a function of the timeline's step.
  const step = $derived(Math.min(STEPS, tl.step));

  // ── Map geometry, in real pixels ──
  const W = $derived(box.width);
  const H = $derived((box.width * ROWS) / COLS);
  const sx = (x: number) =>
    info ? ((x - info.domain[0][0]) / (info.domain[0][1] - info.domain[0][0])) * W : 0;
  const sy = (y: number) =>
    info ? ((info.domain[1][1] - y) / (info.domain[1][1] - info.domain[1][0])) * H : 0;

  /** The trail up to the current step, cut where it leaves the picture for good. */
  function trail(path: Float64Array, upTo: number): string {
    let d = '';
    for (let t = 0; t <= upTo; t++) {
      const x = sx(path[2 * t]);
      const y = sy(path[2 * t + 1]);
      if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) > 4 * W || Math.abs(y) > 4 * H)
        break;
      d += `${d ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`;
    }
    return d;
  }

  function head(path: Float64Array, at: number): { x: number; y: number } | null {
    const x = sx(path[2 * at]);
    const y = sy(path[2 * at + 1]);
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    if (x < -8 || x > W + 8 || y < -8 || y > H + 8) return null;
    return { x, y };
  }

  /** Names beside the dots, kept inside the picture and pushed apart when the racers converge. */
  const names = $derived.by(() => {
    const placed = runs
      .flatMap((run) => {
        const at = head(run.path, step);
        if (!at) return [];
        const width = run.label.length * 7.4;
        const left = run.dx < 0 ? at.x - width + run.dx : at.x + run.dx;
        // A name that does not fit on its side goes to the other one.
        const x = left < 4 ? at.x + 10 : left + width > W - 4 ? at.x - 10 - width : left;
        return [{ label: run.label, x, y: clamp(at.y + run.dy, 14, H - 8), width }];
      })
      .sort((a, b) => a.y - b.y);
    for (let i = 1; i < placed.length; i++) {
      for (let j = 0; j < i; j++) {
        const [a, b] = [placed[j], placed[i]];
        const overlap = a.x < b.x + b.width && b.x < a.x + a.width;
        if (overlap && b.y - a.y < 15) b.y = a.y + 15;
      }
    }
    return placed;
  });

  // Ticks along the bottom (x) and the right edge (y), clear of the axis names in the corners.
  const xTicks = $derived(
    info
      ? niceTicks(info.domain[0][0], info.domain[0][1], 5).filter(
          (v) => sx(v) > axes.x.length * 7.4 + 40 && sx(v) < W - 40,
        )
      : [],
  );
  const yTicks = $derived(
    info
      ? niceTicks(info.domain[1][0], info.domain[1][1], 5).filter(
          (v) => sy(v) > 30 && sy(v) < H - 26,
        )
      : [],
  );

  const series = $derived(
    runs.map((run) => ({
      name: run.label,
      kind: run.kind,
      dashed: run.dashed,
      // Only the steps taken so far. Loss above the minimum; below one millionth it sits on the floor.
      points: Array.from(run.losses.subarray(0, step + 1), (loss, t): [number, number] => [
        t,
        Number.isFinite(loss) ? Math.max(1e-6, loss - (info?.min_loss ?? 0)) : NaN,
      ]),
    })),
  );

  /** Loss above the minimum, as in the chart, which ends at one millionth. */
  function above(loss: number): string {
    const value = loss - (info?.min_loss ?? 0);
    return value < 1e-6 ? '< 1e-6' : fmtAuto(value);
  }

  /** What a racer has achieved by the current step: nothing is announced before it happens. */
  function status(run: (typeof runs)[number], at: number): string {
    if (!Number.isFinite(run.losses[at]) || run.losses[at] > 1e6) return 'diverged';
    if (run.reached !== null && at >= run.reached) return `arrived at step ${run.reached}`;
    return at === STEPS ? `not there after ${STEPS} steps` : 'on its way';
  }

  // ── Moving the start ──
  let dragging = false;

  function place(event: PointerEvent) {
    if (!info) return;
    const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const [[x0, x1], [y0, y1]] = info.domain;
    const u = clamp((event.clientX - rect.left) / rect.width, 0, 1);
    const v = clamp((event.clientY - rect.top) / rect.height, 0, 1);
    start = [x0 + u * (x1 - x0), y1 - v * (y1 - y0)];
  }

  function onpointerdown(event: PointerEvent) {
    dragging = true;
    (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
    place(event);
  }

  function onpointermove(event: PointerEvent) {
    if (dragging) place(event);
  }

  function onkeydown(event: KeyboardEvent) {
    if (!info) return;
    const moves: Record<string, [number, number]> = {
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
      ArrowUp: [0, 1],
      ArrowDown: [0, -1],
    };
    const move = moves[event.key];
    if (!move) return;
    event.preventDefault();
    event.stopPropagation(); // the scene uses the arrow keys for stepping
    const [[x0, x1], [y0, y1]] = info.domain;
    start = [
      clamp(origin[0] + (move[0] * (x1 - x0)) / 40, x0, x1),
      clamp(origin[1] + (move[1] * (y1 - y0)) / 40, y0, y1),
    ];
  }

  function pick(next: Choice) {
    choice = next;
    start = null;
    const defaults = data?.surfaces[next];
    if (defaults) {
      lr = defaults.lr;
      lrAdam = defaults.lr_adaptive;
    }
    tl.reset();
  }

  function reset() {
    standardize = false;
    decay = false;
    batchExp = 6;
    pick('ravine');
  }

  const axes = $derived(
    choice === 'regression' ? { x: 'w (slope)', y: 'b (intercept)' } : { x: 'x', y: 'y' },
  );
</script>

<Piece
  id="optimizer-race"
  title="Three optimizers, one loss surface"
  data="real"
  prompt="Press play. Then, on the ravine, raise the first learning rate past 0.02 and watch what happens to SGD."
  source="lessons/m02_neural_networks/l04_training_in_practice/optimizers.py"
  onreset={reset}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else}
    <Scene timeline={tl} ready={data !== null} speeds>
      {#snippet children()}
        <div class="race">
          <div class="map-col">
            <p class="cap">
              the loss surface from above: darker is lower, + marks a minimum
              <span class="dim">· click or drag to move the start</span>
            </p>
            <div
              class="map"
              use:box.observe
              role="application"
              tabindex="0"
              aria-label="Loss surface. Click, drag or use the arrow keys to move the starting point."
              {onpointerdown}
              {onpointermove}
              onpointerup={() => (dragging = false)}
              onpointercancel={() => (dragging = false)}
              {onkeydown}
            >
              <PixelMap
                values={bands}
                rows={ROWS}
                cols={COLS}
                kind="grad"
                max={2.4}
                label="Loss surface as a contour map"
              />
              {#if info}
                <svg width={W} height={H} aria-hidden="true">
                  {#each info.minima as [mx, my] (`${mx},${my}`)}
                    <path
                      d={`M${sx(mx) - 6},${sy(my)}h12M${sx(mx)},${sy(my) - 6}v12`}
                      stroke="var(--text)"
                      stroke-width="1.5"
                    />
                  {/each}
                  {#each runs as run (run.name)}
                    <path
                      d={trail(run.path, step)}
                      fill="none"
                      stroke={kindVar(run.kind)}
                      stroke-width="2"
                      stroke-linejoin="round"
                      stroke-dasharray={run.dashed ? '6 4' : undefined}
                    />
                  {/each}
                  {#each runs as run (run.name)}
                    {@const at = head(run.path, step)}
                    {#if at}
                      <circle
                        cx={at.x}
                        cy={at.y}
                        r="5"
                        fill={run.dashed ? 'var(--surface)' : kindVar(run.kind)}
                        stroke={run.dashed ? kindVar(run.kind) : 'var(--surface)'}
                        stroke-width="2"
                      />
                    {/if}
                  {/each}
                  {#each names as item (item.label)}
                    <text x={item.x} y={item.y} class="name">{item.label}</text>
                  {/each}
                  <circle
                    cx={sx(origin[0])}
                    cy={sy(origin[1])}
                    r="7"
                    fill="none"
                    stroke="var(--text)"
                    stroke-width="2"
                  />
                  <text x="6" y={H - 6} class="axis">{axes.x} →</text>
                  <text x={W - 6} y="14" class="axis" text-anchor="end">↑ {axes.y}</text>
                  {#each xTicks as v (v)}
                    <path d={`M${sx(v)},${H}v-5`} stroke="var(--text)" />
                    <text x={sx(v)} y={H - 8} class="axis" text-anchor="middle">{fmtAuto(v)}</text>
                  {/each}
                  {#each yTicks as v (v)}
                    <path d={`M${W},${sy(v)}h-5`} stroke="var(--text)" />
                    <text x={W - 9} y={sy(v) + 4} class="axis" text-anchor="end">{fmtAuto(v)}</text>
                  {/each}
                </svg>
              {/if}
            </div>
          </div>

          <div class="chart-col">
            <p class="cap">
              loss above the minimum, at every step (log scale) · arrived: it stays under 0.01
            </p>
            <LineChart
              label="Loss above the minimum for each optimizer, by step"
              {series}
              xLabel="step"
              logY
              xDomain={[0, STEPS]}
              yDomain={[1e-6, 100]}
              height={Math.max(220, Math.min(460, H - 4))}
              yFormat={fmtAuto}
              xFormat={(v) => fmt(v, 0)}
              cursor={step}
              legend="none"
              oncursor={(x, isDragging) =>
                isDragging && x !== null && tl.seek((x / (STEPS + 1)) * tl.duration)}
            />
          </div>
        </div>
      {/snippet}
      {#snippet position()}
        <span class="position">step {step}/{STEPS}</span>
      {/snippet}
    </Scene>
  {/if}

  {#snippet readout()}
    <Readout label="step" value={`${step} of ${STEPS}`} />
    {#each runs as run (run.name)}
      <Readout
        label={run.label}
        value={Number.isFinite(run.losses[step]) && run.losses[step] < 1e6
          ? above(run.losses[step])
          : 'off the map'}
        kind={run.kind}
        hint={status(run, step)}
      />
    {/each}
    <Legend
      items={[
        ...RACERS.map((r) => ({
          kind: r.kind,
          label: r.label,
          mark: r.dashed ? ('dash' as const) : ('line' as const),
        })),
        { kind: 'grad' as const, label: 'loss' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Surface"
      value={choice}
      options={[
        { value: 'ravine', label: 'Ravine' },
        { value: 'saddle', label: 'Saddle' },
        { value: 'banana', label: 'Curved valley' },
        { value: 'regression', label: 'Line fit' },
      ]}
      onchange={pick}
    />
    <Slider
      label="Learning rate: SGD, momentum"
      bind:value={lr}
      min={0.001}
      max={1}
      log
      format={(v) => fmt(v, 3)}
      width="15rem"
    />
    <Slider
      label="Learning rate: Adam"
      bind:value={lrAdam}
      min={0.001}
      max={1}
      log
      format={(v) => fmt(v, 3)}
      kind="param"
      width="13rem"
    />
    <Toggle label="Decay the learning rate" bind:checked={decay} />
    {#if choice === 'regression'}
      <Slider
        label="Batch size"
        bind:value={batchExp}
        min={0}
        max={6}
        step={1}
        format={(v) => (v === 6 ? 'all 64 points' : `${2 ** v} of 64 points`)}
        kind="token"
        width="13rem"
      />
      <Toggle label="Standardize x" bind:checked={standardize} onchange={() => (start = null)} />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6);
    color: var(--text-2);
  }
  .race {
    display: grid;
    grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .cap {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .dim {
    color: var(--text-3);
  }
  .map {
    position: relative;
    touch-action: none;
    cursor: crosshair;
    border-radius: var(--r-chip);
    overflow: hidden;
  }
  .map:focus-visible {
    outline: var(--focus);
  }
  .map svg {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .position {
    font-size: var(--fs-0);
    color: var(--text-2);
    white-space: nowrap;
  }
  .axis,
  .name {
    font-size: var(--fs-00);
    fill: var(--text);
    stroke: var(--surface);
    stroke-width: 3px;
    paint-order: stroke;
    pointer-events: none;
  }
  @media (max-width: 46rem) {
    .race {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
