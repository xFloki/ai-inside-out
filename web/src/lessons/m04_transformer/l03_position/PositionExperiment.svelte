<!--
  PositionExperiment: accuracy during training of four tiny attention models on a task that
  needs word order ("output the previous token"), one per way of handling position.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Readout, LineChart, type ColorKind } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, type ExperimentFile } from './position';

  const STYLE: Record<string, { label: string; kind: ColorKind }> = {
    none: { label: 'no position information', kind: 'neutral' },
    sinusoidal: { label: 'sinusoidal', kind: 'vector' },
    learned: { label: 'learned table', kind: 'param' },
    rope: { label: 'RoPE', kind: 'attention' },
  };

  let file = $state<ExperimentFile | null>(null);
  let failed = $state('');
  let index = $state(0);

  onMount(() => {
    loadData<ExperimentFile>(LESSON, 'experiment')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const steps = $derived(file ? file.runs[0].steps : [0, 1]);
  const maxStep = $derived(steps[steps.length - 1]);

  // One line per way of handling position, as [training step, accuracy] points. The lines grow with the
  // cursor, so that the outcome is not on screen before the learner drags to it.
  const series = $derived(
    file
      ? file.runs.map((run) => ({
          name: STYLE[run.scheme].label,
          kind: STYLE[run.scheme].kind,
          points: run.steps.slice(0, index + 1).map((step, i) => [step, run.accuracy[i]] as const),
        }))
      : [],
  );

  /** The recorded step nearest to an x position on the chart. */
  function nearest(x: number): number {
    const gap = steps[1] - steps[0];
    return Math.round(Math.min(maxStep, Math.max(0, x)) / gap);
  }
</script>

<Piece
  id="position-experiment"
  title="Same model, four ways to handle position"
  data="real"
  grid={false}
  width="text"
  prompt="Drag the training step forward. Which model never learns the task, and which learns it first?"
  source="lessons/m04_transformer/l03_position/experiment.py"
  onreset={() => (index = 0)}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <LineChart
      label="Accuracy on fresh sequences while training, one line per way of handling position"
      {series}
      xLabel="training steps"
      yLabel="accuracy on fresh sequences"
      xDomain={[0, maxStep]}
      yDomain={[0, 1]}
      yFormat={(v) => fmtPct(v, 0)}
      xFormat={(v) => String(Math.round(v))}
      height={270}
      cursor={steps[index]}
      oncursor={(x) => {
        if (x !== null) index = nearest(x);
      }}
      legend="legend"
    />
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
  .task {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    line-height: 1.5;
    color: var(--text-3);
  }
</style>
