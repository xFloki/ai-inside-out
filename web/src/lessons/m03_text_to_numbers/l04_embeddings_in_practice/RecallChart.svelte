<!--
  RecallChart: recall@10 against bytes per vector (log scale). One line per precision or per
  model, told apart by dash pattern because they run close together; the selected line is in
  the vector color. Every dot is a measured setting and can be clicked.
-->
<script module lang="ts">
  import type { Setting } from './data';

  export interface RecallLine {
    id: string;
    name: string;
    selected: boolean;
    /** Sorted by bytes. */
    settings: Setting[];
  }
</script>

<script lang="ts">
  import { scaleLinear, scaleLog } from 'd3-scale';
  import { fmt } from '@core/format';

  interface Props {
    lines: RecallLine[];
    /** The setting the reader has chosen. */
    current: Setting;
    label: string;
    onpick: (lineId: string, setting: Setting) => void;
  }
  let { lines, current, label, onpick }: Props = $props();

  const HEIGHT = 330;
  const M = { top: 14, right: 14, bottom: 40, left: 40 };
  const DASHES = ['', '7 4', '1.5 4', '10 4 2 4'];
  const Y_TICKS = [0, 0.2, 0.4, 0.6, 0.8, 1];
  const X_TICKS = [2, 8, 32, 128, 512, 2048];

  let width = $state(560);
  const x = $derived(scaleLog([1.7, 3600], [M.left, Math.max(M.left + 80, width - M.right)]));
  const y = scaleLinear([0, 1], [HEIGHT - M.bottom, M.top]);

  const styled = $derived(lines.map((line, i) => ({ ...line, dash: DASHES[i % DASHES.length] })));
  // The selected line is drawn last, on top of the others.
  const ordered = $derived([...styled].sort((a, b) => Number(a.selected) - Number(b.selected)));
  const path = (settings: Setting[]) =>
    settings.map((s, i) => `${i ? 'L' : 'M'}${x(s.bytes)},${y(s.recall_at_10)}`).join('');
</script>

<ul class="key">
  {#each styled as line (line.id)}
    <li class:is-on={line.selected}>
      <svg width="28" height="8" aria-hidden="true">
        <line x1="1" x2="27" y1="4" y2="4" stroke-dasharray={line.dash} />
      </svg>
      {line.name}
    </li>
  {/each}
</ul>

<div class="frame" bind:clientWidth={width}>
  <svg {width} height={HEIGHT} role="img" aria-label={label}>
    {#each Y_TICKS as tick (tick)}
      <line class="grid" x1={M.left} x2={width - M.right} y1={y(tick)} y2={y(tick)} />
      <text class="tick" x={M.left - 6} y={y(tick)} dy="0.32em" text-anchor="end">
        {fmt(tick, 1)}
      </text>
    {/each}
    {#each X_TICKS as tick (tick)}
      <text class="tick" x={x(tick)} y={HEIGHT - M.bottom + 16} text-anchor="middle">{tick}</text>
    {/each}
    <text class="title" x={width - M.right} y={HEIGHT - 6} text-anchor="end">
      bytes per vector (log scale) →
    </text>
    <text class="title" x={M.left + 6} y={M.top + 12}>recall@10</text>

    <line class="target" x1={M.left} x2={width - M.right} y1={y(0.9)} y2={y(0.9)} />
    <text class="title target-label" x={width - M.right} y={y(0.9)} dy="1.25em" text-anchor="end">
      0.90
    </text>
    <line class="now" x1={x(current.bytes)} x2={x(current.bytes)} y1={y(0)} y2={y(1)} />
    {#each ordered as line (line.id)}
      <g class:is-on={line.selected}>
        <path class="line" d={path(line.settings)} stroke-dasharray={line.dash} />
        {#each line.settings as s (s.dim)}
          <!-- The controls below offer the same choices to the keyboard. -->
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <g class="point" onclick={() => onpick(line.id, s)}>
            <title>
              {line.name}, {s.dim} dimensions: {s.bytes} bytes, recall {fmt(s.recall_at_10, 3)}
            </title>
            <circle class="hit" cx={x(s.bytes)} cy={y(s.recall_at_10)} r="9" />
            <circle
              class="dot"
              class:is-below={s.recall_at_10 < 0.9}
              cx={x(s.bytes)}
              cy={y(s.recall_at_10)}
              r="4"
            />
          </g>
        {/each}
      </g>
    {/each}
    <circle class="chosen" cx={x(current.bytes)} cy={y(current.recall_at_10)} r="8" />
  </svg>
</div>

<style>
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: 0 0 var(--sp-2);
    padding: 0;
    list-style: none;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin: 0;
  }
  .key li.is-on {
    color: var(--text);
    font-weight: 600;
  }
  .key line,
  .line {
    fill: none;
    stroke: var(--text-3);
    stroke-width: 1.75;
  }
  .is-on line,
  .is-on .line {
    stroke: var(--c-vector);
    stroke-width: 2.5;
  }
  .frame {
    min-width: 0;
    overflow: hidden;
  }
  .frame svg {
    display: block;
  }
  .grid {
    stroke: var(--grid);
  }
  .target {
    stroke: var(--text-3);
    stroke-dasharray: 2 3;
  }
  .now {
    stroke: var(--grid-strong);
    stroke-dasharray: 3 3;
  }
  .tick,
  .title {
    font-family: var(--font-mono);
    font-size: 0.7rem;
    fill: var(--text-3);
  }
  .title {
    fill: var(--text-2);
  }
  .point {
    cursor: pointer;
  }
  .hit {
    fill: transparent;
  }
  .dot {
    stroke: var(--surface);
    stroke-width: 1.5;
    fill: var(--text-3);
  }
  .is-on .dot {
    fill: var(--c-vector);
  }
  .dot.is-below {
    fill: var(--surface);
    stroke: var(--text-3);
  }
  .is-on .dot.is-below {
    fill: var(--surface);
    stroke: var(--c-vector);
  }
  .target-label {
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
  }
  .point:hover .dot {
    fill: var(--text);
  }
  .chosen {
    fill: none;
    stroke: var(--text);
    stroke-width: 2;
    pointer-events: none;
  }
</style>
