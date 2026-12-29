<!--
  Accuracy of a linear probe for "is the subject plural?" after every block,
  next to the same probe trained on shuffled labels.

  Data: probe.json from lessons/m05_llms/l09_interpretability/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Toggle, Readout, LineChart, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, type ProbeData } from './lens';

  let probe = $state.raw<ProbeData | null>(null);
  let control = $state(false);

  onMount(async () => {
    probe = await loadData<ProbeData>(LESSON, 'probe');
  });

  const line = (ys: readonly number[]) => ys.map((y, x) => [x, y] as [number, number]);
  const series = $derived<LineSeries[]>(
    probe
      ? [
          { name: 'real labels', kind: 'vector', points: line(probe.real) },
          {
            name: 'coin toss',
            kind: 'neutral' as const,
            points: [
              [0, 0.5],
              [12, 0.5],
            ],
          },
          ...(control
            ? [
                {
                  name: 'shuffled labels',
                  kind: 'neutral' as const,
                  dashed: true,
                  points: line(probe.control),
                },
              ]
            : []),
        ]
      : [],
  );
</script>

<Piece
  id="probe-chart"
  title="Can a straight cut find the plural?"
  data="real"
  prompt="Read where the line reaches 100%. Then turn on the control and see what a probe scores on made-up labels."
  source="lessons/m05_llms/l09_interpretability/export.py"
  width="text"
  grid={false}
  onreset={() => (control = false)}
>
  {#if probe}
    <LineChart
      label="Accuracy of the probe on held-out sentences, by block"
      {series}
      xLabel="after block (0 = embeddings)"
      yLabel="accuracy on 100 new sentences"
      xDomain={[-0.4, 12.4]}
      yDomain={[0, 1.06]}
      yFormat={(v) => fmtPct(v, 0)}
      xTicks={[0, 2, 4, 6, 8, 10, 12]}
      height={240}
      showPoints
      legend="legend"
    />
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    {#if probe}
      <Readout label="embeddings" value={fmtPct(probe.real[0], 0)} kind="vector" />
      <Readout label="after block 1" value={fmtPct(probe.real[1], 0)} kind="vector" />
      <Readout label="after block 3" value={fmtPct(probe.real[3], 0)} kind="vector" />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Toggle label="Control: shuffled labels" bind:checked={control} />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 240px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
