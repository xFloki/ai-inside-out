<!--
  Fit a line to three points by hand: two sliders, three squared errors, one
  loss. The learner does the job gradient descent will do, and feels why a
  single number to minimize is useful.
-->
<script lang="ts">
  import { Piece, Slider, Readout, Legend, Goal, ElementSize } from '@kit';
  import { fmt } from '@core/format';
  import { clamp } from '@core/math';
  import { fitClosedForm, mseLoss, type Point } from './gd';

  // The three points worked through in the lesson text.
  const POINTS: Point[] = [
    [0, 1],
    [1, 3],
    [2, 2],
  ];
  const START = { w: 1, b: 0 };
  const best = fitClosedForm(POINTS);
  const bestLoss = mseLoss(POINTS, best.w, best.b);

  let w = $state(START.w);
  let b = $state(START.b);

  const box = new ElementSize(560, 340);
  const X: [number, number] = [-0.6, 3.4];
  const Y: [number, number] = [-0.6, 4.4];
  const PAD = { top: 10, right: 12, bottom: 24, left: 28 };

  // One unit must be the same length on both axes, or the squares would not be square.
  const unit = $derived(Math.min((box.width - PAD.left - PAD.right) / (X[1] - X[0]), 76));
  const height = $derived(Math.round(unit * (Y[1] - Y[0]) + PAD.top + PAD.bottom));
  const left = $derived(PAD.left + (box.width - PAD.left - PAD.right - unit * (X[1] - X[0])) / 2);
  const sx = (x: number) => left + (x - X[0]) * unit;
  const sy = (y: number) => PAD.top + (Y[1] - y) * unit;

  const loss = $derived(mseLoss(POINTS, w, b));
  const TARGET = 0.51;
  const startLoss = mseLoss(POINTS, START.w, START.b);
  const found = $derived(loss < TARGET);
  // On a log scale, so the bar keeps moving through the last, slow part of the search.
  const closeness = $derived(
    clamp(Math.log(startLoss / loss) / Math.log(startLoss / TARGET), 0, 1),
  );
  const errors = $derived(
    POINTS.map(([x, y]) => {
      const prediction = w * x + b;
      const error = prediction - y;
      const side = Math.abs(error) * unit;
      return {
        x,
        y,
        prediction,
        error,
        // The square sits beside the error line, on the side with more room.
        rect: { x: sx(x) - (x >= 2 ? side : 0), y: sy(Math.max(y, prediction)), side },
      };
    }),
  );

  function reset() {
    w = START.w;
    b = START.b;
  }
</script>

<Piece
  id="fit-by-hand"
  title="Fit the line by hand"
  data="illustrative"
  prompt="Move `w` and `b`, watch the three squares, and make the loss as small as you can."
  source="web/src/lessons/m01_learning_from_data/l01_linear_regression/FitByHand.svelte"
  width="text"
  grid={false}
  onreset={reset}
>
  <div use:box.observe>
    <svg
      width={box.width}
      {height}
      role="img"
      aria-label={`Three points and the line y = ${fmt(w)} x + ${fmt(b)}. Each point's error is drawn as a square. The loss is ${fmt(loss)}.`}
    >
      {#each [0, 1, 2, 3] as t (t)}
        <line
          class="grid"
          class:is-zero={t === 0}
          x1={sx(t)}
          x2={sx(t)}
          y1={sy(Y[1])}
          y2={sy(Y[0])}
        />
        <text class="tick" x={sx(t)} y={height - 6} text-anchor="middle">{t}</text>
      {/each}
      {#each [0, 1, 2, 3, 4] as t (t)}
        <line
          class="grid"
          class:is-zero={t === 0}
          x1={sx(X[0])}
          x2={sx(X[1])}
          y1={sy(t)}
          y2={sy(t)}
        />
        <text class="tick" x={sx(X[0]) - 7} y={sy(t) + 4} text-anchor="end">{t}</text>
      {/each}

      <text class="tick" x={sx(X[1]) + 2} y={height - 6} text-anchor="end">x</text>
      <text class="tick" x={sx(X[0]) - 7} y={sy(Y[1]) + 10} text-anchor="end">y</text>

      <defs>
        <clipPath id="fit-by-hand-clip">
          <rect
            x={sx(X[0])}
            y={sy(Y[1])}
            width={Math.max(0, sx(X[1]) - sx(X[0]))}
            height={Math.max(0, sy(Y[0]) - sy(Y[1]))}
          />
        </clipPath>
      </defs>
      <!-- Squares, error lines and the model's line stop at the plot's edge, clear of the tick labels. -->
      <g clip-path="url(#fit-by-hand-clip)">
        {#each errors as e (e.x)}
          <rect
            class="square"
            x={e.rect.x}
            y={e.rect.y}
            width={e.rect.side}
            height={e.rect.side}
            rx="2"
          />
        {/each}
        <line
          class="model"
          x1={sx(X[0])}
          x2={sx(X[1])}
          y1={clamp(sy(w * X[0] + b), -2000, 2000)}
          y2={clamp(sy(w * X[1] + b), -2000, 2000)}
        />
        {#each errors as e (e.x)}
          <line class="error" x1={sx(e.x)} x2={sx(e.x)} y1={sy(e.y)} y2={sy(e.prediction)} />
        {/each}
      </g>
      {#each errors as e (e.x)}
        <circle class="dot" cx={sx(e.x)} cy={sy(e.y)} r="6" />
        <text
          class="label"
          x={sx(e.x) + (e.x >= 2 ? 10 : -10)}
          y={sy(e.y) + (e.error > 0 ? -10 : 18)}
          text-anchor={e.x >= 2 ? 'start' : 'end'}
        >
          {fmt(e.error * e.error)}
        </text>
      {/each}
    </svg>
  </div>

  {#snippet readout()}
    <Readout label="loss" hint="mean of the squares" value={fmt(loss)} kind="grad" large />
    <Readout label="lowest possible" value={fmt(bestLoss)} />
    <Legend
      items={[
        { kind: 'token', label: 'data', mark: 'dot' },
        { kind: 'prob', label: 'prediction', mark: 'line' },
        { kind: 'grad', label: 'squared error', mark: 'box' },
      ]}
    />
    <Goal
      id="m01-l01-fit-by-hand"
      label="Get the loss below 0.51. The best possible is 0.50."
      met={found}
      progress={closeness}
      success="The best line touches none of the three points. It passes between them, so that no single error is large."
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="`w`, the slope"
      bind:value={w}
      min={-1}
      max={2}
      step={0.05}
      format={(v) => fmt(v)}
      kind="param"
    />
    <Slider
      label="`b`, the height"
      bind:value={b}
      min={-1}
      max={3}
      step={0.05}
      format={(v) => fmt(v)}
      kind="param"
    />
  {/snippet}
</Piece>

<style>
  svg {
    display: block;
  }
  .grid {
    stroke: var(--grid);
  }
  .grid.is-zero {
    stroke: var(--grid-strong);
  }
  .tick,
  .label {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .label {
    font-size: 12px;
    fill: var(--text);
    paint-order: stroke;
    stroke: var(--surface);
    stroke-width: 3px;
  }
  .square {
    fill: color-mix(in oklab, var(--c-grad) 30%, var(--surface));
    stroke: var(--c-grad);
    stroke-width: 1;
  }
  .error {
    stroke: var(--c-grad);
    stroke-width: 2;
  }
  .model {
    stroke: var(--c-prob);
    stroke-width: 2.5;
    stroke-linecap: round;
  }
  .dot {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 2;
  }
</style>
