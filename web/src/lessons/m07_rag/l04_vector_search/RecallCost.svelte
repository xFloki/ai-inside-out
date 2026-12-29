<!--
  RecallCost: the benchmark of the lesson as three small charts. The same from-scratch indexes,
  run on 10,000 real sentence embeddings (384 dimensions) with 200 held-out queries.

    <RecallCost client:visible />

  Every number comes from benchmark.json (benchmark.py). Cost is counted in distance
  computations, never in seconds, so the curves are the same on every machine.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, LineChart, Readout, type LineSeries, type LineMarker } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import { LESSON, SOURCE_DIR, type BenchmarkFile } from './search';

  type View = 'speed' | 'memory' | 'growth';

  let bench = $state<BenchmarkFile | null>(null);
  let failed = $state('');
  let view = $state<View>('speed');

  onMount(() => {
    loadData<BenchmarkFile>(LESSON, 'benchmark')
      .then((data) => (bench = data))
      .catch((error: Error) => (failed = error.message));
  });

  const speed = $derived.by((): LineSeries[] => {
    if (!bench) return [];
    const hnsw = [...bench.hnsw].sort((a, b) => b.M - a.M);
    return [
      {
        name: 'IVF',
        kind: 'neutral',
        points: bench.ivf.curve.map((p) => [p.distance_computations, p.recall] as const),
      },
      ...hnsw.map((index, i): LineSeries => ({
        name: `HNSW, M = ${index.M}`,
        kind: 'vector',
        dashed: i > 0,
        points: index.curve.map((p) => [p.distance_computations, p.recall] as const),
      })),
    ];
  });
  const speedMarkers = $derived<LineMarker[]>(
    bench ? [{ x: bench.exact.distance_computations, label: 'brute force', kind: 'neutral' }] : [],
  );

  const memory = $derived<LineSeries[]>(
    bench
      ? [
          {
            name: `top ${bench.pq.rerank_depth} reranked`,
            kind: 'vector',
            points: bench.pq.curve.map((p) => [p.bytes_per_vector, p.recall_reranked] as const),
          },
          {
            name: 'codes only',
            kind: 'vector',
            dashed: true,
            points: bench.pq.curve.map((p) => [p.bytes_per_vector, p.recall] as const),
          },
        ]
      : [],
  );
  const memoryMarkers = $derived<LineMarker[]>(
    bench
      ? [{ x: bench.exact.bytes_per_vector, y: 1, label: 'float32, uncompressed', kind: 'neutral' }]
      : [],
  );

  const growth = $derived<LineSeries[]>(
    bench
      ? [
          {
            name: 'brute force',
            kind: 'neutral',
            points: bench.scaling.points.map((p) => [p.n, p.exact] as const),
          },
          {
            name: 'HNSW',
            kind: 'vector',
            points: bench.scaling.points.map((p) => [p.n, p.hnsw] as const),
          },
        ]
      : [],
  );

  const best = $derived.by(() => {
    if (!bench) return null;
    const m16 = bench.hnsw.find((h) => h.M === 16) ?? bench.hnsw[0];
    const hnsw = m16.curve.find((p) => p.recall >= 0.9) ?? m16.curve[m16.curve.length - 1];
    const ivf =
      bench.ivf.curve.find((p) => p.recall >= 0.9) ?? bench.ivf.curve[bench.ivf.curve.length - 1];
    const pq = bench.pq.curve.find((p) => p.bytes_per_vector === 32) ?? bench.pq.curve[0];
    const last = bench.scaling.points[bench.scaling.points.length - 1];
    const first = bench.scaling.points[0];
    return { m16, hnsw, ivf, pq, first, last };
  });

  function reset() {
    view = 'speed';
  }
</script>

<Piece
  id="recall-vs-cost"
  title="What each index gives up, on 10,000 real embeddings"
  data="real"
  grid={false}
  width="text"
  prompt="Find where each curve crosses a recall of 0.90, then switch to Memory and Growth."
  source={`${SOURCE_DIR}/benchmark.py`}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !bench}
    <p class="status">Loading the benchmark…</p>
  {:else if view === 'speed'}
    <LineChart
      series={speed}
      label={`Recall at 10 against distance computations per query for IVF and HNSW on ${fmtCount(bench.n)} vectors`}
      xLabel="distance computations per query"
      yLabel="recall@10"
      logX
      xDomain={[150, 12000]}
      yDomain={[0.3, 1]}
      xFormat={(v) => fmtCount(v)}
      yFormat={(v) => fmt(v, 2)}
      markers={speedMarkers}
      showPoints
      height={300}
      legend="auto"
    />
  {:else if view === 'memory'}
    <LineChart
      series={memory}
      label="Recall at 10 against bytes per stored vector for product quantization, with and without exact reranking"
      xLabel="bytes per stored vector"
      yLabel="recall@10"
      logX
      xDomain={[6, 2000]}
      yDomain={[0.3, 1]}
      xFormat={(v) => fmtCount(v)}
      yFormat={(v) => fmt(v, 2)}
      markers={memoryMarkers}
      showPoints
      height={300}
      legend="auto"
    />
  {:else}
    <LineChart
      series={growth}
      label="Distance computations per query as the index grows from 500 to 10,000 vectors"
      xLabel="vectors in the index"
      yLabel="distance computations per query"
      xFormat={(v) => fmtCount(v)}
      yFormat={(v) => fmtCount(v)}
      showPoints
      height={300}
      legend="auto"
    />
  {/if}

  {#snippet readout()}
    {#if bench && best}
      {#if view === 'speed'}
        <Readout
          label="HNSW at recall {fmt(best.hnsw.recall, 2)}"
          value={fmtCount(best.hnsw.distance_computations)}
          hint={`ef = ${best.hnsw.ef}`}
          kind="vector"
        />
        <Readout
          label="IVF at recall {fmt(best.ivf.recall, 2)}"
          value={fmtCount(best.ivf.distance_computations)}
          hint={`nprobe = ${best.ivf.nprobe}`}
          kind="neutral"
        />
        <Readout
          label="brute force"
          value={fmtCount(bench.exact.distance_computations)}
          kind="neutral"
        />
      {:else if view === 'memory'}
        <Readout
          label="recall, 32-byte codes"
          value={fmt(best.pq.recall, 2)}
          hint={`${best.pq.compression}× smaller`}
          kind="vector"
        />
        <Readout label="recall, reranked" value={fmt(best.pq.recall_reranked, 2)} kind="vector" />
        <Readout
          label="uncompressed vector"
          value={`${fmtCount(bench.exact.bytes_per_vector)} bytes`}
          kind="neutral"
        />
      {:else}
        <Readout
          label="index grew"
          value={`${fmt(best.last.n / best.first.n, 0)}×`}
          hint={`${fmtCount(best.first.n)} to ${fmtCount(best.last.n)}`}
          kind="neutral"
        />
        <Readout
          label="HNSW cost grew"
          value={`${fmt(best.last.hnsw / best.first.hnsw, 1)}×`}
          hint={`${fmtCount(best.first.hnsw)} to ${fmtCount(best.last.hnsw)}`}
          kind="vector"
        />
        <Readout
          label="its recall fell"
          value={fmt(best.last.recall, 2)}
          hint={`from ${fmt(best.first.recall, 3)}, ef fixed at ${bench.scaling.ef}`}
          kind="vector"
        />
      {/if}
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Trade-off"
      bind:value={view}
      options={[
        { value: 'speed', label: 'Speed' },
        { value: 'memory', label: 'Memory' },
        { value: 'growth', label: 'Growth' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
    font-family: var(--font-body);
  }
</style>
