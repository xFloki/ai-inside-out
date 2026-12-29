<!-- The toy settings screen of computer_use.py, drawn from its state and element boxes. -->
<script lang="ts">
  import type { ScreenElement, ScreenState } from './replay';

  interface Props {
    label: string;
    size: { width: number; height: number };
    elements: readonly ScreenElement[];
    /** Null draws an empty frame: the model has not looked yet. */
    state: ScreenState | null;
    /** A click to mark, in screen pixels, and whether it did anything. */
    click?: { x: number; y: number; missed: boolean } | null;
  }
  let { label, size, elements, state, click = null }: Props = $props();
</script>

<svg viewBox={`0 0 ${size.width} ${size.height}`} role="img" aria-label={label}>
  <rect class="frame" x="0.5" y="0.5" width={size.width - 1} height={size.height - 1} rx="4" />
  {#if state}
    {#each elements as el (el.id)}
      {@const [x, y, w, h] = el.rect}
      {#if el.kind === 'text_field'}
        <text class="label" x={x - 10} y={y + h / 2} text-anchor="end">{el.label}</text>
        <rect
          class="box"
          class:is-focus={state.focus === el.id}
          {x}
          {y}
          width={w}
          height={h}
          rx="2"
        />
        <text class="value" x={x + 6} y={y + h / 2}>{state.name}</text>
      {:else if el.kind === 'checkbox'}
        <rect class="box" {x} {y} width={w} height={h} rx="2" />
        {#if state.dark_mode}
          <path class="tick" d={`M ${x + 3} ${y + h / 2} l 4 4 l 6 -8`} />
        {/if}
      {:else if el.kind === 'label'}
        <text class="label" {x} y={y + h / 2}>{el.label}</text>
      {:else}
        <rect class="box is-button" {x} {y} width={w} height={h} rx="3" />
        <text class="value" x={x + w / 2} y={y + h / 2} text-anchor="middle">{el.label}</text>
      {/if}
    {/each}
    {#if state.saved}
      <text class="label" x="20" y="164">Settings saved</text>
    {/if}
  {:else}
    <text class="label" x={size.width / 2} y={size.height / 2} text-anchor="middle">
      nothing yet
    </text>
  {/if}
  {#if click}
    <g class="click">
      <path d={`M ${click.x} ${click.y} l 0 15 l 4 -3.5 l 3 6.5 l 3 -1.4 l -3 -6.3 l 5.5 -0.6 Z`} />
      {#if click.missed}<text x={click.x - 4} y={click.y + 26}>missed</text>{/if}
    </g>
  {/if}
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    max-width: 520px;
    height: auto;
    font-family: var(--font-mono);
    font-size: 12px;
  }
  .frame {
    fill: var(--surface);
    stroke: var(--line-strong);
  }
  .box {
    fill: var(--surface-raised);
    stroke: var(--line-strong);
  }
  .box.is-focus {
    stroke: var(--text);
    stroke-width: 2;
  }
  text {
    dominant-baseline: central;
  }
  .label {
    fill: var(--text-2);
  }
  .value {
    fill: var(--text);
  }
  .tick {
    fill: none;
    stroke: var(--text);
    stroke-width: 2;
  }
  /* The tip is where the click lands; the halo keeps it apart from what it touches. */
  .click path {
    fill: var(--c-tool);
    stroke: var(--surface);
    stroke-width: 2;
    paint-order: stroke;
  }
  .click text {
    fill: var(--text);
  }
</style>
