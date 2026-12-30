<!-- The same two rewards with four leashes, five runs each, from the export (runs.json). -->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Segmented, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  const LESSON = 'm10_reinforcement_learning/l04_write_a_reward';
  interface Row {
    reward: string;
    beta: number;
    paid_before: number;
    paid_after: number;
    good_before: number;
    good_after: number;
    good_during: number[];
  }
  const LEASHES = [
    { value: 0, label: 'none' },
    { value: 0.04, label: '0.04' },
    { value: 0.3, label: '0.3' },
    { value: 1, label: '1' },
  ] as const;
  const CHARTS = [
    { reward: 'right_offer', title: 'A leaky reward: right offer' },
    { reward: 'every_check', title: 'A careful reward: five checks' },
  ];
  let rows = $state.raw<Row[]>([]);
  let leash = $state<number>(1);
  onMount(async () => {
    rows = (await loadData<{ rows: Row[] }>(LESSON, 'runs')).rows;
  });
  const row = (reward: string) => rows.find((r) => r.reward === reward && r.beta === leash);
  const share = (r: Row | undefined) => (r ? `${fmt(100 * r.good_after, 0)}%` : '…');
  /** The chosen leash, next to no leash at all. */
  function lines(reward: string): LineSeries[] {
    return rows
      .filter((r) => r.reward === reward && (r.beta === 0 || r.beta === leash))
      .map((r) => ({
        name: r.beta === 0 ? 'no leash' : `β = ${r.beta}`,
        kind: r.beta === leash ? ('vector' as const) : ('neutral' as const),
        dashed: r.beta !== leash,
        // Each number is the average over 20 updates, drawn in the middle of them.
        points: r.good_during.map((g, i) => [20 * i + 10, g] as [number, number]),
      }));
  }
</script>

<Piece
  id="leash-curves"
  title="What a leash does to a bad reward, and to a good one"
  data="real"
  prompt="`β` = 1 is the tightest leash. Loosen it step by step. When does the leaky reward collapse, and what does the careful one do?"
  source="lessons/m10_reinforcement_learning/l04_write_a_reward/export.py"
  grid={false}
  onreset={() => (leash = 1)}
>
  <div class="charts">
    {#each CHARTS as chart (chart.reward)}
      <figure>
        <figcaption>{chart.title}</figcaption>
        <LineChart
          label={`Share of good replies during training. ${chart.title}`}
          series={lines(chart.reward)}
          xLabel="update"
          yLabel="good replies"
          xDomain={[0, 200]}
          yDomain={[0, 1]}
          height={230}
          legend="auto"
          yFormat={(v) => `${fmt(100 * v, 0)}%`}
        />
      </figure>
    {/each}
  </div>
  {#snippet readout()}
    <Readout label="leaky reward, at the end" value={share(row('right_offer'))} kind="vector" />
    <Readout label="careful reward, at the end" value={share(row('every_check'))} kind="vector" />
    <Readout
      label="before training"
      value={rows[0] ? `${fmt(100 * rows[0].good_before, 0)}%` : '…'}
    />
  {/snippet}
  {#snippet controls()}
    <Segmented label="Leash `β`" options={LEASHES} bind:value={leash} />
  {/snippet}
</Piece>

<style>
  .charts {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
    gap: var(--sp-4);
  }
  figure {
    min-width: 0;
    margin: 0;
  }
  figcaption {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
</style>
