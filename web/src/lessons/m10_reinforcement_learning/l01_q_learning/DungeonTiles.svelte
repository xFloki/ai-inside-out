<!--
  DungeonTiles: the level seen from above, as SVG. Every open cell is cut into four triangles, one
  per action, tinted by the value the agent expects from that action.

    <DungeonTiles {world} q={table} size={56} agent={[1.5, 0]} trail={[0, 8, 9]}
      bind:picked marked={null} />
-->
<script lang="ts">
  import { kindMix } from '@kit';
  import { fmt } from '@core/format';
  import { ACTION_NAMES, cols, tileAt, type World } from './qlearning';

  interface Props {
    world: World;
    /** The table: one row of four values per cell. */
    q: readonly (readonly number[])[];
    /** Side of a cell in px. */
    size: number;
    /** Where the agent is, as (row, column); fractions are between two cells. */
    agent?: [number, number] | null;
    /** The cells walked through, oldest first. */
    trail?: readonly number[];
    /** The cell whose values are shown next to the level. */
    picked?: number | null;
    /** True while the agent is making a random move. */
    exploring?: boolean;
  }

  let {
    world,
    q,
    size,
    agent = null,
    trail = [],
    picked = $bindable(null),
    exploring = false,
  }: Props = $props();

  const n = $derived(cols(world));
  const rows = $derived(world.level.length);
  const cells = $derived(
    Array.from({ length: rows * n }, (_, s) => ({
      s,
      x: (s % n) * size,
      y: Math.floor(s / n) * size,
      tile: tileAt(world, s),
    })),
  );
  const NAMES: Record<string, string> = {
    '#': 'wall',
    L: 'lava',
    c: 'small chest',
    C: 'big chest',
    S: 'start',
    '.': 'floor',
  };

  /** The triangle of an action inside a cell, 1px short of its neighbors. */
  function wedge(action: number): string {
    const a = 1.5;
    const b = size - 1.5;
    const m = size / 2;
    const corners = [
      [a, a, b, a],
      [b, a, b, b],
      [b, b, a, b],
      [a, b, a, a],
    ][action];
    return `M${corners[0]},${corners[1]}L${corners[2]},${corners[3]}L${m},${m}Z`;
  }

  /** Green for reward expected, blue for a loss expected. The square root keeps small values visible. */
  function tint(value: number): string {
    if (value > 0) return kindMix('prob', Math.min(1, Math.sqrt(value / 10)) * 0.9);
    if (value < 0) return kindMix('neg', Math.min(1, Math.sqrt(-value / 5)) * 0.75);
    return 'transparent';
  }

  const bestOf = (row: readonly number[]) => {
    const top = Math.max(...row);
    return top > 0 ? row.indexOf(top) : null;
  };

  const center = (s: number) => `${((s % n) + 0.5) * size},${(Math.floor(s / n) + 0.5) * size}`;

  function onkeydown(event: KeyboardEvent) {
    const change = { ArrowUp: -n, ArrowDown: n, ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (change === undefined) return;
    const next = (picked ?? 0) + change;
    if (next >= 0 && next < rows * n) picked = next;
    event.preventDefault();
    event.stopPropagation();
  }

  const spoken = $derived(
    picked === null
      ? ''
      : ` Cell in row ${Math.floor(picked / n) + 1}, column ${(picked % n) + 1}, ${NAMES[tileAt(world, picked)]}: ${ACTION_NAMES.map((a, i) => `${a} ${fmt(q[picked!][i])}`).join(', ')}.`,
  );
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
<svg
  width={n * size}
  height={rows * size}
  role="img"
  tabindex="0"
  aria-label={`The dungeon from above. Arrow keys pick a cell.${spoken}`}
  {onkeydown}
>
  {#each cells as { s, x, y, tile } (s)}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <g transform={`translate(${x},${y})`} class="cell" onclick={() => (picked = s)}>
      <rect
        class="floor"
        class:is-wall={tile === '#'}
        x="1"
        y="1"
        width={size - 2}
        height={size - 2}
        rx="3"
      />
      {#if tile === '.' || tile === 'S'}
        {#each q[s] as value, a (a)}
          <path d={wedge(a)} fill={tint(value)} />
        {/each}
        {@const best = bestOf(q[s])}
        {#if best !== null}
          <g
            class="arrow"
            transform={`translate(${size / 2},${size / 2}) rotate(${best * 90}) scale(${size / 52})`}
          >
            <path class="halo" d="M-5,3.5L0,-4L5,3.5" />
            <path d="M-5,3.5L0,-4L5,3.5" />
          </g>
        {/if}
        {#if tile === 'S' && !(agent && Math.abs(agent[0] - y / size) < 0.9 && Math.abs(agent[1] - x / size) < 0.9)}<text
            class="tag"
            x="5"
            y={size - 6}
          >
            start
          </text>{/if}
      {:else if tile === 'L'}
        <g class="lava" transform={`scale(${size / 52})`}>
          <rect x="1" y="1" width="50" height="50" rx="3" />
          <path
            d="M8 17q4.5-5 9 0t9 0 9 0 9 0M8 27q4.5-5 9 0t9 0 9 0 9 0M8 37q4.5-5 9 0t9 0 9 0 9 0"
          />
        </g>
      {:else if tile === 'c' || tile === 'C'}
        <g
          class="chest"
          transform={`translate(${size / 2},${size / 2}) scale(${(size / 52) * (tile === 'C' ? 1.15 : 0.68)})`}
        >
          <path d="M-16,-2V-6a8 8 0 0 1 8-8H8a8 8 0 0 1 8 8V-2Z" />
          <rect x="-16" y="0" width="32" height="14" rx="2" />
          <rect class="lock" x="-3" y="-4" width="6" height="8" rx="1.5" />
        </g>
        <text class="points" x={size - 5} y={size - 5} text-anchor="end">
          +{world.rewards[tile]}
        </text>
      {/if}
      {#if picked === s}
        <rect class="picked" x="2" y="2" width={size - 4} height={size - 4} rx="3" />
      {/if}
    </g>
  {/each}

  {#if trail.length > 1}
    <polyline class="trail" points={trail.map(center).join(' ')} />
  {/if}
  {#if agent}
    <g
      class="hero"
      transform={`translate(${(agent[1] + 0.5) * size},${(agent[0] + 0.5) * size}) scale(${size / 52})`}
    >
      <path d="M-12,13V-1a12 12 0 0 1 24 0V13l-4-4-4 4-4-4-4 4-4-4Z" />
      <circle cx="-4.5" cy="-1" r="3" />
      <circle cx="4.5" cy="-1" r="3" />
      {#if exploring}<text x="14" y="-2">?</text>{/if}
    </g>
  {/if}
</svg>

<style>
  svg {
    display: block;
    user-select: none;
    border-radius: var(--r-ctl);
  }
  svg:focus-visible {
    outline: var(--focus);
    outline-offset: 3px;
  }
  .cell {
    cursor: pointer;
  }
  .floor {
    fill: var(--surface-raised);
  }
  .floor.is-wall {
    fill: color-mix(in oklab, var(--text-3) 55%, var(--surface));
  }
  .arrow path {
    fill: none;
    stroke: var(--text);
    stroke-width: 2.25;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .arrow .halo {
    stroke: var(--surface);
    stroke-width: 6;
  }
  .lava rect {
    fill: color-mix(in oklab, var(--c-neg) 30%, var(--surface));
  }
  .lava path {
    fill: none;
    stroke: var(--text);
    stroke-width: 2;
    stroke-linecap: round;
  }
  .chest {
    fill: var(--c-token);
  }
  .chest .lock {
    fill: var(--surface);
  }
  .tag,
  .points {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-2);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 3px;
  }
  .points {
    fill: var(--text);
  }
  .picked {
    fill: none;
    stroke: var(--text);
    stroke-width: 1.5;
    stroke-dasharray: 4 3;
  }
  .trail {
    fill: none;
    stroke: var(--c-tool);
    stroke-width: 2.5;
    stroke-linejoin: round;
    stroke-linecap: round;
    opacity: 0.6;
    pointer-events: none;
  }
  .hero {
    pointer-events: none;
  }
  .hero path {
    fill: var(--c-tool);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .hero circle {
    fill: var(--surface);
  }
  .hero text {
    font-family: var(--font-mono);
    font-size: 15px;
    font-weight: 700;
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
  }
</style>
