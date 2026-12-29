<!--
  Activations: the four activation functions of the lesson side by side. One
  slider sets the weighted sum z; each panel shows what its activation makes
  of it.

  Data: activations.json (the curves, sampled every 0.1), written by
  lessons/m02_neural_networks/l01_neuron/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider } from '@kit';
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
  const W = 200;
  const H = 110;
  const PAD = { l: 26, r: 8, t: 8, b: 18 };
  const Z_MAX = 6;

  let data = $state<Curves | null>(null);
  let z = $state(1);

  onMount(async () => {
    data = await loadData<Curves>(LESSON, 'activations');
  });

  const px = (value: number) => PAD.l + ((value + Z_MAX) / (2 * Z_MAX)) * (W - PAD.l - PAD.r);
  const py = (value: number, lo: number, hi: number) =>
    H - PAD.b - ((value - lo) / (hi - lo)) * (H - PAD.t - PAD.b);

  function path(name: ActivationName, lo: number, hi: number): string {
    if (!data) return '';
    const ys = data.curves[name];
    let d = '';
    data.z.forEach((value, i) => {
      // The step function jumps at 0: draw the riser as a vertical move, not a slope.
      const jump = name === 'step' && i > 0 && ys[i] !== ys[i - 1];
      if (jump) d += `L${px(value).toFixed(1)},${py(ys[i - 1], lo, hi).toFixed(1)}`;
      d += `${i ? 'L' : 'M'}${px(value).toFixed(1)},${py(ys[i], lo, hi).toFixed(1)}`;
    });
    return d;
  }
</script>

<Piece
  id="activations"
  title="Four activations, one weighted sum"
  data="real"
  width="text"
  prompt="Drag z from −6 to 6. Which activations stop changing, and where?"
  source="lessons/m02_neural_networks/l01_neuron/neuron.py"
  onreset={() => (z = 1)}
>
  <div class="grid">
    {#each PANELS as panel (panel.name)}
      {@const a = ACTIVATIONS[panel.name](z)}
      <figure class="panel">
        <figcaption>
          <span class="name">{panel.title}</span>
          <span class="formula">{panel.formula}</span>
        </figcaption>
        <svg
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-label={`${panel.title} activation. At z = ${fmt(z, 1)} it outputs ${fmt(a)}.`}
        >
          <line
            class="axis"
            x1={PAD.l}
            x2={W - PAD.r}
            y1={py(0, panel.lo, panel.hi)}
            y2={py(0, panel.lo, panel.hi)}
          />
          <line class="axis" x1={px(0)} x2={px(0)} y1={PAD.t} y2={H - PAD.b} />
          <text
            class="tick"
            x={PAD.l - 5}
            y={py(panel.hi, panel.lo, panel.hi) + 4}
            text-anchor="end"
          >
            {panel.hi}
          </text>
          <text
            class="tick"
            x={PAD.l - 5}
            y={py(panel.lo, panel.lo, panel.hi) + 4}
            text-anchor="end"
          >
            {panel.lo}
          </text>
          <text class="tick" x={px(-Z_MAX)} y={H - 4}>−6</text>
          <text class="tick" x={px(Z_MAX)} y={H - 4} text-anchor="end">6</text>
          <path class="curve" d={path(panel.name, panel.lo, panel.hi)} />
          <line
            class="drop"
            x1={px(z)}
            x2={px(z)}
            y1={py(0, panel.lo, panel.hi)}
            y2={py(a, panel.lo, panel.hi)}
          />
          <circle class="dot" cx={px(z)} cy={py(a, panel.lo, panel.hi)} r="5" />
        </svg>
        <p class="value">a = <b>{fmt(a, panel.name === 'step' ? 0 : 3)}</b></p>
      </figure>
    {/each}
  </div>

  {#snippet controls()}
    <Slider
      label="weighted sum z"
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
  svg {
    display: block;
    width: 100%;
    height: auto;
    font-family: var(--font-mono);
  }
  .axis {
    stroke: var(--grid-strong);
    stroke-width: 1;
  }
  .tick {
    font-size: 11px;
    fill: var(--text-3);
  }
  .curve {
    fill: none;
    stroke: var(--c-vector);
    stroke-width: 2;
    stroke-linejoin: round;
  }
  .drop {
    stroke: var(--text-3);
    stroke-width: 1;
    stroke-dasharray: 2 3;
  }
  .dot {
    fill: var(--c-vector);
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
