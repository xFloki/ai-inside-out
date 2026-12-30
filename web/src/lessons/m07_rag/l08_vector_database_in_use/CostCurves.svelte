<!--
  CostCurves: what a condition, or deleted rows, cost on 10,000 real vectors: recall or distances
  for three ways of doing it. Every number was measured by benchmark.py.

    <CostCurves client:visible view="filters" />
    <CostCurves client:visible view="deletions" />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { LineChart, Piece, Segmented, type LineSeries } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import { LESSON, SOURCE_DIR, type Cost, type CostsFile } from './filtered';

  interface Props {
    /** Which experiment: a condition that gets rarer, or a growing part of deleted rows. */
    view: 'filters' | 'deletions';
  }
  const { view }: Props = $props();

  let costs = $state<CostsFile | null>(null);
  let failed = $state('');
  let count = $state<'recall' | 'distances'>('recall');

  onMount(() => {
    loadData<CostsFile>(LESSON, 'costs')
      .then((data) => (costs = data))
      .catch((error: Error) => (failed = error.message));
  });

  const line = (
    name: string,
    kind: LineSeries['kind'],
    points: [number, Cost][],
    dashed: LineSeries['dashed'] = false,
  ): LineSeries => ({
    name,
    kind,
    dashed,
    points: points
      .map(([at, cost]): [number, number] => [at, cost[count]])
      .sort((a, b) => a[0] - b[0]),
  });

  const series = $derived.by((): LineSeries[] => {
    if (!costs) return [];
    if (view === 'filters') {
      const of = (way: 'after' | 'inside' | 'scan') =>
        costs!.filters.map((row): [number, Cost] => [(100 * row.matching) / costs!.n, row[way]]);
      return [
        line('after the search', 'grad', of('after')),
        line('during it', 'vector', of('inside')),
        line('before it', 'neutral', of('scan'), true),
      ];
    }
    const of = (way: 'marked' | 'cut' | 'rebuilt') =>
      costs!.deletions.map((row): [number, Cost] => [100 * row.deleted, row[way]]);
    return [
      line('cut out', 'grad', of('cut')),
      line('marked', 'vector', of('marked')),
      line('rebuilt', 'neutral', of('rebuilt'), true),
    ];
  });
</script>

<Piece
  id={view === 'filters' ? 'filter-costs' : 'deletion-costs'}
  title={view === 'filters'
    ? 'A condition, on 10,000 real vectors'
    : 'Deleted rows, on the same vectors'}
  data="real"
  grid={false}
  width="text"
  prompt={view === 'filters'
    ? 'Switch to Distances, then find where “before it” starts to need fewer distances than “during it”.'
    : 'Two of the three keep their recall. Switch to Distances to see what each one pays.'}
  source={`${SOURCE_DIR}/benchmark.py`}
  onreset={() => (count = 'recall')}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !costs}
    <p class="status">Loading the measurements…</p>
  {:else}
    <LineChart
      {series}
      label={`${count === 'recall' ? 'Recall at 10' : 'Distances per query'} against the percentage of rows ${view === 'filters' ? 'that match' : 'deleted'}`}
      xLabel={view === 'filters' ? '% of rows that match' : '% of rows deleted'}
      yLabel={count === 'recall' ? 'recall@10' : 'distances per query'}
      logX={view === 'filters'}
      yDomain={count === 'recall' ? [0, 1] : [0, view === 'filters' ? 12_000 : 5_000]}
      xFormat={(v) => `${Number(v.toFixed(1))}%`}
      yFormat={(v) => (count === 'recall' ? fmt(v, 2) : fmtCount(v))}
      showPoints
      height={300}
      legend="auto"
    />
  {/if}
  {#snippet controls()}
    <Segmented
      label="Show"
      bind:value={count}
      options={[
        { value: 'recall', label: 'Recall' },
        { value: 'distances', label: 'Distances' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    color: var(--text-2);
    font-size: var(--fs-00);
  }
</style>
