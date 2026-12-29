<!--
  What a million tokens cost on one machine, and how fast each player reads, as the batch grows.
  The learner looks for a batch that is cheap and still fast enough.

  The speeds are the measured ones in serving.json; the price per hour is the learner's own.
  uv run python -m lessons.m12_production_and_responsibility.l01_serving.export
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Goal, LineChart, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { dollarsPerMillion, stepMs, type ServingData } from './serving';

  const LESSON = 'm12_production_and_responsibility/l01_serving';
  const START = { batch: 1, price: 0.2, busy: 1 };
  const MAX_BATCH = 32;
  /** 238 words a minute (Brysbaert, 2019), at about 4 tokens for 3 English words. */
  const READING = ((238 / 60) * 4) / 3;

  let data = $state<ServingData | null>(null);
  let batch = $state(START.batch);
  let price = $state(START.price);
  let busy = $state(START.busy);

  onMount(async () => {
    data = await loadData<ServingData>(LESSON, 'serving');
  });

  const sizes = Array.from({ length: MAX_BATCH }, (_, i) => i + 1);
  const costAt = (b: number) => (data ? dollarsPerMillion(data.measured, price, b, busy) : 0);
  const speedAt = (b: number) => (data ? 1000 / stepMs(data.measured, b) : 0);
  const cost = $derived(costAt(batch));
  const speed = $derived(speedAt(batch));
  const money = (x: number) => `$${x >= 100 ? fmt(x, 0) : fmt(x, 2)}`;

  const met = $derived(
    data !== null && price === START.price && busy === START.busy && cost < 0.5 && speed >= 15,
  );

  function reset() {
    ({ batch, price, busy } = START);
  }
</script>

<Piece
  id="cost-calculator"
  title="What a million tokens cost"
  data="real"
  prompt="Raise the batch and watch the price fall. Then let the machine sit idle."
  source="lessons/m12_production_and_responsibility/l01_serving/serving.py"
  grid={false}
  onreset={reset}
>
  <div class="charts">
    <LineChart
      label={`Dollars per million tokens for batches of 1 to 32: ${money(cost)} at a batch of ${batch}`}
      series={[
        {
          name: 'the price of a million tokens',
          kind: 'neutral',
          points: data ? sizes.map((b) => [b, costAt(b)] as const) : [],
        },
      ]}
      xLabel="batch size"
      yLabel="$ per million tokens"
      yFormat={money}
      xDomain={[1, MAX_BATCH]}
      yDomain={data ? [0, costAt(1) * 1.05] : [0, 1]}
      cursor={batch}
      legend="legend"
      height={220}
    />
    <LineChart
      label={`Tokens per second that each player gets: ${fmt(speed, 1)} at a batch of ${batch}`}
      series={[
        {
          name: 'each player gets',
          kind: 'prob',
          points: data ? sizes.map((b) => [b, speedAt(b)] as const) : [],
        },
        {
          name: 'reading speed',
          kind: 'neutral',
          dashed: true,
          points: [
            [1, READING],
            [MAX_BATCH, READING],
          ],
        },
      ]}
      xLabel="batch size"
      yLabel="tokens per second"
      yFormat={(v) => fmt(v, 0)}
      xDomain={[1, MAX_BATCH]}
      yDomain={[0, 36]}
      cursor={batch}
      legend="legend"
      height={220}
    />
  </div>

  {#snippet readout()}
    <Readout label="per million tokens" value={money(cost)} large />
    <Readout label="each player" value={`${fmt(speed, 1)} tokens/s`} kind="prob" />
    <Readout label="the machine" value={`${fmt(speed * batch, 0)} tokens/s`} />
    <Goal
      id="m12-l01-cheap-and-fast"
      {met}
      label="At $0.20 an hour and 100% busy: under $0.50 per million, with at least 15 tokens per second for each player"
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Batch size"
      bind:value={batch}
      min={1}
      max={MAX_BATCH}
      step={1}
      format={String}
    />
    <Slider
      label="Machine, $ per hour"
      bind:value={price}
      min={0.1}
      max={10}
      step={0.1}
      format={(v) => `$${fmt(v, 2)}`}
    />
    <Slider
      label="Time it is busy"
      bind:value={busy}
      min={0.05}
      max={1}
      step={0.05}
      format={(v) => fmtPct(v, 0)}
    />
  {/snippet}
</Piece>

<style>
  .charts {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr));
    gap: var(--sp-5);
  }
</style>
