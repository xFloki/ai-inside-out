<!--
  PositionExperiment: accuracy during training of four tiny attention models on a task that
  needs word order ("output the previous token"), one per way of handling position.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Readout, kindVar, type ColorKind } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, type ExperimentFile } from './position';

  const STYLE: Record<string, { label: string; kind: ColorKind; dash?: string }> = {
    none: { label: 'no position information', kind: 'neutral' },
    sinusoidal: { label: 'sinusoidal', kind: 'vector' },
    learned: { label: 'learned table', kind: 'param' },
    rope: { label: 'RoPE', kind: 'attention' },
  };

  let file = $state<ExperimentFile | null>(null);
  let failed = $state('');
  let index = $state(24);

  onMount(() => {
    loadData<ExperimentFile>(LESSON, 'experiment')
      .then((data) => {
        file = data;
        index = data.runs[0].steps.length - 1;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const steps = $derived(file ? file.runs[0].steps : [0, 1]);
  const maxStep = $derived(steps[steps.length - 1]);

  const W = 640;
  const H = 280;
  const PAD = { l: 44, r: 16, t: 14, b: 34 };
  const x = (step: number) => PAD.l + (step / maxStep) * (W - PAD.l - PAD.r);
  const y = (accuracy: number) => PAD.t + (1 - accuracy) * (H - PAD.t - PAD.b);
  const line = (run: ExperimentFile['runs'][number]) =>
    run.accuracy
      .map((a, i) => `${i ? 'L' : 'M'}${x(run.steps[i]).toFixed(1)},${y(a).toFixed(1)}`)
      .join('');

  function move(event: PointerEvent) {
    const box = (event.currentTarget as SVGElement).getBoundingClientRect();
    const step = (((event.clientX - box.left) / box.width) * W - PAD.l) / (W - PAD.l - PAD.r);
    index = Math.round(Math.min(1, Math.max(0, step)) * (steps.length - 1));
  }
</script>

<Piece
  id="position-experiment"
  title="Same model, four ways to handle position"
  data="real"
  width="text"
  prompt="Drag the training step from 0 to 600. Which model never learns the task, and which learns it first?"
  source="lessons/m04_transformer/l03_position/experiment.py"
  onreset={() => (index = steps.length - 1)}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <svg
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Accuracy on fresh sequences while training, one line per way of handling position"
      onpointermove={move}
    >
      {#each [0, 0.25, 0.5, 0.75, 1] as tick (tick)}
        <line x1={PAD.l} x2={W - PAD.r} y1={y(tick)} y2={y(tick)} stroke="var(--grid-strong)" />
        <text class="tick" x={PAD.l - 8} y={y(tick) + 4} text-anchor="end">{tick * 100}%</text>
      {/each}
      {#each [0, 200, 400, 600] as tick (tick)}
        <text class="tick" x={x(tick)} y={H - 12} text-anchor="middle">{tick}</text>
      {/each}
      <text class="tick" x={x(300)} y={H - 12} text-anchor="middle">training steps</text>
      <line
        x1={x(steps[index])}
        x2={x(steps[index])}
        y1={PAD.t}
        y2={H - PAD.b}
        stroke="var(--text-3)"
        stroke-dasharray="2 3"
      />
      {#each file.runs as run (run.scheme)}
        <path
          d={line(run)}
          fill="none"
          stroke={kindVar(STYLE[run.scheme].kind)}
          stroke-width="2"
          stroke-linejoin="round"
        />
      {/each}
      {#each file.runs as run (run.scheme)}
        <circle
          cx={x(steps[index])}
          cy={y(run.accuracy[index])}
          r="4.5"
          fill={kindVar(STYLE[run.scheme].kind)}
          stroke="var(--surface)"
          stroke-width="2"
        />
      {/each}
      <text class="direct" x={x(600) - 4} y={y(file.runs[0].accuracy[24]) - 9} text-anchor="end">
        no position information
      </text>
    </svg>
    <p class="task">
      Task: {file.task}, on random sequences of {file.n_tokens} tokens from a vocabulary of {file.vocab}.
      One attention layer, no mask.
    </p>
  {/if}

  {#snippet readout()}
    {#if file}
      {#each file.runs as run (run.scheme)}
        <Readout
          label={STYLE[run.scheme].label}
          value={fmtPct(run.accuracy[index], 0)}
          kind={STYLE[run.scheme].kind}
        />
      {/each}
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Training step"
      value={steps[index]}
      min={0}
      max={maxStep}
      step={steps[1] - steps[0]}
      format={(v) => String(v)}
      width="16rem"
      oninput={(v) => (index = Math.round(v / (steps[1] - steps[0])))}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  svg {
    display: block;
    width: 100%;
    height: auto;
    cursor: crosshair;
  }
  .tick {
    font-size: 11px;
    fill: var(--text-3);
  }
  .direct {
    font-size: 11px;
    fill: var(--text-2);
  }
  .task {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-3);
  }
</style>
