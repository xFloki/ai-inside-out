<!--
  HeatCanvas: a matrix drawn as a heat map on a canvas, one pixel per value, scaled up crisply.
  Used for matrices too large for SVG (thousands of cells).

  mode "sign": blue for negative, orange for positive, values expected in [-1, 1].
  mode "vector": one hue, more ink for more value, values expected in [0, 1].
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { mixColor, parseColor } from './position';

  interface Props {
    /** [row][column] */
    values: number[][];
    mode: 'sign' | 'vector';
    label: string;
    /** Row to mark with a line on both sides (for example the selected position). */
    markRow?: number | null;
    onhover?: (cell: { row: number; col: number } | null) => void;
  }

  let { values, mode, label, markRow = null, onhover }: Props = $props();

  let canvas: HTMLCanvasElement | undefined = $state();
  let palette = $state<{
    surface: number[];
    pos: number[];
    neg: number[];
    vector: number[];
  } | null>(null);
  const rows = $derived(values.length);
  const cols = $derived(values[0]?.length ?? 0);

  onMount(() => {
    const style = getComputedStyle(canvas!);
    const read = (name: string) => parseColor(style.getPropertyValue(name));
    palette = {
      surface: read('--surface'),
      pos: read('--c-pos'),
      neg: read('--c-neg'),
      vector: read('--c-vector'),
    };
  });

  $effect(() => {
    if (!canvas || !palette || rows === 0) return;
    const context = canvas.getContext('2d');
    if (!context) return;
    const image = context.createImageData(cols, rows);
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const v = values[r][c];
        const color =
          mode === 'sign'
            ? mixColor(palette.surface, v < 0 ? palette.neg : palette.pos, Math.abs(v) * 0.85)
            : mixColor(palette.surface, palette.vector, v * 0.9);
        const at = (r * cols + c) * 4;
        image.data[at] = color[0];
        image.data[at + 1] = color[1];
        image.data[at + 2] = color[2];
        image.data[at + 3] = 255;
      }
    }
    context.putImageData(image, 0, 0);
  });

  function move(event: PointerEvent) {
    if (!onhover || !canvas) return;
    const box = canvas.getBoundingClientRect();
    const col = Math.floor(((event.clientX - box.left) / box.width) * cols);
    const row = Math.floor(((event.clientY - box.top) / box.height) * rows);
    onhover(row >= 0 && row < rows && col >= 0 && col < cols ? { row, col } : null);
  }
</script>

<div class="heat" style:--mark={markRow === null ? -1 : (markRow + 0.5) / rows}>
  <canvas
    bind:this={canvas}
    width={cols}
    height={rows}
    role="img"
    aria-label={label}
    class:is-pickable={Boolean(onhover)}
    onpointerdown={move}
    onpointermove={move}
    onpointerleave={() => onhover?.(null)}
  ></canvas>
  {#if markRow !== null}
    <span class="mark" aria-hidden="true"></span>
  {/if}
</div>

<style>
  .heat {
    position: relative;
    width: 100%;
    height: 100%;
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
    image-rendering: pixelated;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  /* A tap or a sideways drag picks a cell; an up-and-down drag still scrolls the page. */
  canvas.is-pickable {
    touch-action: pan-y;
    cursor: crosshair;
  }
  .mark {
    position: absolute;
    left: -6px;
    right: -6px;
    top: calc(var(--mark) * 100%);
    height: 0;
    border-top: 1.5px solid var(--text);
    pointer-events: none;
  }
</style>
