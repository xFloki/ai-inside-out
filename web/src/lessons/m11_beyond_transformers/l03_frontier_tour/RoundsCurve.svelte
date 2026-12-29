<!--
  RoundsCurve: share of new mazes solved, every cell right, against the number of rounds the model
  is allowed. It trained on the smallest size only, with at most 10 rounds.

  Data: accuracy.json, written by lessons/m11_beyond_transformers/l03_frontier_tour/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece } from '@kit';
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
  const line = (side: number) => (sizes?.[side] ?? []).map((v, i) => [i + 1, v] as const);
</script>

<Piece
  id="rounds-curve"
  title="More rounds, bigger mazes"
  data="real"
  prompt="Training stopped at round 10. Compare the 21 × 21 line at round 10 and at round 60."
  source="lessons/m11_beyond_transformers/l03_frontier_tour/export.py"
  width="text"
>
  <LineChart
    label="Share of mazes solved against rounds, for three maze sizes"
    series={sizes
      ? [
          { name: '11 × 11 (trained on)', kind: 'neutral', points: line(11), dashed: true },
          { name: '15 × 15', kind: 'vector', points: line(15) },
          { name: '21 × 21', kind: 'prob', points: line(21) },
        ]
      : []}
    markers={[{ x: 10, label: 'longest in training' }]}
    xLabel="rounds"
    yLabel="mazes solved"
    yDomain={[0, 1.02]}
    xFormat={(v) => fmt(v, 0)}
    yFormat={(v) => fmtPct(v, 0)}
    height={250}
    legend="legend"
  />
</Piece>
