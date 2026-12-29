<!--
  PixelMap: a small grid of numbers painted on a canvas, one pixel per cell.
  For images and feature maps, where there are too many cells for SVG and the
  picture matters more than any single value.

    <PixelMap values={acts.conv1.subarray(0, 784)} rows={28} cols={28} kind="vector"
              max={peak} label="Feature map of filter 1" />

  Sequential by default (more ink for more value, towards `max`); `diverging`
  draws negative values with the cool sign color and positive ones with the warm one.
  Non-finite values stay empty.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { kindVar, type ColorKind } from '@kit';

  interface Props {
    /** rows × cols values, row by row. */
    values: ArrayLike<number>;
    rows: number;
    cols: number;
    /** What the numbers are: the hue of the ramp. Ignored when `diverging`. */
    kind?: ColorKind;
    /** Value drawn at full strength. Default: the largest absolute value. */
    max?: number;
    /** Signed values: cool below zero, warm above. */
    diverging?: boolean;
    /** What the map shows, for screen readers. */
    label: string;
  }

  let { values, rows, cols, kind = 'vector', max, diverging = false, label }: Props = $props();

  let canvas = $state<HTMLCanvasElement | null>(null);
  let probe = $state<HTMLSpanElement | null>(null);
  let theme = $state(0);

  onMount(() => {
    // Tokens change with the page theme; read them again when it flips.
    const observer = new MutationObserver(() => theme++);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['data-theme', 'class'],
    });
    return () => observer.disconnect();
  });

  /** The token colors as bytes, by painting them once on a 1x1 canvas. */
  function resolve(node: HTMLSpanElement): [number, number, number][] {
    const ctx = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    if (!ctx) return [];
    return Array.from(node.children, (child) => {
      ctx.clearRect(0, 0, 1, 1);
      ctx.fillStyle = getComputedStyle(child).color;
      ctx.fillRect(0, 0, 1, 1);
      const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
      return [r, g, b];
    });
  }

  $effect(() => {
    void theme;
    const node = canvas;
    const ctx = node?.getContext('2d');
    if (!node || !ctx || !probe) return;
    const [main, neg, pos] = resolve(probe);
    if (!main) return;
    let peak = max ?? 0;
    if (max === undefined) {
      for (let k = 0; k < rows * cols; k++) {
        if (Number.isFinite(values[k])) peak = Math.max(peak, Math.abs(values[k]));
      }
    }
    if (!(peak > 0)) peak = 1;
    const image = ctx.createImageData(cols, rows);
    for (let k = 0; k < rows * cols; k++) {
      const v = values[k];
      if (!Number.isFinite(v)) continue;
      const [r, g, b] = diverging ? (v < 0 ? neg : pos) : main;
      image.data[4 * k] = r;
      image.data[4 * k + 1] = g;
      image.data[4 * k + 2] = b;
      image.data[4 * k + 3] = Math.round(255 * Math.min(1, Math.abs(v) / peak));
    }
    ctx.putImageData(image, 0, 0);
  });
</script>

<span class="probe" bind:this={probe} aria-hidden="true">
  <span style:color={kindVar(kind)}></span>
  <span style:color="var(--c-neg)"></span>
  <span style:color="var(--c-pos)"></span>
</span>
<canvas
  bind:this={canvas}
  width={cols}
  height={rows}
  style:aspect-ratio={`${cols} / ${rows}`}
  role="img"
  aria-label={label}
></canvas>

<style>
  .probe {
    display: none;
  }
  canvas {
    display: block;
    width: 100%;
    height: auto;
    image-rendering: pixelated;
    background: var(--surface-sunk);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
</style>
