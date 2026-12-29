<!--
  Strip: a row of cells, one per number, drawn on a canvas.

  mode "sign": diverging, cool for negative and warm for positive (activations).
  mode "amount": one hue, more ink for more value (attention weights).
  Ink grows with the square root of the value, so small values stay visible.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import type { DataKind } from '@kit';
  import { mixRgb, tokenRgb, type Rgb } from './colors';

  interface Props {
    values: ArrayLike<number>;
    /** Value that maps to full ink. */
    scale: number;
    mode?: 'sign' | 'amount';
    kind?: DataKind;
    /** Number of cells the strip has room for (cells beyond values.length stay empty). */
    slots?: number;
    /** Index of a cell to mark, or -1. */
    mark?: number;
    height?: number;
    label: string;
  }

  let {
    values,
    scale,
    mode = 'sign',
    kind = 'vector',
    slots,
    mark = -1,
    height = 14,
    label,
  }: Props = $props();

  let canvas: HTMLCanvasElement | undefined = $state();
  let colors: { surface: Rgb; neg: Rgb; pos: Rgb; amount: Rgb; text: Rgb } | null = $state(null);

  onMount(() => {
    if (!canvas) return;
    colors = {
      surface: tokenRgb(canvas, '--surface'),
      neg: tokenRgb(canvas, '--c-neg'),
      pos: tokenRgb(canvas, '--c-pos'),
      amount: tokenRgb(canvas, `--c-${kind}`),
      text: tokenRgb(canvas, '--text'),
    };
  });

  $effect(() => {
    if (!canvas || !colors) return;
    const n = slots ?? values.length;
    const cell = 4; // canvas pixels per cell; CSS stretches the canvas to the available width
    if (canvas.width !== n * cell) canvas.width = n * cell;
    if (canvas.height !== cell) canvas.height = cell;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.fillStyle = mixRgb(colors.surface, colors.surface, 0);
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    const k = scale > 0 ? 1 / scale : 0;
    for (let i = 0; i < values.length && i < n; i++) {
      // Square-root ink: small values stay visible next to large ones.
      const ink = Math.sqrt(Math.abs(values[i]) * k);
      if (mode === 'sign')
        ctx.fillStyle = mixRgb(colors.surface, values[i] < 0 ? colors.neg : colors.pos, ink);
      else ctx.fillStyle = mixRgb(colors.surface, colors.amount, ink);
      ctx.fillRect(i * cell, 0, cell, cell);
    }
    if (mark >= 0 && mark < n) {
      ctx.fillStyle = mixRgb(colors.text, colors.text, 0);
      ctx.fillRect(mark * cell, cell - 1, cell, 1);
    }
  });
</script>

<span class="strip" role="img" aria-label={label}>
  <canvas bind:this={canvas} style:height={`${height}px`} aria-hidden="true"></canvas>
</span>

<style>
  .strip {
    display: block;
    border-radius: 2px;
    outline: 1px solid var(--line);
    overflow: hidden;
  }
  canvas {
    display: block;
    width: 100%;
    max-width: none;
    image-rendering: pixelated;
    background: var(--surface);
  }
</style>
