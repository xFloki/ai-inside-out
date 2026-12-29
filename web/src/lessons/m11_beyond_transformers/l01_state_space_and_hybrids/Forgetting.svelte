<!--
  Forgetting: how often each model names the right key, against the number of events since it was
  picked up.

  Data: tracker.json, written by lessons/m11_beyond_transformers/l01_state_space_and_hybrids/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type Tracker } from './types';

  let data = $state<Tracker | null>(null);
  onMount(async () => {
    data = await loadData<Tracker>(LESSON, 'tracker');
  });
  const line = (values: number[]) => values.map((v, i) => [i, v] as const);
</script>

<Piece
  id="forgetting"
  title="How long a key stays in memory"
  data="real"
  prompt="Read the plain model's line at 20 events, and then at 40."
  source="lessons/m11_beyond_transformers/l01_state_space_and_hybrids/experiment.py"
  width="text"
>
  <LineChart
    label="Share of right answers against events since the key, for the plain and the selective model"
    series={data
      ? [
          {
            name: 'selective',
            kind: 'vector',
            points: line(data.models.selective.accuracy_by_age),
          },
          {
            name: 'plain',
            kind: 'neutral',
            dashed: true,
            points: line(data.models.plain.accuracy_by_age),
          },
        ]
      : []}
    xLabel="events since the key was picked up"
    yLabel="right answers"
    yDomain={[0, 1.02]}
    xFormat={(v) => fmt(v, 0)}
    yFormat={(v) => fmtPct(v, 0)}
    height={240}
    legend="legend"
  />
</Piece>
