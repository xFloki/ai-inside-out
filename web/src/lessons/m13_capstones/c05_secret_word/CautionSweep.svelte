<!--
  800 bot matches for each level of caution: how the three endings trade places as the lit
  bots hold back more. Data: stats.json, caution_sweep.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';

  interface Row {
    caution: number;
    lit_win: number;
    unlit_steal: number;
    unlit_escape: number;
  }
  let rows = $state.raw<Row[]>([]);
  let caution = $state(0);
  onMount(async () => {
    rows = (await loadData<{ caution_sweep: Row[] }>('m13_capstones/c05_secret_word', 'stats'))
      .caution_sweep;
  });
  const near = $derived(
    rows.reduce<Row | null>(
      (best, row) =>
        !best || Math.abs(row.caution - caution) < Math.abs(best.caution - caution) ? row : best,
      null,
    ),
  );
  const line = (key: 'lit_win' | 'unlit_steal' | 'unlit_escape') =>
    rows.map((row) => [row.caution, row[key]] as const);
</script>

<Piece
  id="unlit-caution"
  title="How careful should the lit be?"
  data="real"
  prompt="Drag the caution up and watch the unlit’s right guesses dry up."
  source="lessons/m13_capstones/c05_secret_word/export.py"
  width="text"
  grid={false}
  onreset={() => (caution = 0)}
>
  <LineChart
    label="Share of 800 bot matches that end each way, by caution of the lit bots"
    series={[
      { name: 'lit win', kind: 'prob', points: line('lit_win') },
      { name: 'unlit guesses it', kind: 'token', points: line('unlit_steal') },
      { name: 'unlit escapes', kind: 'neutral', points: line('unlit_escape'), dashed: true },
    ]}
    xLabel="caution"
    yLabel="share of matches"
    yDomain={[0, 0.6]}
    cursor={near?.caution ?? 0}
  />
  {#snippet readout()}
    <Readout label="lit win" value={fmtPct(near?.lit_win ?? 0, 0)} kind="prob" />
    <Readout label="unlit guesses it" value={fmtPct(near?.unlit_steal ?? 0, 0)} kind="token" />
    <Readout label="unlit escapes" value={fmtPct(near?.unlit_escape ?? 0, 0)} kind="neutral" />
  {/snippet}
  {#snippet controls()}
    <Slider label="Caution" min={0} max={1} step={0.1} bind:value={caution} />
  {/snippet}
</Piece>
