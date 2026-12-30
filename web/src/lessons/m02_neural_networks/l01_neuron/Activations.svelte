<!--
  Activations: the four activation functions of the lesson side by side. One
  slider sets the weighted sum z; each panel shows what its activation makes
  of it.

  Data: activations.json (the curves, sampled every 0.1), written by
  lessons/m02_neural_networks/l01_neuron/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, ElementSize } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { ACTIVATIONS, type ActivationName } from './neuron';

  const LESSON = 'm02_neural_networks/l01_neuron';

  interface Curves {
    z: number[];
    curves: Record<ActivationName, number[]>;
  }

  const PANELS: { name: ActivationName; title: string; formula: string; lo: number; hi: number }[] =
    [
      { name: 'step', title: 'Step', formula: '1 if z ≥ 0, else 0', lo: 0, hi: 1 },
      { name: 'sigmoid', title: 'Sigmoid', formula: '1 / (1 + e^(−z))', lo: 0, hi: 1 },
      { name: 'tanh', title: 'Tanh', formula: 'tanh(z)', lo: -1, hi: 1 },
      { name: 'relu', title: 'ReLU', formula: 'max(0, z)', lo: 0, hi: 6 },
    ];
  const PAD = { l: 30, r: 8, t: 10, b: 22 };
  const Z_MAX = 6;

  // The charts are laid out in real pixels (the viewBox is the measured size),
  // so their text keeps its size from a phone to a desktop.
  const boxes = PANELS.map(() => new ElementSize(200, 110));
  const widthOf = (i: number) => Math.max(120, Math.round(boxes[i].width));
  const heightOf = (i: number) => Math.round(Math.min(150, Math.max(104, widthOf(i) * 0.5)));

  let data = $state<Curves | null>(null);
  let z = $state(1);

  onMount(async () => {
    data = await loadData<Curves>(LESSON, 'activations');
  });

  /** Scales of one chart of W × H pixels whose vertical axis runs from lo to hi. */
  function scales(W: number, H: number, lo: number, hi: number) {
    return {
      px: (value: number) => PAD.l + ((value + Z_MAX) / (2 * Z_MAX)) * (W - PAD.l - PAD.r),
      py: (value: number) => H - PAD.b - ((value - lo) / (hi - lo)) * (H - PAD.t - PAD.b),
    };
  }

  function path(
    name: ActivationName,
    px: (v: number) => number,
    py: (v: number) => number,
  ): string {
    if (!data) return '';
    const ys = data.curves[name];
    let d = '';
    data.z.forEach((value, i) => {
      // The step function jumps at 0: draw the riser as a vertical move, not a slope.
      const jump = name === 'step' && i > 0 && ys[i] !== ys[i - 1];
      if (jump) d += `L${px(value).toFixed(1)},${py(ys[i - 1]).toFixed(1)}`;
      d += `${i ? 'L' : 'M'}${px(value).toFixed(1)},${py(ys[i]).toFixed(1)}`;
    });
    return d;
  }
</script>

<Piece
  id="activations"
  title="Four activations, one weighted sum"
  data="real"
  width="text"
  prompt="Drag `z` from −6 to 6. Which activations stop changing, and where?"
  source="lessons/m02_neural_networks/l01_neuron/neuron.py"
  onreset={() => (z = 1)}
  grid={false}
>
  <div class="grid">
    {#each PANELS as panel, i (panel.name)}
      {@const a = ACTIVATIONS[panel.name](z)}
      {@const box = boxes[i]}
      {@const W = widthOf(i)}
      {@const H = heightOf(i)}
      {@const { px, py } = scales(W, H, panel.lo, panel.hi)}
      <figure class="panel">
        <figcaption>
          <span class="name">{panel.title}</span>
          <span class="formula">{panel.formula}</span>
        </figcaption>
        <div class="chart" use:box.observe>
          <svg
            width={W}
            height={H}
            viewBox={`0 0 ${W} ${H}`}
            role="img"
            aria-label={`${panel.title} activation: output a against weighted sum z. At z = ${fmt(z, 1)} it outputs ${fmt(a, 3)}.`}
          >
            <line class="axis" x1={PAD.l} x2={W - PAD.r} y1={py(0)} y2={py(0)} />
            <line class="axis" x1={px(0)} x2={px(0)} y1={PAD.t} y2={H - PAD.b} />
            <text class="tick" x={PAD.l - 9} y={py(panel.hi) + 4} text-anchor="end">
              {panel.hi}
            </text>
            <text class="tick" x={PAD.l - 9} y={py(panel.lo) + 4} text-anchor="end">
              {panel.lo}
            </text>
            <text class="tick" x={px(-Z_MAX)} y={H - 5}>−6</text>
            <text class="tick" x={px(Z_MAX)} y={H - 5} text-anchor="end">6</text>
            <text class="tick" x={px(-3)} y={H - 5} text-anchor="middle">−3</text>
            <text class="tick" x={px(0)} y={H - 5} text-anchor="middle">0</text>
            <text class="tick" x={px(3)} y={H - 5} text-anchor="middle">3</text>
            <text class="axis-name" x={W - PAD.r} y={py(0) - 5} text-anchor="end">z</text>
            {#if panel.lo < 0}
              <text class="tick" x={PAD.l - 9} y={py(0) + 4} text-anchor="end">0</text>
            {/if}
            <text class="axis-name" x={px(0) - 6} y={PAD.t + 9} text-anchor="end">a</text>
            <path class="curve" d={path(panel.name, px, py)} />
            <line class="drop" x1={px(z)} x2={px(z)} y1={py(0)} y2={py(a)} />
            <circle class="dot" cx={px(z)} cy={py(a)} r="5" />
          </svg>
        </div>
        <p class="value">a = <b>{fmt(a, 3)}</b></p>
      </figure>
    {/each}
  </div>

  {#snippet controls()}
    <Slider
      label="`z`, the weighted sum"
      bind:value={z}
      min={-Z_MAX}
      max={Z_MAX}
      step={0.1}
      kind="vector"
      width="100%"
      format={(v) => fmt(v, 1)}
    />
  {/snippet}
</Piece>

<style>
  .grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--sp-4);
  }
  .panel {
    margin: 0;
    min-width: 0;
  }
  figcaption {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 var(--sp-2);
    margin-bottom: var(--sp-1);
  }
  .name {
    font-weight: 600;
    color: var(--text);
  }
  .formula {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .chart {
    min-width: 0;
  }
  svg {
    display: block;
    max-width: 100%;
    font-family: var(--font-mono);
  }
  .axis {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .tick,
  .axis-name {
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .axis-name {
    font-style: italic;
    fill: var(--text-2);
  }
  .curve {
    fill: none;
    stroke: var(--c-prob);
    stroke-width: 2;
    stroke-linejoin: round;
  }
  .drop {
    stroke: var(--text-3);
    stroke-width: 1;
    stroke-dasharray: 2 3;
  }
  .dot {
    fill: var(--c-prob);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .value {
    margin: var(--sp-1) 0 0;
    font-size: var(--fs-0);
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  .value b {
    color: var(--text);
    font-weight: 600;
  }
</style>
