<!--
  SpeedChart: measured time to produce one more token, with and without the cache.

  Data: measured.json. Recorded once by lessons/m04_transformer/l07_modern_variants/measure.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece } from '@kit';
  import { loadData } from '@core/data';
  import { fmtAuto } from '@core/format';

  interface Row {
    length: number;
    without_ms: number;
    with_ms: number;
  }
  let rows = $state<Row[]>([]);
  onMount(async () => {
    rows = (await loadData<{ rows: Row[] }>('m04_transformer/l07_modern_variants', 'measured'))
      .rows;
  });
</script>

<Piece
  id="cache-speed"
  title="One more token, on the clock"
  data="real"
  prompt="Follow both lines from 8 tokens to 512. The vertical axis is logarithmic."
  source="lessons/m04_transformer/l07_modern_variants/measure.py"
  width="text"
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
    logY
    yFormat={fmtAuto}
    height={250}
    showPoints
    legend="legend"
  />
</Piece>
