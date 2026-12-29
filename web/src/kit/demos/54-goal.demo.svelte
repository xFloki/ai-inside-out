<script module lang="ts">
  export const meta = {
    name: 'Goal',
    group: 'Exercises',
    summary:
      'A target to reach by moving the controls of a piece. It sits inside the instrument, latches the first time the lesson reports the target as met, and is saved with the other exercises of the lesson.',
    usage: `In a lesson's own piece (a .svelte file), next to its readouts or controls:

import { Piece, Slider, Readout, Goal } from '@kit';

const loss = $derived(mseLoss(POINTS, w, b));

<Piece id="fit-by-hand" title="Fit the line by hand" data="real" onreset={reset}>
  …the screen…
  {#snippet readout()}
    <Readout label="loss" value={fmt(loss)} kind="grad" large />
    <Goal
      id="fit-under-0-6"
      label="Get the loss under 0.60 by moving \`w\` and \`b\`."
      met={loss < 0.6}
      progress={(START_LOSS - loss) / (START_LOSS - 0.6)}
      success="The best line passes between the points, not through them."
    />
  {/snippet}
  {#snippet controls()} <Slider label="w" bind:value={w} … /> <Slider label="b" bind:value={b} … /> {/snippet}
</Piece>

The lesson computes \`met\`; Goal only latches and saves it. It is reached the first time \`met\`
turns true after having been false, so start the piece away from the target.
\`progress\` (0 to 1), \`success\` and \`onreached\` are optional. For richer text use children
instead of \`label\`: <Goal id="…" met={…}>Get the loss under <strong>0.60</strong>.</Goal>
No client directive: Goal is part of the piece, which is already an island.`,
  };
</script>

<script lang="ts">
  import { Piece, Slider, Readout, Legend } from '@kit';
  import { fmt } from '@core/format';
  import Goal from '../exercises/Goal.svelte';

  // The three points of the reference lesson. The best line is w = 0.5, b = 1.5, loss 0.5.
  const POINTS: [number, number][] = [
    [0, 1],
    [1, 3],
    [2, 2],
  ];
  const START = { w: 1, b: 0 };
  const TARGET = 0.6;

  const mse = (w: number, b: number) =>
    POINTS.reduce((sum, [x, y]) => sum + (w * x + b - y) ** 2, 0) / POINTS.length;
  const START_LOSS = mse(START.w, START.b);

  let w = $state(START.w);
  let b = $state(START.b);
  const loss = $derived(mse(w, b));

  let width = $state(560);
  const H = 220;
  const PAD = { top: 10, right: 12, bottom: 22, left: 28 };
  const X: [number, number] = [-0.4, 2.4];
  const Y: [number, number] = [-0.5, 4.5];
  const sx = (x: number) =>
    PAD.left + ((x - X[0]) / (X[1] - X[0])) * (width - PAD.left - PAD.right);
  const sy = (y: number) => PAD.top + ((Y[1] - y) / (Y[1] - Y[0])) * (H - PAD.top - PAD.bottom);

  function reset() {
    w = START.w;
    b = START.b;
  }
</script>

<Piece
  id="kit-goal"
  title="Fit three points"
  data="illustrative"
  prompt="Move w and b until the loss drops under 0.60."
  source="web/src/kit/demos/54-goal.demo.svelte"
  width="text"
  grid={false}
  onreset={reset}
>
  <div bind:clientWidth={width}>
    <svg
      {width}
      height={H}
      role="img"
      aria-label={`Three points and the line y = ${fmt(w)} x + ${fmt(b)}. The loss is ${fmt(loss)}.`}
    >
      {#each [0, 1, 2] as t (t)}
        <line class="grid" x1={sx(t)} x2={sx(t)} y1={sy(Y[1])} y2={sy(Y[0])} />
        <text class="tick" x={sx(t)} y={H - 6} text-anchor="middle">{t}</text>
      {/each}
      {#each [0, 1, 2, 3, 4] as t (t)}
        <line
          class={['grid', t === 0 && 'is-zero']}
          x1={sx(X[0])}
          x2={sx(X[1])}
          y1={sy(t)}
          y2={sy(t)}
        />
        <text class="tick" x={sx(X[0]) - 7} y={sy(t) + 4} text-anchor="end">{t}</text>
      {/each}
      <line class="model" x1={sx(X[0])} x2={sx(X[1])} y1={sy(w * X[0] + b)} y2={sy(w * X[1] + b)} />
      {#each POINTS as [x, y] (x)}
        <line class="error" x1={sx(x)} x2={sx(x)} y1={sy(y)} y2={sy(w * x + b)} />
        <circle class="dot" cx={sx(x)} cy={sy(y)} r="6" />
      {/each}
    </svg>
  </div>

  {#snippet readout()}
    <Readout label="loss" hint="mean squared error" value={fmt(loss)} kind="grad" large />
    <Legend
      items={[
        { kind: 'token', label: 'data', mark: 'dot' },
        { kind: 'prob', label: 'prediction', mark: 'line' },
        { kind: 'grad', label: 'error', mark: 'line' },
      ]}
    />
    <Goal
      id="kit-goal-fit"
      label="Get the loss under 0.60 by moving `w` and `b`."
      met={loss < TARGET}
      progress={(START_LOSS - loss) / (START_LOSS - TARGET)}
      success="The best line passes between the points, not through them: 0.50 is as low as the loss can go."
    />
  {/snippet}

  {#snippet controls()}
    <Slider label="w, the slope" bind:value={w} min={-1} max={2} step={0.05} kind="param" />
    <Slider label="b, the height" bind:value={b} min={-1} max={3} step={0.05} kind="param" />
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
  .tick {
    font-family: var(--font-mono);
    font-size: 11px;
    fill: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .model {
    stroke: var(--c-prob);
    stroke-width: 2;
    stroke-linecap: round;
  }
  .error {
    stroke: var(--c-grad);
    stroke-width: 2;
  }
  .dot {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 2;
  }
</style>
