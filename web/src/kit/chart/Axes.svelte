<!--
  Axes: the shared axes of every cartesian view. Recessive grid lines, one
  baseline, tick labels and axis titles, laid out in real pixels. It renders an
  SVG group, so it must sit inside an <svg>.

    <svg width={box.width} height={H}>
      <Axes x={xScale} y={yScale} width={box.width} height={H} {margin}
            xLabel="epoch" yLabel="loss" />
      ...marks...
    </svg>

  `x` and `y` are d3 scales whose ranges already are pixels inside the SVG.
  The helpers exported from the module script keep every view consistent:

    import Axes, { axisMargin, pickTicks, tickFormatter, tickCount } from './chart/Axes.svelte';

    const yTicks = pickTicks(yScale, tickCount(plotHeight, 'y'));
    const margin = axisMargin({ yTickLabels: yTicks.map(tickFormatter(yTicks)), xLabel, yLabel });

  Ticks thin out by themselves when the plot is narrow: fewer are asked for,
  and x labels that would touch are dropped.
-->
<svelte:options namespace="svg" />

<script module lang="ts">
  import { fmt, fmtCount } from '@core/format';
  import { clamp } from '@core/math';

  /** What Axes needs from a scale. `scaleLinear` and `scaleLog` from d3-scale both fit. */
  export interface AxisScale {
    (value: number): number;
    domain(): number[];
    range(): number[];
    ticks(count?: number): number[];
  }

  /** Space around the plot box, in pixels. */
  export interface Margin {
    top: number;
    right: number;
    bottom: number;
    left: number;
  }

  /** Tick labels are `--fs-00` mono: 12px tall, each character 0.6em wide. */
  export const AXIS_FONT_PX = 12;
  const MONO_ADVANCE = 0.6;
  /** Gap between the plot box and its tick labels. */
  const LABEL_GAP = 8;

  /** Width in pixels of a string set in the instrument's mono face. */
  export function monoWidth(text: string, fontPx = AXIS_FONT_PX): number {
    return text.length * fontPx * MONO_ADVANCE;
  }

  export function isLogScale(scale: AxisScale): boolean {
    return typeof (scale as unknown as { base?: unknown }).base === 'function';
  }

  /** How many ticks an axis of this length can carry: fewer when it is short. */
  export function tickCount(lengthPx: number, axis: 'x' | 'y'): number {
    return axis === 'x'
      ? clamp(Math.floor(lengthPx / 76), 2, 10)
      : clamp(Math.floor(lengthPx / 44), 2, 8);
  }

  /** Log ticks at 1-2-5·10ⁿ when there is room, else 1-3·10ⁿ, else whole decades; never the full 1…9 ladder. */
  function logTicks(lo: number, hi: number, count: number): number[] {
    if (!(lo > 0) || !(hi > 0) || !Number.isFinite(lo) || !Number.isFinite(hi)) return [];
    const e0 = Math.floor(Math.log10(lo)) - 1;
    const e1 = Math.ceil(Math.log10(hi)) + 1;
    const make = (mults: readonly number[], every = 1): number[] => {
      const out: number[] = [];
      for (let e = e0; e <= e1; e++) {
        if (every > 1 && ((e % every) + every) % every !== 0) continue;
        for (const m of mults) {
          const v = Number((m * Math.pow(10, e)).toPrecision(12));
          if (v >= lo * (1 - 1e-9) && v <= hi * (1 + 1e-9)) out.push(v);
        }
      }
      return out;
    };
    // Log ticks crowd towards the top of each decade, so a few more than `count` still read well.
    const cap = Math.max(3, Math.round(count * 1.5));
    for (const mults of [
      [1, 2, 5],
      [1, 3],
    ]) {
      const ticks = make(mults);
      if (ticks.length <= cap) return ticks;
    }
    for (let every = 1; every <= 12; every++) {
      const decades = make([1], every);
      if (decades.length <= cap) return decades;
    }
    return [lo, hi];
  }

  /** Round tick values for a scale: about `count` of them, fewer on a log scale if needed. */
  export function pickTicks(scale: AxisScale, count: number): number[] {
    const [d0, d1] = scale.domain();
    if (!isLogScale(scale)) return scale.ticks(count);
    const ticks = logTicks(Math.min(d0, d1), Math.max(d0, d1), count);
    // A domain narrower than one 1-2-5 step: fall back to d3's own ticks.
    return ticks.length >= 2 ? ticks : scale.ticks(count);
  }

  function decimals(v: number): number {
    for (let d = 0; d <= 8; d++) {
      if (Math.abs(v - Number(v.toFixed(d))) <= 1e-9 * Math.max(1, Math.abs(v))) return d;
    }
    return 8;
  }

  /**
   * A formatter that prints these ticks as short as they can be: the same
   * number of decimals for all of them (`uniform`, right for linear axes) or the
   * fewest for each (right for log axes), "1,000" up to 9,999 and "10K" above.
   */
  export function tickFormatter(ticks: readonly number[], uniform = true): (v: number) => string {
    let maxAbs = 0;
    let digits = 0;
    for (const t of ticks) {
      if (!Number.isFinite(t)) continue;
      maxAbs = Math.max(maxAbs, Math.abs(t));
      digits = Math.max(digits, decimals(t));
    }
    const one = (v: number, d: number): string => {
      if (!Number.isFinite(v)) return fmt(v);
      const abs = Math.abs(v);
      if (abs !== 0 && abs < 1e-4) return v.toExponential(0).replaceAll('-', '−');
      if (d === 0 && abs >= 1000) return Math.round(v).toLocaleString('en-US').replace('-', '−');
      return fmt(v, d);
    };
    // One style per axis: once it reaches 10K, every tick is compact (0 / 2K / 4K … 10K).
    if (maxAbs >= 10000)
      return (v) => (Number.isFinite(v) ? fmtCount(v).replace('-', '−') : fmt(v));
    return (v) => one(v, uniform ? digits : decimals(v));
  }

  /**
   * Margins that fit the tick labels and titles Axes will draw.
   * Pass the formatted y tick labels so the left margin is exactly as wide as they are.
   */
  export function axisMargin(options: {
    /** Formatted y tick labels. */
    yTickLabels?: readonly string[];
    xLabel?: string;
    yLabel?: string;
    /** False when Axes draws the grid only (no tick labels, no titles). */
    labels?: boolean;
    /** Extra room on the right, e.g. for direct labels at line ends. */
    right?: number;
  }): Margin {
    const { yTickLabels = [], xLabel, yLabel, labels = true, right = 0 } = options;
    if (!labels) return { top: 0, right: 0, bottom: 0, left: 0 };
    let widest = 0;
    for (const text of yTickLabels) widest = Math.max(widest, monoWidth(text));
    return {
      top: yLabel ? 26 : 10,
      right: 14 + right,
      bottom: LABEL_GAP + AXIS_FONT_PX + 6 + (xLabel ? 18 : 0),
      left: Math.ceil(Math.max(widest, 12) + LABEL_GAP + 2),
    };
  }
</script>

<script lang="ts">
  interface Props {
    /** Horizontal scale: data → pixels inside the SVG. */
    x: AxisScale;
    /** Vertical scale: data → pixels inside the SVG (its range runs bottom to top). */
    y: AxisScale;
    /** Width of the whole SVG, in pixels. */
    width: number;
    /** Height of the whole SVG, in pixels. */
    height: number;
    /** Space around the plot box; use `axisMargin` to get one that fits the labels. */
    margin: Margin;
    /** Tick values on x. Default: round values, fewer when the plot is narrow. */
    xTicks?: readonly number[];
    /** Tick values on y. Default: round values, fewer when the plot is short. */
    yTicks?: readonly number[];
    /** How x tick values are printed. */
    xFormat?: (value: number) => string;
    /** How y tick values are printed. */
    yFormat?: (value: number) => string;
    /** Title of the x axis, centerd under it. */
    xLabel?: string;
    /** Title of the y axis, set above its top-left corner (never rotated). */
    yLabel?: string;
    /** Which grid lines to draw: across from the y ticks, up from the x ticks, both, or none. */
    grid?: 'y' | 'x' | 'both' | 'none';
    /** The stronger axis line: under the plot ("x"), under and left of it ("both"), or none. */
    baseline?: 'x' | 'both' | 'none';
    /** False draws the grid alone: no tick labels and no titles (embedding maps). */
    labels?: boolean;
  }

  let {
    x,
    y,
    width,
    height,
    margin,
    xTicks,
    yTicks,
    xFormat,
    yFormat,
    xLabel,
    yLabel,
    grid = 'y',
    baseline = 'x',
    labels = true,
  }: Props = $props();

  const left = $derived(margin.left);
  const right = $derived(Math.max(margin.left, width - margin.right));
  const top = $derived(margin.top);
  const bottom = $derived(Math.max(margin.top, height - margin.bottom));

  /** Half-pixel centers keep 1px lines sharp. */
  const snap = (v: number) => Math.round(v - 0.5) + 0.5;

  const xf = $derived.by(() => {
    if (xFormat) return xFormat;
    const ticks = xTicks ?? pickTicks(x, tickCount(right - left, 'x'));
    return tickFormatter(ticks, !isLogScale(x));
  });
  const yf = $derived.by(() => {
    if (yFormat) return yFormat;
    const ticks = yTicks ?? pickTicks(y, tickCount(bottom - top, 'y'));
    return tickFormatter(ticks, !isLogScale(y));
  });

  /** x ticks inside the plot box, thinned until no two labels touch. */
  const xt = $derived.by(() => {
    const ticks = xTicks ?? pickTicks(x, tickCount(right - left, 'x'));
    const all = ticks
      .map((v) => {
        const p = x(v);
        const text = labels ? xf(v) : '';
        const w = monoWidth(text);
        // Labels at the ends slide inwards instead of leaving the SVG.
        return { v, p, text, w, c: clamp(p, w / 2, Math.max(w / 2, width - w / 2)) };
      })
      .filter((t) => Number.isFinite(t.p) && t.p >= left - 0.5 && t.p <= right + 0.5)
      .sort((a, b) => a.p - b.p);
    if (!labels) return all;
    const touches = (stride: number) => {
      for (let i = 0; i + stride < all.length; i += stride) {
        const a = all[i];
        const b = all[i + stride];
        if (a.c + a.w / 2 + 10 > b.c - b.w / 2) return true;
      }
      return false;
    };
    let stride = 1;
    while (stride < all.length && touches(stride)) stride++;
    return all.filter((_, i) => i % stride === 0);
  });

  /** y ticks inside the plot box, thinned when they sit closer than a line of text. */
  const yt = $derived.by(() => {
    const ticks = yTicks ?? pickTicks(y, tickCount(bottom - top, 'y'));
    const all = ticks
      .map((v) => ({ v, p: y(v), text: labels ? yf(v) : '' }))
      .filter((t) => Number.isFinite(t.p) && t.p >= top - 0.5 && t.p <= bottom + 0.5)
      .sort((a, b) => a.p - b.p);
    let stride = 1;
    while (
      labels &&
      stride < all.length &&
      all.some((t, i) => i + stride < all.length && all[i + stride].p - t.p < AXIS_FONT_PX + 3)
    ) {
      stride++;
    }
    return all.filter((_, i) => (all.length - 1 - i) % stride === 0);
  });

  /** Where a value's zero line is, when zero lies strictly inside a linear domain. */
  function zeroInside(scale: AxisScale): number | null {
    if (isLogScale(scale)) return null;
    const [a, b] = scale.domain();
    if (!(Math.min(a, b) < 0 && Math.max(a, b) > 0)) return null;
    return scale(0);
  }
  const baseY = $derived(snap(zeroInside(y) ?? bottom));
  const baseX = $derived(snap(zeroInside(x) ?? left));

  const gridY = $derived(grid === 'y' || grid === 'both');
  const gridX = $derived(grid === 'x' || grid === 'both');
</script>

<g class="axes" aria-hidden="true">
  {#if gridY}
    {#each yt as t (t.v)}
      {#if baseline === 'none' || Math.abs(snap(t.p) - baseY) > 0.6}
        <line class="grid" x1={left} x2={right} y1={snap(t.p)} y2={snap(t.p)} />
      {/if}
    {/each}
  {/if}
  {#if gridX}
    {#each xt as t (t.v)}
      {#if baseline !== 'both' || Math.abs(snap(t.p) - baseX) > 0.6}
        <line class="grid" x1={snap(t.p)} x2={snap(t.p)} y1={top} y2={bottom} />
      {/if}
    {/each}
  {/if}

  {#if baseline !== 'none'}
    <line class="base" x1={left} x2={right} y1={baseY} y2={baseY} />
    {#if baseline === 'both'}
      <line class="base" x1={baseX} x2={baseX} y1={top} y2={bottom} />
    {/if}
  {/if}

  {#if labels}
    {#if !gridX}
      {#each xt as t (t.v)}
        <line class="base" x1={snap(t.p)} x2={snap(t.p)} y1={bottom} y2={bottom + 4} />
      {/each}
    {/if}
    {#each xt as t (t.v)}
      <text class="tick" x={t.c} y={bottom + LABEL_GAP + AXIS_FONT_PX - 2} text-anchor="middle">
        {t.text}
      </text>
    {/each}
    {#each yt as t (t.v)}
      <text class="tick" x={left - LABEL_GAP} y={t.p} dy="0.34em" text-anchor="end">{t.text}</text>
    {/each}

    {#if yLabel}
      <text class="title" x="0" y={Math.max(AXIS_FONT_PX - 1, top - 14)} text-anchor="start">
        {yLabel}
      </text>
    {/if}
    {#if xLabel}
      <text class="title" x={(left + right) / 2} y={height - 3} text-anchor="middle">{xLabel}</text>
    {/if}
  {/if}
</g>

<style>
  line {
    shape-rendering: crispEdges;
    stroke-width: 1;
  }
  .grid {
    stroke: var(--grid);
  }
  .base {
    stroke: var(--grid-strong);
  }
  text {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
  }
  .tick {
    fill: var(--text-3);
  }
  .title {
    fill: var(--text-2);
  }
</style>
