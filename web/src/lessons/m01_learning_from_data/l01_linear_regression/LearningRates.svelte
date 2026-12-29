<!--
  Four runs of gradient descent from the same start, with four learning rates.
  The losses come straight from the Python export (lr_sweep.json).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, LineChart, Segmented, Readout, type LineMarker, type LineSeries } from '@kit';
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

  const cap = $derived(sweep?.capped_at ?? Infinity);

  // The export stores a loss above the cap as the cap. Those points are not
  // measurements, so they are not drawn: the line stops where the run leaves the chart.
  const curves = $derived(
    runs.map((run) =>
      run.loss
        .map((loss, step) => [step, loss] as [number, number])
        .filter(([, loss]) => loss < cap),
    ),
  );

  // The chosen run is drawn as loss; the others stay as neutral context.
  const kindOf = (i: number) => (i === chosen ? ('grad' as const) : ('neutral' as const));
  const series = $derived<LineSeries[]>(
    runs
      .map((run, i) => ({
        name: `${fmt(run.lr, 2)}: ${run.label}`,
        kind: kindOf(i),
        dashed: i !== chosen,
        points: curves[i],
      }))
      // Draw the chosen run last, on top.
      .sort((a, b) => Number(a.kind === 'grad') - Number(b.kind === 'grad')),
  );

  // Every line carries its learning rate, so the runs can be told apart without color.
  // A line is named where it ends. Two runs settle on the same lowest loss and so end
  // on the same point: those are named on their way down, where they are still apart.
  const NAME_SETTLED_BELOW = 0.5;
  const names = $derived<LineMarker[]>(
    runs.map((run, i) => {
      const curve = curves[i];
      const last = curve[curve.length - 1];
      const before = curve[Math.max(0, curve.length - 2)];
      const leftChart = curve.length < run.loss.length;
      const settled = !leftChart && Math.abs(last[1] - before[1]) < 0.001 * last[1];
      const [x, y] = settled ? (curve.find(([, loss]) => loss < NAME_SETTLED_BELOW) ?? last) : last;
      const name = fmt(run.lr, 2);
      return { x, y, label: leftChart ? `${name}, off the chart` : name, kind: kindOf(i) };
    }),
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
      markers={names}
    />
  {:else}
    <p class="loading">Loading the runs…</p>
  {/if}

  {#snippet readout()}
    {#if run && sweep}
      <Readout label="learning rate" value={fmt(run.lr, 2)} />
      <Readout label="what happens" value={run.label} />
      <Readout
        label="loss after 40 steps"
        value={final >= cap ? 'over 1,000,000' : fmtAuto(final)}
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
