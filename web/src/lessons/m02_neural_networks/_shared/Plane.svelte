<!--
  Plane: the two-input plane of the neural-network lessons. A colored field in
  the back (what a neuron or a network outputs at every point), labeled data
  points on top, and room for a lesson's own marks.

    <Plane size={box.width} domain={[-1.3, 1.3]} label="…" {field} {points} {labels}>
      {#snippet overlay(sx, sy)} <line … /> {/snippet}
    </Plane>

  Points are drawn in ink, not in a data color: a label is given, not computed.
  Class 1 is a solid dot and class 0 a hollow ring, each with a dark halo, so
  both stay readable on any field and the classes differ by shape.
-->
<script lang="ts">
  import type { Snippet } from 'svelte';
  import Field from './Field.svelte';

  interface FieldSpec {
    values: ArrayLike<number> | null;
    size: number;
    lo?: number;
    hi?: number;
    token: string;
    offset?: number;
    stride?: number;
    version?: number;
    strength?: number;
  }

  interface Props {
    /** Side of the square, in pixels. */
    size: number;
    /** Both axes run over this range. */
    domain: readonly [number, number];
    label: string;
    field?: FieldSpec;
    /** Flat (n, 2) coordinates. */
    points?: ArrayLike<number>;
    /** 0 or 1 per point. */
    labels?: ArrayLike<number>;
    /** Index of the highlighted point. */
    selected?: number | null;
    onselect?: (index: number) => void;
    /** Axis ticks, in data units. */
    ticks?: readonly number[];
    /** Radius of a data point, in pixels. */
    radius?: number;
    /** True when the overlay holds something to focus, such as a handle: the drawing is then a group. */
    interactive?: boolean;
    /** Names of the horizontal and vertical axes. Pass '' to leave one out. */
    xName?: string;
    yName?: string;
    /** Extra SVG under the points, given the two scale functions. */
    overlay?: Snippet<[(x: number) => number, (y: number) => number]>;
    /** Extra SVG above the points. */
    marks?: Snippet<[(x: number) => number, (y: number) => number]>;
  }

  let {
    size,
    domain,
    label,
    field,
    points,
    labels,
    selected = null,
    onselect,
    ticks = [],
    radius = 4,
    interactive = false,
    xName = 'x1',
    yName = 'x2',
    overlay,
    marks,
  }: Props = $props();

  const span = $derived(domain[1] - domain[0]);
  const sx = $derived((x: number) => ((x - domain[0]) / span) * size);
  const sy = $derived((y: number) => size - ((y - domain[0]) / span) * size);
  const count = $derived(labels?.length ?? 0);
  /** On a small plane the top tick sits right under the corner: the name moves beside it. */
  const yNameX = $derived(size < 380 ? 26 : 2);
  /** Width of the plate behind a label of mono text at the tick size. */
  const plate = (text: string) => text.length * 7 + 6;
</script>

<div class="plane" style:width={`${size}px`} style:height={`${size}px`}>
  {#if field}
    <div class="field"><Field {...field} /></div>
  {/if}
  <svg
    width={size}
    height={size}
    viewBox={`0 0 ${size} ${size}`}
    role={interactive ? 'group' : 'img'}
    aria-label={label}
  >
    {#each ticks as t (t)}
      <line class="tick" x1={sx(t)} x2={sx(t)} y1={0} y2={size} class:is-zero={t === 0} />
      <line class="tick" x1={0} x2={size} y1={sy(t)} y2={sy(t)} class:is-zero={t === 0} />
    {/each}

    {#if overlay}{@render overlay(sx, sy)}{/if}

    {#if points && labels}
      {#each { length: count } as _, i (i)}
        {@const cx = sx(points[i * 2])}
        {@const cy = sy(points[i * 2 + 1])}
        {#if onselect}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <circle class="hit" {cx} {cy} r={radius + 8} onclick={() => onselect(i)} />
        {/if}
        {#if i === selected}
          <circle class="halo-back" {cx} {cy} r={radius + 6} />
          <circle class="halo" {cx} {cy} r={radius + 6} />
        {/if}
        <circle class="halo-under" {cx} {cy} r={radius + 2} />
        <circle class="point" class:is-one={labels[i] === 1} {cx} {cy} r={radius} />
      {/each}
    {/if}

    {#if marks}{@render marks(sx, sy)}{/if}

    <!-- Tick and axis labels go last, on plates, so no point or field hides them. -->
    <g class="labels" aria-hidden="true">
      {#each ticks as t (t)}
        {@const w = plate(String(t))}
        <rect class="tick-plate" x={sx(t) + 2} y={size - 16} width={w} height={14} rx="2" />
        <text class="tick-label" x={sx(t) + 5} y={size - 5}>{t}</text>
        <!-- The 0 on the horizontal axis serves both: a second one would sit on the data. -->
        {#if t !== 0}
          <rect class="tick-plate" x={2} y={sy(t) - 16} width={w} height={14} rx="2" />
          <text class="tick-label" x={5} y={sy(t) - 5}>{t}</text>
        {/if}
      {/each}
      {#if xName}
        {@const w = plate(xName)}
        <!-- One row above the tick labels, so the name never reads as part of a number. -->
        <rect class="tick-plate" x={size - w - 2} y={size - 34} width={w} height={14} rx="2" />
        <text class="axis-name" x={size - w + 1} y={size - 23}>{xName}</text>
      {/if}
      {#if yName}
        <rect class="tick-plate" x={yNameX} y={2} width={plate(yName)} height={14} rx="2" />
        <text class="axis-name" x={yNameX + 3} y={13}>{yName}</text>
      {/if}
    </g>
  </svg>
</div>

<style>
  .plane {
    position: relative;
    border-radius: var(--r-chip);
    outline: 1px solid var(--line);
    overflow: hidden;
    touch-action: none;
  }
  .field {
    position: absolute;
    inset: 0;
  }
  svg {
    position: absolute;
    inset: 0;
    display: block;
  }
  .tick {
    stroke: var(--grid);
    stroke-width: 1;
  }
  .tick.is-zero {
    stroke: var(--grid-strong);
  }
  .labels {
    pointer-events: none;
  }
  .tick-plate {
    fill: var(--surface);
    opacity: 0.85;
  }
  .tick-label,
  .axis-name {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-2);
  }
  .axis-name {
    fill: var(--text);
  }
  .halo-under {
    fill: var(--surface);
    pointer-events: none;
  }
  .point {
    fill: var(--surface);
    stroke: var(--text);
    stroke-width: 2;
    pointer-events: none;
  }
  .point.is-one {
    fill: var(--text);
  }
  .halo-back {
    fill: none;
    stroke: var(--surface);
    stroke-width: 4;
    pointer-events: none;
  }
  .halo {
    fill: none;
    stroke: var(--text);
    stroke-width: 1.5;
    stroke-dasharray: 3 3;
    pointer-events: none;
  }
  .hit {
    fill: transparent;
    cursor: pointer;
  }
</style>
