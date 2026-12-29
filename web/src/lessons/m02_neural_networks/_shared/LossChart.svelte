<!--
  LossChart: loss against training step, as a small line chart.

    <LossChart
      series={[
        { label: 'this browser', values: trainer.losses, kind: 'grad', upToCurrent: true },
        { label: 'NumPy reference', values: run.curve.loss, every: 10, kind: 'neutral', dashed: true },
      ]}
      current={step}
      maxStep={1500}
    />

  `values[i]` is the loss at step `i * every`. A series with `upToCurrent` is
  drawn only up to the `current` step, so a scene can scrub through a run.
  Hovering shows a crosshair and the values at the nearest step.
-->
<script lang="ts">
  import { ElementSize, Legend, Tooltip, kindVar, niceTicks, type ColorKind } from '@kit';
  import { fmt } from '@core/format';
  import { clamp } from '@core/math';

  interface Series {
    label: string;
    /** values[i] is the loss at step i * every. */
    values: ArrayLike<number>;
    every?: number;
    kind: ColorKind;
    /** Thinner and dashed: a reference to compare against. */
    dashed?: boolean;
    /** Draw only the part up to the `current` step. */
    upToCurrent?: boolean;
  }

  interface Props {
    series: readonly Series[];
    /** The step the scene is at: a marker is drawn there. */
    current?: number;
    /** Right end of the x axis. */
    maxStep: number;
    height?: number;
    yLabel?: string;
    /** The y axis reaches at least this high, so a flat run does not look dramatic. */
    yFloor?: number;
    label?: string;
  }

  let {
    series,
    current,
    maxStep,
    height = 140,
    yLabel = 'loss',
    yFloor = 0.8,
    label = 'Loss over the training steps',
  }: Props = $props();

  const box = new ElementSize(480, 150);
  const M = { top: 20, right: 14, bottom: 34, left: 38 };
  const MAX_POINTS = 240;

  const width = $derived(Math.max(160, box.width));
  const innerW = $derived(width - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  /** How many values of a series are visible at the current step. */
  function visibleCount(s: Series): number {
    const every = s.every ?? 1;
    if (!s.upToCurrent || current === undefined) return s.values.length;
    return Math.min(s.values.length, Math.floor(current / every) + 1);
  }

  const yMax = $derived.by(() => {
    let top = yFloor;
    for (const s of series) {
      const n = visibleCount(s);
      for (let i = 0; i < n; i++) if (s.values[i] > top) top = s.values[i];
    }
    return Math.min(top, 20) * 1.05;
  });

  const sx = $derived((step: number) => M.left + (clamp(step, 0, maxStep) / maxStep) * innerW);
  const sy = $derived((loss: number) => M.top + (1 - clamp(loss, 0, yMax) / yMax) * innerH);

  const paths = $derived(
    series.map((s) => {
      const every = s.every ?? 1;
      const n = visibleCount(s);
      // Thin out long runs: the eye cannot tell 4,000 points from 240.
      const stride = Math.max(1, Math.ceil(n / MAX_POINTS));
      let d = '';
      for (let i = 0; i < n; i += stride) {
        d += `${d ? 'L' : 'M'}${sx(i * every).toFixed(1)},${sy(s.values[i]).toFixed(1)}`;
      }
      if (n > 0 && (n - 1) % stride !== 0) {
        d += `L${sx((n - 1) * every).toFixed(1)},${sy(s.values[n - 1]).toFixed(1)}`;
      }
      return d;
    }),
  );

  const xTicks = $derived(niceTicks(0, maxStep, width < 360 ? 3 : 5));
  const yTicks = $derived(niceTicks(0, yMax / 1.05, 3));

  // ---- hover: crosshair and the values at the nearest step ----
  let hoverStep = $state<number | null>(null);

  function valueAt(s: Series, step: number): number | null {
    const every = s.every ?? 1;
    const i = Math.round(step / every);
    return i >= 0 && i < visibleCount(s) ? s.values[i] : null;
  }

  const hover = $derived.by(() => {
    if (hoverStep === null) return null;
    const rows = series
      .map((s) => ({ label: s.label, kind: s.kind, value: valueAt(s, hoverStep!) }))
      .filter((r): r is { label: string; kind: ColorKind; value: number } => r.value !== null);
    if (rows.length === 0) return null;
    return { step: hoverStep, rows, x: sx(hoverStep), y: sy(rows[0].value) };
  });

  function onpointermove(event: PointerEvent) {
    const rect = (event.currentTarget as Element).getBoundingClientRect();
    const frac = clamp((event.clientX - rect.left - M.left) / innerW, 0, 1);
    hoverStep = Math.round(frac * maxStep);
  }

  const marker = $derived.by(() => {
    if (current === undefined) return null;
    const live = series.find((s) => s.upToCurrent);
    const value = live ? valueAt(live, current) : null;
    return { x: sx(current), y: value === null ? null : sy(value) };
  });
</script>

<div class="chart">
  {#if series.length > 1}
    <Legend
      items={series.map((s) => ({
        kind: s.kind,
        label: s.label,
        mark: s.dashed ? ('dash' as const) : ('line' as const),
      }))}
    />
  {/if}
  <div class="plot" use:box.observe>
    <!-- svelte-ignore a11y_no_static_element_interactions -->
    <svg
      {width}
      {height}
      role="img"
      aria-label={label}
      {onpointermove}
      onpointerleave={() => (hoverStep = null)}
    >
      {#each yTicks as t (t)}
        <line class="grid" x1={M.left} x2={width - M.right} y1={sy(t)} y2={sy(t)} />
        <text class="tick" x={M.left - 6} y={sy(t) + 4} text-anchor="end">
          {fmt(t, t < 1 ? 1 : 0)}
        </text>
      {/each}
      {#each xTicks as t (t)}
        <text class="tick" x={sx(t)} y={sy(0) + 14} text-anchor={t >= maxStep ? 'end' : 'middle'}>
          {t}
        </text>
      {/each}
      <line class="axis" x1={M.left} x2={width - M.right} y1={sy(0)} y2={sy(0)} />
      <text class="axis-name" x={2} y={10}>{yLabel}</text>
      <text class="axis-name" x={width - M.right} y={height - 4} text-anchor="end">step</text>

      {#each series as s, i (s.label)}
        <path class="line" class:is-dashed={s.dashed} d={paths[i]} style:stroke={kindVar(s.kind)} />
      {/each}

      {#if marker}
        <line class="now" x1={marker.x} x2={marker.x} y1={M.top} y2={sy(0)} />
        {#if marker.y !== null}
          <circle class="now-dot" cx={marker.x} cy={marker.y} r="4" />
        {/if}
      {/if}

      {#if hover}
        <line class="cross" x1={hover.x} x2={hover.x} y1={M.top} y2={sy(0)} />
        {#each hover.rows as row (row.label)}
          <circle class="hover-dot" cx={hover.x} cy={sy(row.value)} r="3.5" />
        {/each}
      {/if}
    </svg>
    <Tooltip x={hover?.x ?? 0} y={hover?.y ?? 0} visible={hover !== null} bound={width}>
      {#if hover}
        <div class="tip-step">step {hover.step}</div>
        {#each hover.rows as row (row.label)}
          <div class="tip-row">
            <span class="swatch" style:background={kindVar(row.kind)}></span>
            {series.length > 1 ? row.label : yLabel}
            <b>{fmt(row.value, 3)}</b>
          </div>
        {/each}
      {/if}
    </Tooltip>
  </div>
</div>

<style>
  .chart {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    min-width: 0;
  }
  .plot {
    position: relative;
    min-width: 0;
  }
  /* The page's prose spacing for list items must not reach the legend. */
  .chart :global(li) {
    margin: 0;
  }
  svg {
    display: block;
    font-family: var(--font-mono);
    touch-action: pan-y;
  }
  .grid {
    stroke: var(--grid);
  }
  .axis {
    stroke: var(--grid-strong);
  }
  .tick,
  .axis-name {
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .axis-name {
    fill: var(--text-2);
  }
  .line {
    fill: none;
    stroke-width: 2;
    stroke-linejoin: round;
    stroke-linecap: round;
  }
  .line.is-dashed {
    stroke-width: 1.5;
    stroke-dasharray: 2 5;
  }
  .now {
    stroke: var(--text-3);
    stroke-width: 1;
    stroke-dasharray: 3 3;
  }
  .now-dot {
    fill: var(--c-grad);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .cross {
    stroke: var(--text-2);
    stroke-width: 1;
  }
  .hover-dot {
    fill: var(--text);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .tip-step {
    color: var(--text-2);
  }
  .tip-row {
    display: flex;
    align-items: center;
    gap: 0.5em;
  }
  .tip-row b {
    margin-left: auto;
    padding-left: 0.8em;
    font-weight: 600;
  }
  .swatch {
    width: 0.55rem;
    height: 0.55rem;
    border-radius: 2px;
  }
</style>
