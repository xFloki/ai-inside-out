<!-- The example map, which you can change: drag to dig floor or to build wall. -->
<script lang="ts">
  import { COLS, ROWS, at, isEdge, type Floor } from './map';

  let { floor, onpaint }: { floor: Floor; onpaint: (floor: boolean[]) => void } = $props();

  let brush: boolean | null = null;
  let cursor = $state(at(1, 1));
  let focused = $state(false);

  function paint(cell: number, open: boolean) {
    if (isEdge(cell) || floor[cell] === open) return;
    const next = [...floor];
    next[cell] = open;
    onpaint(next);
  }
  function cellAt(event: PointerEvent): number {
    const box = (event.currentTarget as Element).getBoundingClientRect();
    const x = Math.floor(((event.clientX - box.left) / box.width) * COLS);
    const y = Math.floor(((event.clientY - box.top) / box.height) * ROWS);
    return at(Math.min(COLS - 1, Math.max(0, x)), Math.min(ROWS - 1, Math.max(0, y)));
  }
  function onkeydown(event: KeyboardEvent) {
    const [x, y] = [cursor % COLS, Math.floor(cursor / COLS)];
    const go: Record<string, number> = {
      ArrowLeft: at(Math.max(1, x - 1), y),
      ArrowRight: at(Math.min(COLS - 2, x + 1), y),
      ArrowUp: at(x, Math.max(1, y - 1)),
      ArrowDown: at(x, Math.min(ROWS - 2, y + 1)),
    };
    if (event.key in go) cursor = go[event.key];
    else if (event.key === ' ' || event.key === 'Enter') paint(cursor, !floor[cursor]);
    else return;
    event.preventDefault();
    event.stopPropagation();
  }
  const path = $derived(
    floor.map((open, i) => (open ? `M${i % COLS} ${Math.floor(i / COLS)}h1v1h-1z` : '')).join(''),
  );
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
<svg
  viewBox="0 0 {COLS} {ROWS}"
  role="application"
  tabindex="0"
  aria-label="The example map. Move with the arrow keys, and press space to dig or to build."
  onpointerdown={(e) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    const cell = cellAt(e);
    brush = !floor[cell];
    paint(cell, brush);
  }}
  onpointermove={(e) => brush !== null && paint(cellAt(e), brush)}
  onpointerup={() => (brush = null)}
  onpointercancel={() => (brush = null)}
  onfocus={(e) => (focused = e.currentTarget.matches(':focus-visible'))}
  onblur={() => (focused = false)}
  {onkeydown}
>
  <path class="floor" d={path} />
  <path
    class="lines"
    d={Array.from({ length: COLS - 1 }, (_, x) => `M${x + 1} 0v${ROWS}`).join('') +
      Array.from({ length: ROWS - 1 }, (_, y) => `M0 ${y + 1}h${COLS}`).join('')}
  />
  {#if focused}
    <rect class="cursor" x={cursor % COLS} y={Math.floor(cursor / COLS)} width="1" height="1" />
  {/if}
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    background: var(--surface-sunk);
    cursor: crosshair;
    touch-action: none;
  }
  .floor {
    fill: color-mix(in srgb, var(--c-token) 62%, var(--surface));
  }
  .lines {
    fill: none;
    stroke: var(--surface);
    stroke-width: 0.06;
    pointer-events: none;
  }
  .cursor {
    fill: none;
    stroke: var(--text);
    stroke-width: 0.16;
  }
</style>
