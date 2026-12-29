<!--
  Four runs of gradient descent from the same start, with four learning rates.
  The losses come straight from the Python export (lr_sweep.json).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, LineChart, Segmented, Readout, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtAuto } from '@core/format';

  const LESSON = 'm01_learning_from_data/l01_linear_regression';

  interface Sweep {
    steps: number;
    capped_at: number;
    runs: { lr: number; label: string; loss: number[] }[];
  }

  let sweep = $state<Sweep | null>(null);
  let chosen = $state(1);

  onMount(async () => {
    sweep = await loadData<Sweep>(LESSON, 'lr_sweep');
  });

  const runs = $derived(sweep?.runs ?? []);
  const options = $derived(runs.map((run, i) => ({ value: i, label: fmt(run.lr, 2) })));

  // The chosen run is drawn as loss; the others stay as neutral context.
  const series = $derived<LineSeries[]>(
    runs
      .map((run, i) => ({
        name: `${fmt(run.lr, 2)}: ${run.label}`,
        kind: i === chosen ? ('grad' as const) : ('neutral' as const),
        dashed: i !== chosen,
        points: run.loss.map((loss, step) => [step, loss] as [number, number]),
      }))
      // Draw the chosen run last, on top.
      .sort((a, b) => Number(a.kind === 'grad') - Number(b.kind === 'grad')),
  );
  const run = $derived(runs[chosen]);
  const final = $derived(run ? run.loss[run.loss.length - 1] : 0);
</script>

<Piece
  id="learning-rates"
  title="Same start, four learning rates"
  data="real"
  prompt="Pick each learning rate and compare where the loss is after 40 steps."
  source="lessons/m01_learning_from_data/l01_linear_regression/export.py"
  width="text"
  grid={false}
  onreset={() => (chosen = 1)}
>
  {#if sweep}
    <LineChart
      label="Loss over 40 steps of gradient descent for four learning rates, on a logarithmic axis"
      {series}
      xLabel="step"
      yLabel="loss (log scale)"
      logY
      yDomain={[0.05, sweep.capped_at]}
      height={280}
      legend="none"
    />
  {:else}
    <p class="loading">Loading the runs…</p>
  {/if}

  {#snippet readout()}
    {#if run && sweep}
      <Readout label="learning rate" value={fmt(run.lr, 2)} kind="param" />
      <Readout label="what happens" value={run.label} />
      <Readout
        label="loss after 40 steps"
        value={final >= sweep.capped_at ? 'over 1,000,000' : fmtAuto(final)}
        kind="grad"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented label="Learning rate" bind:value={chosen} {options} />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 280px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
