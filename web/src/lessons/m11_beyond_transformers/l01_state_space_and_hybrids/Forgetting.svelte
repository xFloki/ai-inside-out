<!--
  Forgetting: how often each model names the right key, against the number of events since it was
  picked up.

  Data: tracker.json, written by lessons/m11_beyond_transformers/l01_state_space_and_hybrids/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, type Tracker } from './types';

  let data = $state<Tracker | null>(null);
  onMount(async () => {
    data = await loadData<Tracker>(LESSON, 'tracker');
  });
  const START = 20;
  let age = $state(START);
  /** The curves are drawn up to the slider, so the reader sees the end by going there. */
  const line = (values: number[]) => values.slice(0, age + 1).map((v, i) => [i, v] as const);
  const at = (name: 'plain' | 'selective') =>
    data ? fmtPct(data.models[name].accuracy_by_age[age], 0) : '–';
</script>

<Piece
  id="forgetting"
  title="How long a key stays in memory"
  data="real"
  prompt="Drag the wait to 40 events. When does the plain model start to fall?"
  source="lessons/m11_beyond_transformers/l01_state_space_and_hybrids/experiment.py"
  width="text"
  onreset={() => (age = START)}
  grid={false}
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
    xDomain={[0, 40]}
    yDomain={[0, 1.02]}
    cursor={age}
    xFormat={(v) => fmt(v, 0)}
    yFormat={(v) => fmtPct(v, 0)}
    height={240}
    legend="legend"
  />
  {#snippet readout()}
    <Readout label="selective" value={at('selective')} kind="vector" />
    <Readout label="plain" value={at('plain')} kind="neutral" />
  {/snippet}
  {#snippet controls()}
    <Slider
      label="Events since the key"
      bind:value={age}
      min={0}
      max={40}
      step={1}
      format={String}
      width="16rem"
    />
  {/snippet}
</Piece>
