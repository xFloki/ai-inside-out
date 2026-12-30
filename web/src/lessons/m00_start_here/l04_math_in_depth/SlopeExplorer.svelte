<!--
  The derivative as a slope: a secant line through two points of f(x) = x² that
  settles onto the tangent as the gap h shrinks.
-->
<script lang="ts">
  import { ElementSize, Legend, Piece, Readout, Slider, kindVar } from '@kit';
  import { fmt } from '@core/format';
  import { linspace } from '@core/math';
  import { curve, curveDerivative, secantSlope } from './calculus';
  import { num } from '../_shared/plane';

  const X_RANGE: [number, number] = [-3, 3];
  const Y_RANGE: [number, number] = [-1.5, 9];
  const PAD = { left: 34, right: 12, top: 12, bottom: 24 };

  let x = $state(1);
  let gap = $state(1);
  // Two digits, so the number on the slider is the number the slope uses.
  const h = $derived(Number(gap.toPrecision(2)));

  const box = new ElementSize(640, 320);
  const width = $derived(Math.max(260, box.width));
  const height = $derived(Math.round(Math.max(220, Math.min(340, width * 0.5))));

  const sx = (v: number) =>
    PAD.left + ((v - X_RANGE[0]) / (X_RANGE[1] - X_RANGE[0])) * (width - PAD.left - PAD.right);
  const sy = (v: number) =>
    height -
    PAD.bottom -
    ((v - Y_RANGE[0]) / (Y_RANGE[1] - Y_RANGE[0])) * (height - PAD.top - PAD.bottom);

  const xs = linspace(X_RANGE[0], X_RANGE[1], 121);
  const path = $derived(
    xs.map((v, i) => `${i ? 'L' : 'M'}${sx(v).toFixed(1)},${sy(curve(v)).toFixed(1)}`).join(''),
  );

  const secant = $derived(secantSlope(x, h));
  const exact = $derived(curveDerivative(x));
  const lineThrough = (slope: number) => ({
    x1: sx(X_RANGE[0]),
    y1: sy(curve(x) + slope * (X_RANGE[0] - x)),
    x2: sx(X_RANGE[1]),
    y2: sy(curve(x) + slope * (X_RANGE[1] - x)),
  });
  const secantLine = $derived(lineThrough(secant));
  const tangentLine = $derived(lineThrough(exact));

  const verdict = $derived.by(() => {
    if (Math.abs(exact) < 1e-9)
      return 'Slope 0: the curve is flat here. This is the bottom of the bowl.';
    return exact > 0
      ? 'Positive slope: moving x to the right raises f. To go down, move x to the left.'
      : 'Negative slope: moving x to the right lowers f. To go down, keep moving right.';
  });

  const uid = $props.id();

  // Under the dotted line, or above it when the axis is too close.
  const above = $derived(sy(0) - sy(curve(x)) < 26);

  function reset() {
    x = 1;
    gap = 1;
  }
</script>

<Piece
  id="slope"
  title="A derivative is a slope"
  data="real"
  prompt="Drag `h` toward 0 and watch the orange line settle onto the dashed one."
  source="lessons/m00_start_here/l04_math_in_depth/derivatives.py"
  width="text"
  grid={false}
  onreset={reset}
>
  <div use:box.observe>
    <svg
      {width}
      {height}
      role="img"
      aria-label={`The curve x squared with a line through the points at x = ${num(x)} and x = ${num(x + h)}`}
    >
      <defs>
        <clipPath id={`${uid}-clip`}>
          <rect
            x={PAD.left}
            y={PAD.top}
            width={width - PAD.left - PAD.right}
            height={height - PAD.top - PAD.bottom}
          />
        </clipPath>
      </defs>
      <line class="axis" x1={sx(X_RANGE[0])} x2={sx(X_RANGE[1])} y1={sy(0)} y2={sy(0)} />
      <line class="axis" x1={sx(0)} x2={sx(0)} y1={sy(Y_RANGE[0])} y2={sy(Y_RANGE[1])} />
      {#each [-2, -1, 1, 2] as tick (tick)}
        <text class="tick" x={sx(tick)} y={sy(0) + 14} text-anchor="middle">{tick}</text>
      {/each}
      <text class="tick" x={sx(X_RANGE[1])} y={sy(0) + 14} text-anchor="end">x</text>
      <text class="tick" x={sx(0) + 6} y={PAD.top + 10}>f(x)</text>
      {#each [2, 4, 6, 8] as tick (tick)}
        <text class="tick" x={sx(0) - 6} y={sy(tick) + 4} text-anchor="end">{tick}</text>
      {/each}
      <g clip-path={`url(#${uid}-clip)`}>
        <path d={path} fill="none" stroke={kindVar('neutral')} stroke-width="2.5" />
        <line class="tangent" {...tangentLine} />
        <line class="secant" {...secantLine} />
        <!-- rise over run -->
        <line class="run" x1={sx(x)} y1={sy(curve(x))} x2={sx(x + h)} y2={sy(curve(x))} />
        <line class="run" x1={sx(x + h)} y1={sy(curve(x))} x2={sx(x + h)} y2={sy(curve(x + h))} />
        {#if sx(x + h) - sx(x) > 14}
          <text
            class="gap"
            x={sx(x + h * (above ? 0.8 : 0.5))}
            y={sy(curve(x)) + (above ? -6 : 17)}
            text-anchor="middle"
          >
            h
          </text>
        {/if}
        <circle class="point" cx={sx(x + h)} cy={sy(curve(x + h))} r="4.5" />
        <circle class="point is-main" cx={sx(x)} cy={sy(curve(x))} r="5.5" />
      </g>
    </svg>
  </div>
  <p class="verdict">{verdict}</p>

  {#snippet readout()}
    <Readout
      label="rise / run"
      value={fmt(secant, 3)}
      kind="grad"
      large
      hint={`(f(x + h) − f(x)) / h`}
    />
    <Readout label="exact slope" value={fmt(exact, 3)} hint="2x" />
    <Readout label="off by" value={fmt(Math.abs(secant - exact), 3)} hint="rise / run − exact" />
    <Legend
      items={[
        { kind: 'neutral', label: 'f(x) = x²', mark: 'line' },
        { kind: 'grad', label: 'line through two points', mark: 'line' },
        { kind: 'neutral', label: 'tangent', mark: 'dash' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider label="`x`" bind:value={x} min={-2} max={2} step={0.1} format={(v) => num(v, 1)} />
    <Slider
      label="`h`, the gap"
      bind:value={gap}
      min={0.01}
      max={1}
      log
      format={(v) => fmt(v, v < 0.1 ? 3 : 2)}
    />
  {/snippet}
</Piece>

<style>
  svg {
    display: block;
  }
  .axis {
    stroke: var(--text-3);
    stroke-width: 1;
  }
  .tick {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .gap {
    fill: var(--text);
    font-family: var(--font-mono);
    font-size: 15px;
    font-weight: 700;
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 4px;
  }
  .secant {
    stroke: var(--c-grad);
    stroke-width: 2;
  }
  .tangent {
    stroke: var(--text-2);
    stroke-width: 1.5;
    stroke-dasharray: 5 5;
  }
  .run {
    stroke: var(--text-3);
    stroke-width: 1;
    stroke-dasharray: 2 3;
  }
  .point {
    fill: var(--c-grad);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .point.is-main {
    fill: var(--text);
  }
  .verdict {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
    min-height: 2.9em;
  }
</style>
