<!--
  Picture: what the learner's code says, drawn. Nothing here does the exercise's math: the line,
  the squares, the loss map and the arrow are all values their own functions returned, so wrong
  code gives a wrong picture. A function that does not exist yet leaves its part out.
-->
<script lang="ts">
  import { ElementSize, kindColor, onThemeChange } from '@kit';
  import { clamp } from '@core/math';
  import { fmt, fmtAuto } from '@core/format';
  import type { Point } from '@lessons/m01_learning_from_data/l01_linear_regression/gd';
  import { shade, type View } from './view';

  interface Props {
    points: readonly Point[];
    view: View;
    knobs: { w: number; b: number };
    /** The loss of every line, from the learner's `loss`, row by row from the top. */
    map: (number | null)[] | null;
    /** What the learner's functions gave for these knobs. */
    curve: (number | null)[] | null;
    heights: (number | null)[] | null;
    loss: number | null;
    slope: [number, number] | null;
    path: [number, number][];
    /** How much of the path is walked. */
    walked: number;
    showMap: boolean;
    showSquares: boolean;
    /** The point the running line is about. */
    focus: number | null;
  }
  let {
    points,
    view,
    knobs,
    map,
    curve,
    heights,
    loss,
    slope,
    path,
    walked,
    showMap,
    showSquares,
    focus,
  }: Props = $props();

  const PAD = { top: 14, right: 14, bottom: 26, left: 30 };
  const left = new ElementSize(420, 340);
  const right = new ElementSize(420, 340);
  const height = (width: number) => clamp(Math.round(width * (showMap ? 0.86 : 0.48)), 230, 320);
  const lh = $derived(height(left.width));
  const rh = $derived(height(right.width));

  type Range = readonly [number, number];
  const scale = (d: Range, lo: number, hi: number) => (v: number) =>
    lo + ((v - d[0]) / (d[1] - d[0])) * (hi - lo);
  const far = (v: number) => clamp(v, -5000, 5000);

  const sx = $derived(scale(view.x, PAD.left, left.width - PAD.right));
  const sy = $derived(scale(view.y, lh - PAD.bottom, PAD.top));
  const sw = $derived(scale(view.w, PAD.left, right.width - PAD.right));
  const sb = $derived(scale(view.b, rh - PAD.bottom, PAD.top));

  const line = $derived.by(() => {
    if (!curve) return '';
    let d = '';
    let pen = false;
    curve.forEach((y, i) => {
      if (y === null) return void (pen = false);
      const x = view.curveX[i];
      d += `${pen ? 'L' : 'M'}${sx(x).toFixed(1)},${far(sy(y)).toFixed(1)}`;
      pen = true;
    });
    return d;
  });

  /** One square per point, its side as long as the error. */
  const squares = $derived.by(() => {
    if (!heights) return [];
    return points.flatMap(([x, y], i) => {
      const h = heights[i];
      if (h === null) return [];
      const side = Math.abs(far(sy(h)) - sy(y));
      // On the side of the line where there is room.
      const toLeft = sx(x) + side > left.width - PAD.right && sx(x) - side > PAD.left;
      return [
        { i, error: h - y, side, x: toLeft ? sx(x) - side : sx(x), y: Math.min(sy(y), far(sy(h))) },
      ];
    });
  });

  const lossMap = $derived(map && shade(map, view.cols, view.rows));
  let canvas = $state<HTMLCanvasElement>();
  $effect(() => {
    if (!canvas || !lossMap) return;
    const { shares } = lossMap;
    const paint = () => {
      const pen = canvas!.getContext('2d')!;
      pen.clearRect(0, 0, view.cols, view.rows);
      pen.fillStyle = kindColor(canvas!, 'grad');
      shares.forEach((share, i) => {
        pen.globalAlpha = 0.03 + share * 0.55;
        pen.fillRect(i % view.cols, Math.floor(i / view.cols), 1, 1);
      });
    };
    paint();
    return onThemeChange(paint);
  });
  // Grid units to pixels: the value of a cell belongs to its middle.
  const rings = $derived.by(() => {
    if (!lossMap) return [];
    const w = (right.width - PAD.left - PAD.right) / view.cols;
    const h = (rh - PAD.top - PAD.bottom) / view.rows;
    const at = ([x, y]: readonly [number, number]) =>
      `${(PAD.left + (x + 0.5) * w).toFixed(1)},${(PAD.top + (y + 0.5) * h).toFixed(1)}`;
    return lossMap.rings.map((ring) => ring.map(([p, q]) => `M${at(p)}L${at(q)}`).join(''));
  });

  const arrow = $derived.by(() => {
    if (!slope) return null;
    const [gw, gb] = slope;
    const dx = sw(knobs.w - gw) - sw(knobs.w);
    const dy = sb(knobs.b - gb) - sb(knobs.b);
    const size = Math.hypot(dx, dy);
    if (!Number.isFinite(size) || size < 2) return null;
    const length = clamp(size, 22, 80);
    const [ux, uy] = [dx / size, dy / size];
    const [x, y] = [sw(knobs.w) + ux * 9, sb(knobs.b) + uy * 9];
    const [tx, ty] = [x + ux * length, y + uy * length];
    return {
      body: `M${x},${y}L${tx},${ty}`,
      head: `M${tx + ux * 7},${ty + uy * 7}L${tx - uy * 5},${ty + ux * 5}L${tx + uy * 5},${ty - ux * 5}Z`,
    };
  });

  const steps = $derived(path.slice(0, walked + 1));
  const trail = $derived(
    steps.map(([w, b], i) => `${i ? 'L' : 'M'}${far(sw(w))},${far(sb(b))}`).join(''),
  );
  const onMap = $derived(
    knobs.w >= view.w[0] && knobs.w <= view.w[1] && knobs.b >= view.b[0] && knobs.b <= view.b[1],
  );
  const id = $props.id();
</script>

<div class="picture" class:two={showMap}>
  <figure>
    <figcaption>The points and your line</figcaption>
    <div class="plot" use:left.observe>
      <svg
        width={left.width}
        height={lh}
        role="img"
        aria-label={line
          ? `Your line at w = ${fmt(knobs.w, 2)} and b = ${fmt(knobs.b, 2)}, over ${points.length} points.`
          : `${points.length} points. Your line is not there yet.`}
      >
        <clipPath id="{id}-l">
          <rect
            x={PAD.left}
            y={PAD.top}
            width={Math.max(0, left.width - PAD.left - PAD.right)}
            height={lh - PAD.top - PAD.bottom}
          />
        </clipPath>
        {#each view.ticksX as t (t)}
          <path class="grid" class:zero={t === 0} d="M{sx(t)},{PAD.top}V{lh - PAD.bottom}" />
          <text x={sx(t)} y={lh - 8} text-anchor="middle">{fmt(t, 0)}</text>
        {/each}
        {#each view.ticksY as t (t)}
          <path
            class="grid"
            class:zero={t === 0}
            d="M{PAD.left},{sy(t)}H{left.width - PAD.right}"
          />
          <text x={PAD.left - 8} y={sy(t) + 4} text-anchor="end">{fmt(t, 0)}</text>
        {/each}
        <g clip-path="url(#{id}-l)">
          {#if showSquares}
            {#each squares as s (s.i)}
              <rect
                class="square"
                class:is-focus={focus === s.i}
                x={s.x}
                y={s.y}
                width={s.side}
                height={s.side}
              />
            {/each}
          {/if}
          {#if line}<path class="line" d={line} />{/if}
        </g>
        {#each points as [x, y], i (i)}
          {#if focus === i}<circle class="halo" cx={sx(x)} cy={sy(y)} r="12" />{/if}
          <circle class="point" cx={sx(x)} cy={sy(y)} r={points.length > 5 ? 4.5 : 6} />
        {/each}
      </svg>
      {#if !line}
        <p class="empty">Your line appears here once <code>predict</code> gives a number.</p>
      {/if}
    </div>
  </figure>

  {#if showMap}
    <figure>
      <figcaption>The loss of every line, darker is lower</figcaption>
      <div class="plot" use:right.observe>
        <canvas
          bind:this={canvas}
          width={view.cols}
          height={view.rows}
          style:inset="{PAD.top}px auto auto {PAD.left}px"
          style:width="{Math.max(0, right.width - PAD.left - PAD.right)}px"
          style:height="{rh - PAD.top - PAD.bottom}px"
        ></canvas>
        <svg
          width={right.width}
          height={rh}
          role="img"
          aria-label="Loss map with w across and b up. The ball is at w = {fmt(
            knobs.w,
            2,
          )}, b = {fmt(knobs.b, 2)}{loss === null ? '' : `, where the loss is ${fmtAuto(loss)}`}."
        >
          <clipPath id="{id}-r">
            <rect
              x={PAD.left}
              y={PAD.top}
              width={Math.max(0, right.width - PAD.left - PAD.right)}
              height={rh - PAD.top - PAD.bottom}
            />
          </clipPath>
          <g clip-path="url(#{id}-r)">
            {#each rings as d, i (i)}<path class="ring" {d} />{/each}
            {#if steps.length > 1}<path class="trail" d={trail} />{/if}
            {#each steps as [w, b], i (i)}
              <circle class="dot" cx={far(sw(w))} cy={far(sb(b))} r="2.5" />
            {/each}
            {#if arrow}
              <path class="arrow" d={arrow.body} />
              <path class="arrow-head" d={arrow.head} />
            {/if}
            <circle class="ball" cx={far(sw(knobs.w))} cy={far(sb(knobs.b))} r="7" />
          </g>
          {#each view.ticksW as t (t)}
            <text x={sw(t)} y={rh - 8} text-anchor="middle">{fmt(t, 0)}</text>
          {/each}
          {#each view.ticksB as t (t)}
            <text x={PAD.left - 8} y={sb(t) + 4} text-anchor="end">{fmt(t, 0)}</text>
          {/each}
          <text class="axis" x={right.width - PAD.right} y={rh - 8} text-anchor="end">w</text>
          <text class="axis" x={PAD.left - 8} y={PAD.top + 8} text-anchor="end">b</text>
        </svg>
        {#if !onMap}
          <p class="empty off">The ball has left the map.</p>
        {/if}
      </div>
    </figure>
  {/if}
</div>

<style>
  .picture {
    display: grid;
    gap: var(--sp-4);
  }
  @media (min-width: 40rem) {
    .picture.two {
      grid-template-columns: 1fr 1fr;
    }
  }
  figure {
    margin: 0;
    min-width: 0;
  }
  figcaption {
    font-size: var(--fs-0);
    color: var(--text-2);
    padding-left: 30px;
  }
  .plot {
    position: relative;
  }
  canvas {
    position: absolute;
  }
  .ring {
    fill: none;
    stroke: color-mix(in oklab, var(--c-grad) 70%, transparent);
  }
  svg {
    position: relative;
    display: block;
  }
  text {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-3);
  }
  .axis {
    fill: var(--text);
    font-size: 13px;
    font-weight: 600;
  }
  .grid {
    stroke: var(--grid);
  }
  .grid.zero {
    stroke: var(--grid-strong);
  }
  .line {
    fill: none;
    stroke: var(--c-prob);
    stroke-width: 2.5;
    stroke-linejoin: round;
  }
  .point {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .halo {
    fill: none;
    stroke: var(--text);
    stroke-width: 2;
  }
  .square {
    fill: color-mix(in oklab, var(--c-grad) 18%, transparent);
    stroke: var(--c-grad);
    stroke-width: 1;
  }
  .square.is-focus {
    fill: color-mix(in oklab, var(--c-grad) 48%, transparent);
    stroke-width: 2;
  }
  .trail {
    fill: none;
    stroke: var(--c-param);
    stroke-width: 2;
  }
  .dot {
    fill: var(--text);
  }
  .ball {
    fill: var(--c-param);
    stroke: var(--text);
    stroke-width: 2;
  }
  .arrow {
    stroke: var(--text);
    stroke-width: 2.5;
    fill: none;
  }
  .arrow-head {
    fill: var(--text);
  }
  .empty {
    position: absolute;
    inset: 16px 14px auto 44px;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .empty code {
    background: var(--surface-raised);
  }
  .off {
    left: auto;
    top: 22px;
    right: 22px;
    padding: 0.2em 0.6em;
    border-radius: var(--r-chip);
    background: var(--surface);
    color: var(--text);
  }
</style>
