<!--
  Plot: a square canvas over a 2D region, for the point clouds and latent maps
  of the generative-media lessons (hundreds to thousands of marks per frame).

    <Plot domain={[-3, 3, -3, 3]} label="The latent space" {draw}
          onpoint={(x, y) => (probe = [x, y])} />

  `draw(p)` paints one frame with a Painter: `p.ctx` is the 2D context in CSS
  pixels, `p.x(v)` and `p.y(v)` map data to pixels, `p.color(kind)` and
  `p.token(name)` resolve design tokens. Reactive values read inside `draw`
  are tracked, so the canvas repaints when they change. With `onpoint` the
  plot is a pointer and keyboard target (arrow keys move by 2% of the range).
-->
<script lang="ts" module>
  import type { ColorKind } from '@kit';

  export interface Painter {
    ctx: CanvasRenderingContext2D;
    /** Size of the square in CSS pixels. */
    size: number;
    /** Data to pixels. */
    x: (value: number) => number;
    y: (value: number) => number;
    /** The color of a data kind, as it resolves on this canvas. */
    color: (kind: ColorKind) => string;
    /** Any design token, e.g. "--grid" or "--text-2". */
    token: (name: string) => string;
    /** Grid lines with tick labels at these values on both axes. */
    grid: (ticks: readonly number[]) => void;
    /** Names of the two axes, at their ends inside the plot. */
    axes: (xName: string, yName: string) => void;
    /** Filled dots for flat (n, 2) coordinates. */
    dots: (
      points: ArrayLike<number>,
      n: number,
      color: string,
      radius: number,
      alpha?: number,
    ) => void;
  }
</script>

<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Grip, onThemeChange, readToken } from '@kit';
  import { clamp } from '@core/math';

  interface Props {
    /** The region shown: [xMin, xMax, yMin, yMax]. */
    domain: readonly [number, number, number, number];
    /** What the plot shows, for screen readers. */
    label: string;
    /** Paints one frame. */
    draw: (painter: Painter) => void;
    /** Called with data coordinates while the pointer is down, and on arrow keys. */
    onpoint?: (x: number, y: number) => void;
    /** Where the keyboard starts from when `onpoint` is set: the current point. */
    point?: readonly [number, number] | null;
    /** Largest side in pixels. */
    maxSize?: number;
  }

  let { domain, label, draw, onpoint, point = null, maxSize = 520 }: Props = $props();

  const box = new ElementSize(360, 360);
  let canvas: HTMLCanvasElement | undefined = $state();
  let theme = $state(0);
  let dragging = false;
  let touched = $state(false);

  const size = $derived(Math.max(120, Math.min(Math.floor(box.width), maxSize)));

  onMount(() => onThemeChange(() => (theme += 1)));

  $effect(() => {
    void theme;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const pixels = Math.round(size * dpr);
    if (canvas.width !== pixels) {
      canvas.width = pixels;
      canvas.height = pixels;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, size, size);
    ctx.globalAlpha = 1;

    const [x0, x1, y0, y1] = domain;
    const s = size;
    const el = canvas;
    const cache = new Map<string, string>();
    const token = (name: string) => {
      let value = cache.get(name);
      if (value === undefined) {
        value = readToken(el, name);
        cache.set(name, value);
      }
      return value;
    };
    const painter: Painter = {
      ctx,
      size: s,
      x: (value) => ((value - x0) / (x1 - x0)) * s,
      y: (value) => s - ((value - y0) / (y1 - y0)) * s,
      color: (kind) => token(`--c-${kind}`),
      token,
      grid(ticks) {
        ctx.lineWidth = 1;
        ctx.font = `11px ${token('--font-mono')}`;
        ctx.textBaseline = 'alphabetic';
        for (const t of ticks) {
          ctx.strokeStyle = token(t === 0 ? '--grid-strong' : '--grid');
          const px = Math.round(painter.x(t)) + 0.5;
          const py = Math.round(painter.y(t)) + 0.5;
          ctx.beginPath();
          ctx.moveTo(px, 0);
          ctx.lineTo(px, s);
          ctx.moveTo(0, py);
          ctx.lineTo(s, py);
          ctx.stroke();
          ctx.fillStyle = token('--text-3');
          const text = String(t).replace('-', '−');
          ctx.textAlign = 'left';
          ctx.fillText(text, px + 4, s - 5);
          // Skip a vertical label only where it would touch the row of horizontal ones.
          if (py < s - 24) ctx.fillText(text, 4, py - 4);
        }
      },
      axes(xName, yName) {
        ctx.font = `600 13px ${token('--font-mono')}`;
        ctx.lineWidth = 4;
        ctx.lineJoin = 'round';
        ctx.strokeStyle = token('--surface');
        ctx.fillStyle = token('--text-2');
        ctx.textAlign = 'right';
        ctx.textBaseline = 'alphabetic';
        ctx.strokeText(xName, s - 6, s - 6);
        ctx.fillText(xName, s - 6, s - 6);
        ctx.textAlign = 'left';
        ctx.textBaseline = 'top';
        ctx.strokeText(yName, 6, 7);
        ctx.fillText(yName, 6, 7);
      },
      dots(points, n, color, radius, alpha = 1) {
        ctx.fillStyle = color;
        ctx.globalAlpha = alpha;
        ctx.beginPath();
        for (let i = 0; i < n; i++) {
          const px = painter.x(points[i * 2]);
          const py = painter.y(points[i * 2 + 1]);
          ctx.moveTo(px + radius, py);
          ctx.arc(px, py, radius, 0, 2 * Math.PI);
        }
        ctx.fill();
        ctx.globalAlpha = 1;
      },
    };
    draw(painter);
  });

  function toData(event: PointerEvent): [number, number] {
    const rect = canvas!.getBoundingClientRect();
    const [x0, x1, y0, y1] = domain;
    const u = clamp((event.clientX - rect.left) / rect.width, 0, 1);
    const v = clamp((event.clientY - rect.top) / rect.height, 0, 1);
    return [x0 + u * (x1 - x0), y1 - v * (y1 - y0)];
  }

  function onpointerdown(event: PointerEvent) {
    if (!onpoint) return;
    dragging = touched = true;
    canvas?.setPointerCapture(event.pointerId);
    onpoint(...toData(event));
    event.preventDefault();
  }

  function onpointermove(event: PointerEvent) {
    if (dragging && onpoint) onpoint(...toData(event));
  }

  function onkeydown(event: KeyboardEvent) {
    if (!onpoint) return;
    const [x0, x1, y0, y1] = domain;
    const step = (event.shiftKey ? 0.1 : 0.02) * (x1 - x0);
    const moves: Record<string, [number, number]> = {
      ArrowLeft: [-step, 0],
      ArrowRight: [step, 0],
      ArrowUp: [0, step],
      ArrowDown: [0, -step],
    };
    const move = moves[event.key];
    if (!move) return;
    const [px, py] = point ?? [(x0 + x1) / 2, (y0 + y1) / 2];
    onpoint(clamp(px + move[0], x0, x1), clamp(py + move[1], y0, y1));
    event.preventDefault();
    event.stopPropagation();
  }
</script>

<div class="plot" use:box.observe>
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <canvas
    bind:this={canvas}
    class:is-target={!!onpoint}
    style:width={`${size}px`}
    style:height={`${size}px`}
    role="img"
    aria-label={label}
    tabindex={onpoint ? 0 : undefined}
    {onpointerdown}
    {onpointermove}
    onpointerup={() => (dragging = false)}
    onpointercancel={() => (dragging = false)}
    {onkeydown}
  ></canvas>
  {#if onpoint && point}
    {@const [x0, x1, y0, y1] = domain}
    <svg class="grip" width={size} height={size} aria-hidden="true">
      <Grip
        x={((point[0] - x0) / (x1 - x0)) * size}
        y={size - ((point[1] - y0) / (y1 - y0)) * size}
        used={touched}
      />
    </svg>
  {/if}
</div>

<style>
  .plot {
    min-width: 0;
    display: grid;
    justify-content: center;
  }
  .plot > :global(*) {
    grid-area: 1 / 1;
  }
  .grip {
    pointer-events: none;
  }
  canvas {
    display: block;
    border-radius: var(--r-chip);
    outline: 1px solid var(--line);
    background: var(--surface);
    touch-action: none;
    user-select: none;
  }
  canvas.is-target {
    cursor: crosshair;
  }
  canvas:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
</style>
