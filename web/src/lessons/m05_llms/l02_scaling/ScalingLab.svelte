<!--
  Scaling laws, measured: seven model sizes trained at four compute budgets.

  "By size" draws the held-out loss against model size for every budget, with the chosen budget
  in color and the bottom of its curve marked. "The law" draws the best loss of each budget
  against the budget, with a power law fitted on the three smaller budgets and extended to the
  largest, so the learner can see whether it predicted the run it never saw.
  Everything is read from scaling.json, written by lessons/m05_llms/l02_scaling/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, LineChart, Segmented } from '@kit';
  import type { LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import {
    LESSON,
    powerLaw,
    runsAt,
    sci,
    type Scaling,
  } from '@lessons/m05_llms/l02_scaling/scaling';

  type View = 'size' | 'law';

  let data = $state<Scaling | null>(null);
  let budgetIndex = $state(1);
  let view = $state<View>('size');

  onMount(async () => {
    data = await loadData<Scaling>(LESSON, 'scaling');
  });

  const budgets = $derived(data ? data.summary.best.map((b) => b.budget) : []);
  const budget = $derived(budgets[budgetIndex] ?? 0);
  const best = $derived(data?.summary.best[budgetIndex]);
  const largest = $derived(data?.summary.best[data.summary.best.length - 1]);
  const predicted = $derived(data && largest ? powerLaw(data.summary.loss_law, largest.budget) : 0);

  const sizeSeries = $derived<LineSeries[]>(
    data
      ? budgets.map((b, i) => ({
          name: sci(b),
          kind: i === budgetIndex ? 'grad' : 'neutral',
          dashed: i === budgetIndex ? false : 'dotted',
          points: runsAt(data!.runs, b).map((r) => [r.params, r.val_loss] as [number, number]),
        }))
      : [],
  );

  const lawLine = $derived<LineSeries[]>(
    data
      ? [
          {
            name: 'law fitted on the three smaller budgets',
            kind: 'neutral',
            dashed: true,
            points: [budgets[0], budgets[budgets.length - 1]].map(
              (b) => [b, powerLaw(data!.summary.loss_law, b)] as [number, number],
            ),
          },
          {
            name: 'bottom of each curve',
            kind: 'grad',
            points: data.summary.best.map((b) => [b.budget, b.best_loss] as [number, number]),
          },
        ]
      : [],
  );

  function reset() {
    budgetIndex = 1;
    view = 'size';
  }
</script>

<Piece
  id="scaling-lab"
  title="How large a model, for a fixed budget?"
  data="real"
  prompt="Step through the budgets and watch the bottom of the curve move to larger models, then open The law to see those bottoms on one line."
  source="lessons/m05_llms/l02_scaling/scaling.py"
  grid={false}
  onreset={reset}
>
  {#if !data || !best || !largest}
    <p class="loading">Loading 25 training runs…</p>
  {:else if view === 'size'}
    <LineChart
      label={`Loss on unseen text against model size, one line per compute budget. At ${sci(budget)} FLOPs the best size is about ${fmtCount(Math.round(best.best_params))} parameters.`}
      series={sizeSeries}
      xLabel="parameters"
      yLabel="loss on unseen text"
      logX
      showPoints
      height={330}
      xFormat={(v) => fmtCount(Math.round(v))}
      markers={[{ x: best.best_params, label: 'best size', kind: 'param' }]}
    />
  {:else}
    <LineChart
      label={`The best loss of each budget against the budget, on log scales. A power law fitted on the three smaller budgets predicts ${fmt(predicted)} at ${sci(largest.budget)} FLOPs; the runs reached ${fmt(largest.best_loss)}.`}
      series={lawLine}
      xLabel="compute budget, FLOPs"
      yLabel="best loss"
      logX
      logY
      showPoints
      height={330}
      yDomain={[1.55, 2.1]}
      cursor={budget}
      xFormat={sci}
      markers={[
        {
          x: largest.budget,
          y: predicted,
          label: `predicted ${fmt(predicted)}`,
          kind: 'neutral',
        },
      ]}
    />
  {/if}

  {#snippet readout()}
    {#if data && best}
      <Readout label="budget" value={`${sci(budget)} FLOPs`} />
      <Readout
        label="best size"
        value={fmtCount(Math.round(best.best_params))}
        hint="parameters"
        kind="param"
      />
      <Readout
        label="tokens per parameter"
        value={fmt(best.best_tokens_per_param, 0)}
        hint="at the best size"
        kind="token"
      />
      <Readout label="best loss" value={fmt(best.best_loss)} kind="grad" />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Compute budget"
      options={budgets.map((b, i) => ({ value: i, label: sci(b) }))}
      bind:value={budgetIndex}
    />
    <Segmented
      label="View"
      options={[
        { value: 'size', label: 'By size' },
        { value: 'law', label: 'The law' },
      ]}
      bind:value={view}
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 200px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
