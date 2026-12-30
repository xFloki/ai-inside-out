<!-- The grid, axes and tick labels of the plane. Drawn inside the parent's <svg>. -->
<script lang="ts">
  import type { PlaneScale } from './plane';

  interface Props {
    scale: PlaneScale;
    /** Draw the unit grid lines (off when a piece draws its own transformed grid on top). */
    faint?: boolean;
  }

  let { scale, faint = false }: Props = $props();

  const lines = $derived(Array.from({ length: 2 * scale.range + 1 }, (_, i) => i - scale.range));
  const labels = $derived(lines.filter((v) => v !== 0 && v % 2 === 0));
</script>

<g class="plane-grid" class:is-faint={faint} aria-hidden="true">
  {#each lines as v (v)}
    <line
      class="cell"
      x1={scale.x(v)}
      x2={scale.x(v)}
      y1={scale.y(-scale.range)}
      y2={scale.y(scale.range)}
    />
    <line
      class="cell"
      x1={scale.x(-scale.range)}
      x2={scale.x(scale.range)}
      y1={scale.y(v)}
      y2={scale.y(v)}
    />
  {/each}
  <line
    class="axis"
    x1={scale.x(-scale.range)}
    x2={scale.x(scale.range)}
    y1={scale.y(0)}
    y2={scale.y(0)}
  />
  <line
    class="axis"
    x1={scale.x(0)}
    x2={scale.x(0)}
    y1={scale.y(-scale.range)}
    y2={scale.y(scale.range)}
  />
  {#each labels as v (v)}
    <text class="tick" x={scale.x(v)} y={scale.y(0) + 14} text-anchor="middle">{v}</text>
    <text class="tick" x={scale.x(0) - 6} y={scale.y(v) + 4} text-anchor="end">{v}</text>
  {/each}
</g>

<style>
  .cell {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .is-faint .cell {
    stroke: var(--grid);
  }
  .axis {
    stroke: var(--text-3);
    stroke-width: 1.25;
  }
  .tick {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
  }
</style>
