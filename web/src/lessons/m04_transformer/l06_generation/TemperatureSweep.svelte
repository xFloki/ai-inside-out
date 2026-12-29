<!--
  One prompt, nine temperatures, measured. Two ways generated text goes wrong, on one
  chart: it loops (low temperature) or it stops being made of words (high temperature).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type Sweep } from './types';

  let sweep = $state<Sweep | null>(null);
  let failure = $state<string | null>(null);
  let index = $state(5);

  const rows = $derived(sweep?.rows ?? []);
  const row = $derived(rows[Math.min(index, rows.length - 1)]);

  /** Hovering or dragging on the chart selects the nearest measured temperature. */
  function pick(x: number | null) {
    if (x === null || rows.length === 0) return;
    let best = 0;
    rows.forEach((r, i) => {
      if (Math.abs(r.temperature - x) < Math.abs(rows[best].temperature - x)) best = i;
    });
    index = best;
  }

  onMount(() => {
    loadData<Sweep>(LESSON, 'sweep')
      .then((loaded) => (sweep = loaded))
      .catch((error) => (failure = String(error)));
  });
</script>

<Piece
  id="temperature-sweep"
  title="The same prompt at nine temperatures"
  data="real"
  prompt="Drag the temperature from 0 to 2 and read the text at each stop."
  source="lessons/m04_transformer/l06_generation/export.py"
  onreset={() => (index = 5)}
>
  {#if failure}
    <p class="status">Could not load the measurements: {failure}</p>
  {:else if !sweep || !row}
    <p class="status">Loading the measurements…</p>
  {:else}
    <div class="sweep">
      <div class="chart">
        <LineChart
          series={[
            {
              name: 'words that exist in Shakespeare',
              kind: 'token',
              points: rows.map((r) => [r.temperature, r.real_word_rate] as const),
            },
            {
              name: 'text that repeats itself',
              kind: 'neutral',
              dashed: true,
              points: rows.map((r) => [r.temperature, r.repeat_rate] as const),
            },
          ]}
          label="Share of real words and share of repeated text against temperature"
          xLabel="temperature"
          xDomain={[-0.06, 2.06]}
          yDomain={[-0.03, 1.03]}
          yFormat={(v) => fmtPct(v, 0)}
          xFormat={(v) => fmt(v, 1)}
          height={210}
          cursor={row.temperature}
          oncursor={pick}
          showPoints
          legend="legend"
        />
      </div>
      <div class="text-side">
        <p class="note">The first {row.text.length} of the 600 characters measured</p>
        <div class="sample"><span class="prompt">{sweep.prompt}</span>{row.text}</div>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if row}
      <Readout label="temperature" value={fmt(row.temperature, 1)} />
      <Readout label="real words" value={fmtPct(row.real_word_rate, 0)} kind="token" />
      <Readout label="repeated text" value={fmtPct(row.repeat_rate, 0)} />
      <Readout
        label="uncertainty per character"
        value={`${fmt(row.entropy_bits, 2)} bits`}
        kind="prob"
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if rows.length}
      <Slider
        label="Temperature"
        bind:value={index}
        min={0}
        max={rows.length - 1}
        step={1}
        kind="prob"
        format={(i) => fmt(rows[i]?.temperature ?? 0, 1)}
        width="18rem"
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) var(--sp-4);
    text-align: center;
    color: var(--text-2);
  }
  .sweep {
    display: grid;
    grid-template-columns: minmax(0, 4fr) minmax(0, 5fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .chart {
    display: grid;
    gap: var(--sp-2);
    min-width: 0;
  }
  .text-side {
    min-width: 0;
  }
  .note {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .sample {
    min-height: 12rem;
    padding: var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: 0.8125rem;
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .prompt {
    color: var(--c-token);
  }
  @media (max-width: 44rem) {
    .sweep {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
