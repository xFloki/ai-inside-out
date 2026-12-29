<!--
  MlpPlayground: a multilayer perceptron that trains in the browser on five toy
  datasets, with a picture of what every neuron responds to.

  The scene is a function of the training step: the timeline's time maps to a
  step, and `Trainer.seek` brings the network to exactly that step. Play,
  scrubbing, the keyboard and frame capture therefore all show the same run.

  Data: datasets.json and reference_runs.json, written by
  lessons/m02_neural_networks/l02_mlp/export.py. Each dataset's preset starts
  from the weights NumPy started from, so the default run is the NumPy run;
  mlp.test.ts checks that the losses agree.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    Piece,
    Scene,
    Segmented,
    Readout,
    Timeline,
    ElementSize,
    prefersReducedMotion,
  } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import Plane from '../_shared/Plane.svelte';
  import Field from '../_shared/Field.svelte';
  import ClassLegend from '../_shared/ClassLegend.svelte';
  import LossChart from '../_shared/LossChart.svelte';
  import {
    Trainer,
    allocateOutputs,
    countParameters,
    forward,
    gridPoints,
    initMlp,
    paramsFromJson,
    type Activation,
    type LayerJson,
  } from './mlp';

  const LESSON = 'm02_neural_networks/l02_mlp';
  type DatasetName = 'blobs' | 'circles' | 'xor' | 'moons' | 'spiral';

  interface Datasets {
    domain: [number, number];
    datasets: Record<DatasetName, { x: number[][]; y: number[] }>;
  }
  interface Run {
    sizes: number[];
    activation: Activation;
    lr: number;
    steps: number;
    init: LayerJson[];
    curve: { every: number; loss: number[] };
  }
  interface Runs {
    runs: Record<DatasetName, Run>;
  }

  const DATASETS: { value: DatasetName; label: string }[] = [
    { value: 'blobs', label: 'Blobs' },
    { value: 'circles', label: 'Circles' },
    { value: 'xor', label: 'XOR' },
    { value: 'moons', label: 'Moons' },
    { value: 'spiral', label: 'Spiral' },
  ];
  const ACTIVATIONS: { value: Activation; label: string }[] = [
    { value: 'tanh', label: 'Tanh' },
    { value: 'relu', label: 'ReLU' },
  ];
  const RATES = [0.03, 0.1, 0.3, 1, 3];
  const DEFAULT: DatasetName = 'moons';
  /** Seed of the starting weights for every architecture that is not a preset. */
  const SEED = 1;
  const DURATION = 12;
  const GRID = 48;
  const MAX_LAYERS = 3;
  const MAX_NEURONS = 8;
  /** Hidden activations are painted from `lo` (surface color) to `hi` (full color). */
  const HIDDEN_RANGE: Record<Activation, [number, number]> = { tanh: [-1, 1], relu: [0, 2] };

  let datasets = $state<Datasets | null>(null);
  let runs = $state<Runs | null>(null);
  let dataset = $state<DatasetName>(DEFAULT);
  let hidden = $state<number[]>([4, 4]);
  let activation = $state<Activation>('tanh');
  let lr = $state(0.3);
  /** The neuron whose map is shown on the big plane, if any: [layer (1-based), index]. */
  let hovered = $state<[number, number] | null>(null);
  let pinned = $state<[number, number] | null>(null);

  const tl = new Timeline({ duration: DURATION, steps: 15 });
  const planeBox = new ElementSize(400, 400);
  const netBox = new ElementSize(480, 360);

  onMount(async () => {
    [datasets, runs] = await Promise.all([
      loadData<Datasets>(LESSON, 'datasets'),
      loadData<Runs>(LESSON, 'reference_runs'),
    ]);
  });

  const ready = $derived(datasets !== null && runs !== null);
  const domain = $derived<[number, number]>(datasets?.domain ?? [-1.3, 1.3]);
  const run = $derived(runs?.runs[dataset] ?? null);
  const maxSteps = $derived(run?.steps ?? 1500);
  const sizes = $derived([2, ...hidden, 1]);
  /** Without a hidden layer there is no hidden activation: the choice must not change the run. */
  const hasHidden = $derived(hidden.length > 0);
  const isPresetNetwork = $derived(
    run !== null &&
      (!hasHidden || activation === run.activation) &&
      sizes.length === run.sizes.length &&
      sizes.every((n, i) => n === run.sizes[i]),
  );
  const isPreset = $derived(isPresetNetwork && run !== null && lr === run.lr);

  const points = $derived.by(() => {
    const d = datasets?.datasets[dataset];
    return d ? { X: Float64Array.from(d.x.flat()), y: Float64Array.from(d.y) } : null;
  });
  const grid = $derived(gridPoints(GRID, domain[0], domain[1]));

  // A new trainer whenever the configuration changes. It is rebuilt from the
  // same starting weights every time, so a configuration always trains the same way.
  const session = $derived.by(() => {
    if (!points || !run) return null;
    const act: Activation = hasHidden ? activation : 'tanh';
    const init = isPresetNetwork ? paramsFromJson(run.init) : initMlp(sizes, SEED, act);
    const trainer = new Trainer({ init, X: points.X, y: points.y, lr, activation: act });
    const gridOut = allocateOutputs(init, GRID * GRID);
    gridOut[0] = grid; // the inputs' own "maps": x1 grows to the right, x2 upwards
    return { trainer, gridOut };
  });

  // The whole picture derives from the timeline: step, weights, loss and every neuron's map.
  let version = 0;
  const frame = $derived.by(() => {
    if (!session) return null;
    const { trainer, gridOut } = session;
    const step = Math.round(tl.progress * maxSteps);
    trainer.seek(step);
    forward(trainer.params, grid, GRID * GRID, activation, gridOut);
    const loss = trainer.loss;
    return {
      step,
      loss,
      accuracy: trainer.accuracy,
      diverged: !Number.isFinite(loss) || trainer.params.some((l) => !Number.isFinite(l.W[0])),
      version: ++version,
    };
  });

  // ---- configuration changes restart the run ----
  function restart() {
    const wasRunning = tl.playing || tl.t > 0;
    tl.reset();
    hovered = null;
    pinned = null;
    if (wasRunning && !prefersReducedMotion()) tl.play();
  }

  function pickDataset(name: DatasetName) {
    dataset = name;
    const preset = runs?.runs[name];
    if (preset) {
      hidden = preset.sizes.slice(1, -1);
      activation = preset.activation;
      lr = preset.lr;
    }
    restart();
  }

  function setNeurons(layer: number, delta: number) {
    const next = hidden[layer] + delta;
    if (next < 1 || next > MAX_NEURONS) return;
    hidden = hidden.map((n, i) => (i === layer ? next : n));
    restart();
  }

  function addLayer() {
    if (hidden.length >= MAX_LAYERS) return;
    hidden = [...hidden, hidden.at(-1) ?? 4];
    restart();
  }

  function removeLayer() {
    if (hidden.length === 0) return;
    hidden = hidden.slice(0, -1);
    restart();
  }

  function reset() {
    tl.reset();
    hovered = null;
    pinned = null;
    dataset = DEFAULT;
    const preset = runs?.runs[DEFAULT];
    hidden = preset ? preset.sizes.slice(1, -1) : [4, 4];
    activation = 'tanh';
    lr = 0.3;
  }

  const planeSize = $derived(
    // On a phone the plane is smaller, so that more of it stays near the play button.
    Math.round(
      planeBox.width < 400 ? Math.max(220, planeBox.width * 0.8) : Math.min(420, planeBox.width),
    ),
  );
  /** Height the diagram aims for: as tall as the plane on wide screens, shorter on phones. */
  const planeTarget = $derived(Math.min(planeSize, 380));

  // ---- the network diagram ----
  const columns = $derived(sizes.length);
  const netWidth = $derived(Math.max(220, netBox.width));
  const HEAD = 22;
  /** Rows the diagram makes room for: the widest layer, but never fewer than four. */
  const rows = $derived(Math.max(4, ...sizes));
  const gap = $derived(rows > 5 ? 5 : 10);
  const cell = $derived.by(() => {
    // Thumbnails shrink until all columns fit across and the widest layer fits down.
    const byWidth = (netWidth / columns) * 0.56;
    const byHeight = (planeTarget - HEAD - (rows - 1) * gap) / rows;
    return Math.round(Math.min(72, Math.max(20, Math.min(byWidth, byHeight))));
  });
  const netHeight = $derived(HEAD + rows * cell + (rows - 1) * gap);
  const colX = $derived((c: number) => {
    const pad = cell / 2 + 2;
    return columns === 1 ? netWidth / 2 : pad + (c / (columns - 1)) * (netWidth - 2 * pad);
  });
  const rowY = $derived((c: number, j: number) => {
    const n = sizes[c];
    const block = n * cell + (n - 1) * gap;
    return HEAD + (netHeight - HEAD - block) / 2 + j * (cell + gap) + cell / 2;
  });

  const edges = $derived.by(() => {
    if (!frame || !session) return [];
    const out: { key: string; x1: number; y1: number; x2: number; y2: number; w: number }[] = [];
    session.trainer.params.forEach((layer, l) => {
      for (let j = 0; j < layer.nOut; j++) {
        for (let i = 0; i < layer.nIn; i++) {
          out.push({
            key: `${l}-${j}-${i}`,
            x1: colX(l) + cell / 2,
            y1: rowY(l, i),
            x2: colX(l + 1) - cell / 2,
            y2: rowY(l + 1, j),
            w: layer.W[j * layer.nIn + i],
          });
        }
      }
    });
    return out;
  });
  const edgeWidth = (w: number) => 0.5 + Math.min(1, Math.abs(w) / 3) * 3.5;
  const edgeOpacity = (w: number) => 0.2 + Math.min(1, Math.abs(w) / 1.5) * 0.75;

  const columnName = (c: number) =>
    c === 0 ? 'inputs' : c === columns - 1 ? 'output' : `hidden ${c}`;
  const neuronName = (c: number, j: number) =>
    c === 0
      ? `input x${j + 1}`
      : c === columns - 1
        ? 'the output neuron'
        : `hidden layer ${c}, neuron ${j + 1}`;

  /** How a neuron of column c is painted: which block of `gridOut`, which color, which range. */
  function look(c: number): { token: string; lo: number; hi: number } {
    if (c === 0) return { token: '--c-token', lo: domain[0], hi: domain[1] };
    if (c === columns - 1) return { token: '--c-prob', lo: 0, hi: 1 };
    const [lo, hi] = HIDDEN_RANGE[activation];
    return { token: '--c-vector', lo, hi };
  }

  // What the big plane shows: the output, or the neuron under the pointer.
  const focus = $derived(hovered ?? pinned);
  const shown = $derived<[number, number]>(
    focus && focus[0] < columns && focus[1] < sizes[focus[0]] ? focus : [columns - 1, 0],
  );
  const showsOutput = $derived(shown[0] === columns - 1);
  const planeLook = $derived(look(shown[0]));

  function togglePin(c: number, j: number) {
    pinned = pinned && pinned[0] === c && pinned[1] === j ? null : [c, j];
  }

  const fmtLoss = (v: number) => (Number.isFinite(v) ? fmt(v, 3) : 'overflow');
  const prompt = 'Choose Spiral, press play and watch the boundary bend.';

  /** One sentence about where the run is, under the stage. */
  const story = $derived.by(() => {
    if (!frame || !session) return '';
    const n = countParameters(session.trainer.params);
    if (frame.diverged)
      return 'The numbers overflowed. This learning rate is too large for this network.';
    if (frame.step === 0)
      return `Before training: ${n} random parameters. The network does not separate the two classes yet.`;
    if (frame.step < maxSteps)
      return `Training: each step moves all ${n} parameters a little against the gradient of the loss.`;
    return `After ${maxSteps} steps, ${fmtPct(frame.accuracy, 1)} of the points are on the right side of the boundary.`;
  });
</script>

<Piece
  id="mlp-playground"
  title="A network that learns shapes"
  data="real"
  {prompt}
  source="lessons/m02_neural_networks/l02_mlp/mlp.py"
  onreset={reset}
  grid={false}
>
  <div class="dataset">
    <Segmented label="Dataset" value={dataset} options={DATASETS} onchange={pickDataset} />
  </div>
  <Scene timeline={tl} {ready} speeds>
    {#snippet position()}
      <span class="steps">step {frame?.step ?? 0} / {maxSteps}</span>
    {/snippet}
    {#snippet caption()}
      {story}
    {/snippet}
    {#snippet children()}
      <div class="layout">
        <div class="plane-col">
          <div class="plane-box" use:planeBox.observe>
            <div class="plane-wrap" style:width={`${planeSize}px`}>
              <Plane
                size={planeSize}
                {domain}
                ticks={[-1, 0, 1]}
                label={showsOutput
                  ? 'The input plane. Color shows the probability of class 1 that the network outputs at each point.'
                  : `The input plane. Color shows the activation of ${neuronName(shown[0], shown[1])} at each point.`}
                field={{
                  values: session?.gridOut[shown[0]] ?? null,
                  size: GRID,
                  lo: planeLook.lo,
                  hi: planeLook.hi,
                  token: planeLook.token,
                  offset: shown[1],
                  stride: sizes[shown[0]],
                  version: frame?.version ?? 0,
                }}
                points={points?.X}
                labels={points?.y}
                radius={3.5}
              />
              {#if !showsOutput}
                <p class="plane-note">{neuronName(shown[0], shown[1])}</p>
              {/if}
            </div>
          </div>
          <ClassLegend
            one="class 1"
            zero="class 0"
            field={showsOutput ? 'P(class 1)' : shown[0] === 0 ? 'input value' : 'activation'}
            token={planeLook.token}
            low={fmt(planeLook.lo, shown[0] === 0 ? 1 : 0)}
            high={shown[0] > 0 && !showsOutput && activation === 'relu'
              ? '2+'
              : fmt(planeLook.hi, shown[0] === 0 ? 1 : 0)}
          />
        </div>

        <div class="net-col">
          <div class="net" use:netBox.observe style:height={`${netHeight}px`}>
            <svg width={netWidth} height={netHeight} aria-hidden="true">
              {#each { length: columns } as _, c (c)}
                <text class="col-name" x={colX(c)} y={12} text-anchor="middle">
                  {columnName(c)}
                </text>
              {/each}
              {#each edges as e (e.key)}
                <line
                  class="edge"
                  class:is-neg={e.w < 0}
                  x1={e.x1}
                  y1={e.y1}
                  x2={e.x2}
                  y2={e.y2}
                  stroke-width={edgeWidth(e.w)}
                  opacity={edgeOpacity(e.w)}
                />
              {/each}
            </svg>
            {#each sizes as n, c (c)}
              {@const style = look(c)}
              {#each { length: n } as _, j (j)}
                <button
                  type="button"
                  class="neuron"
                  class:is-shown={!showsOutput && shown[0] === c && shown[1] === j}
                  class:is-pinned={pinned !== null && pinned[0] === c && pinned[1] === j}
                  style:left={`${colX(c) - cell / 2}px`}
                  style:top={`${rowY(c, j) - cell / 2}px`}
                  style:width={`${cell}px`}
                  style:height={`${cell}px`}
                  aria-label={`Show ${neuronName(c, j)} on the plane`}
                  aria-pressed={pinned !== null && pinned[0] === c && pinned[1] === j}
                  onpointerenter={() => (hovered = [c, j])}
                  onpointerleave={() => (hovered = null)}
                  onfocus={() => (hovered = [c, j])}
                  onblur={() => (hovered = null)}
                  onclick={() => togglePin(c, j)}
                >
                  <Field
                    values={session?.gridOut[c] ?? null}
                    size={GRID}
                    lo={style.lo}
                    hi={style.hi}
                    token={style.token}
                    offset={j}
                    stride={n}
                    version={frame?.version ?? 0}
                  />
                  {#if c === 0}<span class="input-name" aria-hidden="true">x{j + 1}</span>{/if}
                </button>
              {/each}
            {/each}
          </div>
          <p class="net-note">
            Each square is one neuron's response over the plane. Lines are weights: thicker is
            larger, dashed is negative. Point at or tap a neuron to enlarge it.
          </p>
        </div>

        <div class="chart-row">
          <LossChart
            series={[
              {
                label: 'this browser',
                values: session?.trainer.losses ?? [],
                kind: 'grad',
                upToCurrent: true,
              },
              ...(isPreset && run
                ? [
                    {
                      label: 'NumPy reference run',
                      values: run.curve.loss,
                      every: run.curve.every,
                      kind: 'neutral' as const,
                      dashed: true,
                    },
                  ]
                : []),
            ]}
            current={frame?.step ?? 0}
            maxStep={maxSteps}
            height={planeBox.width < 400 ? 104 : 130}
          />
        </div>
      </div>
    {/snippet}
  </Scene>

  {#snippet readout()}
    <Readout label="loss" value={frame ? fmtLoss(frame.loss) : '–'} kind="grad" large />
    <Readout
      label="accuracy"
      value={frame && !frame.diverged ? fmtPct(frame.accuracy, 1) : '–'}
      kind="prob"
    />
    <Readout
      label="parameters"
      value={session ? String(countParameters(session.trainer.params)) : '–'}
      kind="param"
      hint={sizes.join('-')}
    />
  {/snippet}

  {#snippet controls()}
    <div class="layers" role="group" aria-label="Hidden layers">
      <span class="group-label">Hidden layers</span>
      <div class="layer-row">
        {#each hidden as n, l (l)}
          <div class="stepper">
            <button
              type="button"
              onclick={() => setNeurons(l, -1)}
              disabled={n <= 1}
              aria-label={`Hidden layer ${l + 1}: one neuron fewer`}
            >
              −
            </button>
            <output aria-label={`Neurons in hidden layer ${l + 1}`}>{n}</output>
            <button
              type="button"
              onclick={() => setNeurons(l, 1)}
              disabled={n >= MAX_NEURONS}
              aria-label={`Hidden layer ${l + 1}: one neuron more`}
            >
              +
            </button>
          </div>
        {/each}
        <div class="stepper is-layers">
          <button
            type="button"
            onclick={removeLayer}
            disabled={hidden.length === 0}
            aria-label="Remove the last hidden layer"
          >
            − layer
          </button>
          <button
            type="button"
            onclick={addLayer}
            disabled={hidden.length >= MAX_LAYERS}
            aria-label="Add a hidden layer"
          >
            + layer
          </button>
        </div>
      </div>
    </div>

    <Segmented
      label="Activation"
      value={activation}
      options={ACTIVATIONS}
      disabled={!hasHidden}
      onchange={(v) => {
        activation = v;
        restart();
      }}
    />
    <Segmented
      label="Learning rate"
      value={lr}
      options={RATES}
      onchange={(v) => {
        lr = v;
        restart();
      }}
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: grid;
    grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  @media (max-width: 52rem) {
    .layout {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  .chart-row {
    grid-column: 1 / -1;
    min-width: 0;
  }
  .plane-col,
  .net-col {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
  }
  .plane-box {
    min-width: 0;
  }
  .plane-wrap {
    position: relative;
    margin-inline: auto;
  }
  .plane-note {
    position: absolute;
    top: var(--sp-2);
    right: var(--sp-2);
    margin: 0;
    padding: 0.15rem 0.45rem;
    border-radius: var(--r-chip);
    background: var(--surface);
    border: 1px solid var(--line);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
    pointer-events: none;
  }

  .net {
    position: relative;
    min-width: 0;
  }
  .net svg {
    position: absolute;
    inset: 0;
    display: block;
  }
  .col-name {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .input-name {
    position: absolute;
    top: 2px;
    left: 2px;
    padding: 0 0.3em;
    border-radius: 2px;
    background: var(--surface);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.3;
    color: var(--text);
    opacity: 0.9;
    pointer-events: none;
  }
  .steps {
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }
  .edge {
    stroke: var(--c-param);
    stroke-linecap: round;
  }
  .edge.is-neg {
    stroke-dasharray: 2 5;
  }
  .neuron {
    position: absolute;
    padding: 0;
    border: 1px solid var(--line-strong);
    border-radius: var(--r-chip);
    background: var(--surface);
    overflow: hidden;
    cursor: pointer;
  }
  .neuron:hover,
  .neuron.is-shown {
    border-color: var(--text);
    box-shadow: 0 0 0 1px var(--text);
  }
  .neuron.is-pinned {
    box-shadow: 0 0 0 2px var(--text);
  }
  .neuron:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .net-note {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text-2);
  }

  /* Five keys must fit on one row at 360 px: tighter keys on narrow screens. */
  .dataset {
    min-width: 0;
    margin-bottom: var(--sp-4);
  }
  :global(html.is-capture) .dataset {
    display: none;
  }
  @media (max-width: 34rem) {
    .dataset :global(.key span) {
      padding-inline: 0.45rem;
    }
  }
  .layers {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    min-width: 0;
  }
  .group-label {
    color: var(--text-2);
  }
  .layer-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  .stepper {
    display: inline-flex;
    align-items: center;
    padding: 2px;
    gap: 2px;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface);
  }
  .stepper button {
    min-width: 1.75rem;
    height: 1.75rem;
    padding: 0 0.5rem;
    border: 0;
    border-radius: calc(var(--r-ctl) - 2px);
    background: transparent;
    color: var(--text-2);
    font: inherit;
    cursor: pointer;
    white-space: nowrap;
  }
  .stepper button:hover:not(:disabled) {
    color: var(--text);
    background: var(--surface-raised);
  }
  .stepper button:disabled {
    opacity: 0.35;
    cursor: default;
  }
  .stepper button:focus-visible {
    outline: var(--focus);
    outline-offset: 1px;
  }
  .stepper output {
    min-width: 1.4rem;
    text-align: center;
    color: var(--text);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
</style>
