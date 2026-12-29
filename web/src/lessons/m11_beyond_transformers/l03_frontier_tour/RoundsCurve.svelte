<!--
  RoundsCurve: share of new mazes solved, every cell right, against the number of rounds the model
  is allowed. It trained on the smallest size only, with at most 10 rounds.

  Data: accuracy.json, written by lessons/m11_beyond_transformers/l03_frontier_tour/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';

  let sizes = $state<Record<string, number[]> | null>(null);
  onMount(async () => {
    const data = await loadData<{ sizes: Record<string, number[]> }>(
      'm11_beyond_transformers/l03_frontier_tour',
      'accuracy',
    );
    sizes = data.sizes;
  });
  const START = 10;
  let rounds = $state(START);
  /** Drawn up to the slider, so the reader sees what more rounds bring by asking for them. */
  const line = (side: number) =>
    (sizes?.[side] ?? []).slice(0, rounds).map((v, i) => [i + 1, v] as const);
  const solved = (side: number) => (sizes ? fmtPct(sizes[side][rounds - 1], 0) : '–');
</script>

<Piece
  id="rounds-curve"
  title="More rounds, bigger mazes"
  data="real"
  prompt="Training never went past round 10. Drag on to 60. Which mazes gain the most?"
  source="lessons/m11_beyond_transformers/l03_frontier_tour/export.py"
  width="text"
  onreset={() => (rounds = START)}
  grid={false}
>
  <LineChart
    label="Share of mazes solved against rounds, for three maze sizes"
    series={sizes
      ? [
          { name: '11 × 11 (trained on)', kind: 'neutral', points: line(11), dashed: true },
          { name: '15 × 15', kind: 'prob', points: line(15), dashed: 'dotted' },
          { name: '21 × 21', kind: 'prob', points: line(21) },
        ]
      : []}
    markers={[{ x: 10, label: 'longest in training' }]}
    xLabel="rounds"
    yLabel="mazes solved"
    xDomain={[0, 60]}
    yDomain={[0, 1.02]}
    xFormat={(v) => fmt(v, 0)}
    yFormat={(v) => fmtPct(v, 0)}
    height={250}
    legend="legend"
  />
  {#snippet readout()}
    <Readout label="11 × 11" value={solved(11)} kind="neutral" />
    <Readout label="15 × 15" value={solved(15)} kind="prob" />
    <Readout label="21 × 21" value={solved(21)} kind="prob" />
  {/snippet}
  {#snippet controls()}
    <Slider
      label="Rounds"
      bind:value={rounds}
      min={1}
      max={60}
      step={1}
      format={String}
      width="16rem"
    />
  {/snippet}
</Piece>
