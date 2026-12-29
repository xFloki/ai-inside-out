<!--
  SpeedChart: measured time to produce one more token, with and without the cache.

  Data: measured.json. Recorded once by lessons/m04_transformer/l07_modern_variants/measure.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Segmented } from '@kit';
  import { loadData } from '@core/data';

  interface Row {
    length: number;
    without_ms: number;
    with_ms: number;
  }
  type Scale = 'linear' | 'logarithmic';
  let rows = $state<Row[]>([]);
  let scale = $state<Scale>('logarithmic');
  const ms = (v: number) => Number(v.toPrecision(3)).toLocaleString('en-US');
  onMount(async () => {
    rows = (await loadData<{ rows: Row[] }>('m04_transformer/l07_modern_variants', 'measured'))
      .rows;
  });
</script>

<Piece
  id="cache-speed"
  title="One more token, on the clock"
  data="real"
  prompt="Switch the scale to linear. What happens to the line of the cache?"
  source="lessons/m04_transformer/l07_modern_variants/measure.py"
  width="text"
  onreset={() => (scale = 'logarithmic')}
  grid={false}
>
  <LineChart
    label="Milliseconds to produce one token against the length of the text, with and without a cache"
    series={rows.length
      ? [
          {
            name: 'without a cache',
            kind: 'neutral',
            dashed: true,
            points: rows.map((r) => [r.length, r.without_ms] as const),
          },
          {
            name: 'with a cache',
            kind: 'vector',
            points: rows.map((r) => [r.length, r.with_ms] as const),
          },
        ]
      : []}
    xLabel="tokens in the text"
    yLabel="milliseconds"
    xDomain={[0, 520]}
    logY={scale === 'logarithmic'}
    yFormat={ms}
    height={250}
    showPoints
    legend="legend"
  />
  {#snippet controls()}
    <Segmented
      label="Scale of the time axis"
      options={['linear', 'logarithmic']}
      bind:value={scale}
    />
  {/snippet}
</Piece>
