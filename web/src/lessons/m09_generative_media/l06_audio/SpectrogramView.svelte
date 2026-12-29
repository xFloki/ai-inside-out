<!--
  Draws a spectrogram: time runs right, pitch runs up, brighter is louder. Pointing at a spot
  reads its time and pitch. With `playhead`, the part that has not been heard yet is dimmed.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { kindColor, onThemeChange, readToken } from '@kit';
  import type { Spectrogram } from './spectral';

  interface Props {
    /** Values from 0 (silent) to 1 (loudest). */
    picture: Spectrogram | null;
    seconds: number;
    /** Pitch of the top edge, in hertz. Leave out for rows that are not evenly spaced in hertz. */
    top?: number;
    /** Title of the vertical axis. */
    yLabel?: string;
    playhead?: number | null;
    height?: number;
    label: string;
  }
  let {
    picture,
    seconds,
    top,
    yLabel = 'pitch (kHz)',
    playhead = null,
    height = 260,
    label,
  }: Props = $props();

  const LEFT = 34;
  const BOTTOM = 34;

  let width = $state(0);
  let canvas = $state<HTMLCanvasElement | null>(null);
  let themeTick = $state(0);
  let hover = $state<{ x: number; y: number } | null>(null);
  onMount(() => onThemeChange(() => themeTick++));

  const plotWidth = $derived(Math.max(1, width - LEFT));
  const plotHeight = $derived(height - BOTTOM);

  /** The picture at one pixel per value, recolored only when it or the theme changes. */
  const bitmap = $derived.by(() => {
    void themeTick;
    if (!picture || !canvas) return null;
    const { values, slices, bins } = picture;
    const ramp = new OffscreenCanvas(256, 1).getContext('2d')!;
    const gradient = ramp.createLinearGradient(0, 0, 256, 0);
    gradient.addColorStop(0, readToken(canvas, '--surface'));
    gradient.addColorStop(0.75, kindColor(canvas, 'vector'));
    gradient.addColorStop(1, readToken(canvas, '--inst-ink'));
    ramp.fillStyle = gradient;
    ramp.fillRect(0, 0, 256, 1);
    const colors = ramp.getImageData(0, 0, 256, 1).data;
    const target = new OffscreenCanvas(slices, bins);
    const ctx = target.getContext('2d')!;
    const image = ctx.createImageData(slices, bins);
    for (let s = 0; s < slices; s++) {
      for (let k = 0; k < bins; k++) {
        const c = Math.min(255, Math.round(values[s * bins + k]! * 255)) * 4;
        const at = ((bins - 1 - k) * slices + s) * 4;
        for (let j = 0; j < 4; j++) image.data[at + j] = colors[c + j]!;
      }
    }
    ctx.putImageData(image, 0, 0);
    return target;
  });

  $effect(() => {
    if (!canvas || !bitmap || width === 0) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    const ctx = canvas.getContext('2d')!;
    ctx.scale(dpr, dpr);
    ctx.drawImage(bitmap, LEFT, 0, plotWidth, plotHeight);
    if (playhead !== null) {
      const x = LEFT + (playhead / seconds) * plotWidth;
      ctx.globalAlpha = 0.45;
      ctx.fillStyle = readToken(canvas, '--surface');
      ctx.fillRect(x, 0, width - x, plotHeight);
      ctx.globalAlpha = 1;
      ctx.fillStyle = readToken(canvas, '--inst-ink');
      ctx.fillRect(Math.min(x, width - 1.5), 0, 1.5, plotHeight);
    }
  });

  const xTicks = $derived.by(() => {
    const step = seconds > 2.5 && plotWidth < 500 ? 1 : 0.5;
    return Array.from({ length: Math.floor(seconds / step) + 1 }, (_, i) => i * step);
  });
  const yTicks = $derived.by(() => {
    if (!top) return [];
    const step = top > 2500 ? 1000 : 500;
    return Array.from({ length: Math.floor(top / step) + 1 }, (_, i) => i * step);
  });

  function point(event: PointerEvent) {
    const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const x = event.clientX - box.left - LEFT;
    const y = event.clientY - box.top;
    hover = x >= 0 && y <= plotHeight ? { x, y } : null;
  }
</script>

<div
  class="view"
  bind:clientWidth={width}
  style:height="{height}px"
  onpointermove={point}
  onpointerdown={point}
  onpointerleave={() => (hover = null)}
  role="img"
  aria-label={label}
>
  <canvas bind:this={canvas} style:width="{width}px" style:height="{height}px"></canvas>
  {#each yTicks as hz (hz)}
    <span class="y" style:top="{plotHeight * (1 - hz / top!)}px" class:is-top={hz === top}>
      {hz / 1000}
    </span>
  {/each}
  <span class="y-title">{yLabel}</span>
  {#each xTicks as s (s)}
    <span
      class="x"
      style:left="{LEFT + (s / seconds) * plotWidth}px"
      style:top="{plotHeight + 3}px"
    >
      {s}
    </span>
  {/each}
  <span class="x-title">seconds</span>
  {#if hover}
    <span
      class="tip"
      class:is-left={hover.x > plotWidth / 2}
      style:left="{LEFT + hover.x}px"
      style:top="{hover.y}px"
    >
      {((hover.x / plotWidth) * seconds).toFixed(2)} s{#if top}, {Math.round(
          ((1 - hover.y / plotHeight) * top) / 10,
        ) * 10} Hz{/if}
    </span>
  {/if}
</div>

<style>
  .view {
    position: relative;
    width: 100%;
    min-width: 0;
    touch-action: pan-y;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--inst-ink-2);
  }
  canvas {
    display: block;
    position: absolute;
    inset: 0;
  }
  .view span {
    position: absolute;
    white-space: nowrap;
    pointer-events: none;
  }
  .y {
    left: 0;
    width: 28px;
    text-align: right;
    transform: translateY(-50%);
  }
  .y.is-top {
    transform: none;
  }
  .y-title {
    left: 40px;
    top: 4px;
    padding: 0 var(--sp-1);
    background: color-mix(in oklab, var(--surface) 75%, transparent);
  }
  .x {
    transform: translateX(-50%);
  }
  .x-title {
    right: 0;
    bottom: 0;
  }
  .tip {
    z-index: 1;
    padding: 2px var(--sp-2);
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    background: var(--surface);
    color: var(--inst-ink);
    transform: translate(10px, -110%);
  }
  .tip.is-left {
    transform: translate(calc(-100% - 10px), -110%);
  }
</style>
