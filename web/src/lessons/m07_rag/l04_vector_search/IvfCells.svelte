<!--
  IvfCells: the inverted file index on the same 300 points as the HNSW piece. Twelve k-means
  cells; a query is compared with the twelve centroids and then only with the points in the
  `nprobe` nearest cells.

    <IvfCells client:visible />

  Cells, centroids and assignment come from cells.json (export.py). The search runs in the
  browser (search.ts) and is tested against the results Python exported.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Segmented, Readout, Legend, ElementSize, kindMix } from '@kit';
  import { loadData } from '@core/data';
  import { clamp } from '@core/math';
  import { fmt } from '@core/format';
  import {
    LESSON,
    SOURCE_DIR,
    exactNearest,
    searchIvf,
    type CellsFile,
    type GraphFile,
    type Point,
  } from './search';

  const PAD = 10;
  /** A preset whose true neighbors lie across a cell border. */
  const DEFAULT_PRESET = 6;

  let points = $state<Point[] | null>(null);
  let cells = $state<CellsFile | null>(null);
  let failed = $state('');
  let preset = $state(DEFAULT_PRESET);
  let custom = $state<Point>([0.5, 0.5]);
  let nprobe = $state(1);

  onMount(() => {
    Promise.all([loadData<GraphFile>(LESSON, 'graph'), loadData<CellsFile>(LESSON, 'cells')])
      .then(([graph, data]) => {
        points = graph.points;
        cells = data;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const k = $derived(cells?.k ?? 3);
  const query = $derived<Point>(preset >= 0 && cells ? cells.queries[preset].point : custom);
  const run = $derived(cells && points ? searchIvf(cells, points, query, k, nprobe) : null);
  const truth = $derived(points ? exactNearest(points, query, k) : []);
  const found = $derived(run ? truth.filter((id) => run.result.includes(id)).length : 0);
  const scanned = $derived(new Set(run?.scanned ?? []));
  const probeRank = $derived(new Map((run?.probed ?? []).map((cell, i) => [cell, i])));

  const outer = new ElementSize(660, 420);
  const box = new ElementSize(420, 420);
  const twoColumns = $derived(outer.width >= 600);
  const size = $derived(Math.max(120, Math.min(box.width, 420)));
  const left = $derived(Math.max(0, (box.width - size) / 2));
  const sx = (p: Point) => left + PAD + p[0] * (size - 2 * PAD);
  const sy = (p: Point) => PAD + (1 - p[1]) * (size - 2 * PAD);

  function place(point: Point) {
    custom = [clamp(point[0], 0, 1), clamp(point[1], 0, 1)];
    preset = -1;
  }

  function onclick(event: MouseEvent) {
    const rect = (event.currentTarget as SVGSVGElement).getBoundingClientRect();
    const x = (event.clientX - rect.left - left - PAD) / (size - 2 * PAD);
    const y = 1 - (event.clientY - rect.top - PAD) / (size - 2 * PAD);
    place([Math.round(x * 100) / 100, Math.round(y * 100) / 100]);
  }

  function reset() {
    preset = DEFAULT_PRESET;
    nprobe = 1;
  }

  function pointFill(i: number): string {
    if (run?.result.includes(i)) return 'var(--c-prob)';
    return scanned.has(i) ? 'var(--c-vector)' : kindMix('vector', 0.4);
  }

  const presetOptions = $derived(
    (cells?.queries ?? []).map((_, i) => ({ value: String(i), label: String(i + 1) })),
  );
</script>

<Piece
  id="ivf-cells"
  title="IVF: search only the nearest cells"
  data="real"
  width="text"
  prompt="With `nprobe` at 1, one true neighbor sits just across a cell border. Raise `nprobe` until it is found, and watch what that costs."
  source={`${SOURCE_DIR}/ivf.py`}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !cells || !points || !run}
    <p class="status">Loading the cells…</p>
  {:else}
    <div class="layout" class:two={twoColumns} use:outer.observe>
      <div class="drawing" use:box.observe>
        <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
        <svg
          width={box.width}
          height={size}
          role="img"
          aria-label={`${points.length} points split into ${cells.n_lists} cells. The query at ${fmt(query[0])}, ${fmt(query[1])} scans ${run.scanned.length} points in ${nprobe} cell${nprobe === 1 ? '' : 's'} and finds ${found} of its ${k} true nearest neighbors.`}
          {onclick}
        >
          {#each cells.polygons as polygon, c (c)}
            {@const rank = probeRank.get(c)}
            <polygon
              class="cell"
              class:is-probed={rank !== undefined}
              points={polygon.map((p) => `${sx(p).toFixed(1)},${sy(p).toFixed(1)}`).join(' ')}
            />
          {/each}

          {#each run.probed as c (c)}
            <line
              class="to-centroid"
              x1={sx(query)}
              y1={sy(query)}
              x2={sx(cells.centroids[c])}
              y2={sy(cells.centroids[c])}
            />
          {/each}

          {#each points as p, i (i)}
            <circle class="point" cx={sx(p)} cy={sy(p)} r="4" fill={pointFill(i)}>
              <title>point {i} · cell {cells.assignment[i]}</title>
            </circle>
          {/each}

          {#each cells.centroids as centroid, c (c)}
            {@const rank = probeRank.get(c)}
            <g transform={`translate(${sx(centroid)},${sy(centroid)})`}>
              <rect
                class="centroid"
                class:is-probed={rank !== undefined}
                x="-5"
                y="-5"
                width="10"
                height="10"
                transform="rotate(45)"
              >
                <title>centroid of cell {c}</title>
              </rect>
              {#if rank !== undefined}
                <rect class="rank-chip" x="-9" y="-28" width="18" height="17" rx="4" />
                <text class="rank" x="0" y="-15" text-anchor="middle">{rank + 1}</text>
              {/if}
            </g>
          {/each}

          {#each truth as i (i)}
            <circle
              class="truth"
              class:is-found={run.result.includes(i)}
              class:is-missed={!run.result.includes(i)}
              cx={sx(points[i])}
              cy={sy(points[i])}
              r="9"
            />
          {/each}

          <g class="query" transform={`translate(${sx(query)},${sy(query)})`}>
            <path class="halo" d="M-9,0H9M0,-9V9" />
            <path d="M-9,0H9M0,-9V9" />
          </g>
        </svg>
      </div>

      <div class="side">
        <p class="side-title">distance computations</p>
        <div class="bar-row">
          <span class="bar-label">centroids</span>
          <span class="track">
            <span class="fill is-centroid" style:width={`${(100 * cells.n_lists) / points.length}%`}
            ></span>
          </span>
          <span class="bar-value">{cells.n_lists}</span>
        </div>
        <div class="bar-row">
          <span class="bar-label">points scanned</span>
          <span class="track">
            <span
              class="fill is-scan"
              style:width={`${(100 * run.scanned.length) / points.length}%`}
            ></span>
          </span>
          <span class="bar-value">{run.scanned.length}</span>
        </div>
        <div class="bar-row">
          <span class="bar-label">brute force</span>
          <span class="track"><span class="fill" style:width="100%"></span></span>
          <span class="bar-value">{points.length}</span>
        </div>
        <p class="order">The numbers on the centroids give the order in which cells are scanned.</p>
        <p class="verdict" class:is-miss={found < k}>
          {#if found === k}
            All {k} true nearest neighbors are in the cells that were scanned.
          {:else}
            {k - found} true neighbor{k - found === 1 ? ' lies' : 's lie'} in a cell that was not scanned
            (the ring in the error color). The index cannot return a point it never looks at.
          {/if}
        </p>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if run && points}
      <Readout
        label="distance computations"
        value={`${run.nDist} of ${points.length}`}
        hint="centroids + points"
        kind="attention"
      />
      <Readout
        label="true neighbors found"
        value={`${found} of ${k}`}
        kind={found === k ? 'prob' : 'grad'}
      />
      <Legend
        items={[
          { kind: 'token', label: 'query', mark: 'dot' },
          { kind: 'neutral', label: 'centroid (diamond)', mark: 'box' },
          { kind: 'attention', label: 'probed cell', mark: 'box' },
          { kind: 'vector', label: 'scanned', mark: 'dot' },
          { kind: 'prob', label: 'returned', mark: 'dot' },
          { kind: 'prob', label: 'true neighbor, found (ring)', mark: 'line' },
          { kind: 'grad', label: 'missed (ring)', mark: 'line' },
        ]}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if cells}
      <Segmented
        label={preset >= 0 ? 'Preset query' : 'Preset query (yours is placed)'}
        options={presetOptions}
        value={String(preset)}
        onchange={(value) => (preset = Number(value))}
      />
      <Slider
        label="`nprobe`, cells scanned"
        bind:value={nprobe}
        min={1}
        max={cells.n_lists}
        step={1}
        kind="attention"
        width="12rem"
        format={(v) => String(v)}
      />
      <Slider
        label="Query x"
        value={query[0]}
        min={0}
        max={1}
        step={0.01}
        kind="token"
        width="8rem"
        format={(v) => fmt(v, 2)}
        oninput={(v) => place([v, query[1]])}
      />
      <Slider
        label="Query y"
        value={query[1]}
        min={0}
        max={1}
        step={0.01}
        kind="token"
        width="8rem"
        format={(v) => fmt(v, 2)}
        oninput={(v) => place([query[0], v])}
      />
    {/if}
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
  .layout {
    display: grid;
    gap: var(--sp-4);
    grid-template-columns: minmax(0, 1fr);
    align-items: start;
  }
  .layout.two {
    grid-template-columns: minmax(0, 1fr) 14rem;
  }
  .drawing {
    min-width: 0;
  }
  svg {
    display: block;
    cursor: crosshair;
  }
  .cell {
    fill: var(--surface-sunk);
    stroke: var(--line-strong);
    stroke-width: 1;
    stroke-linejoin: round;
  }
  .cell.is-probed {
    fill: color-mix(in oklab, var(--c-attention) 20%, var(--surface-sunk));
    stroke: var(--c-attention);
  }
  .to-centroid {
    stroke: var(--c-attention);
    stroke-width: 1.5;
    stroke-dasharray: 4 4;
  }
  .point {
    stroke: var(--surface-sunk);
    stroke-width: 1.5;
  }
  .centroid {
    fill: var(--surface);
    stroke: var(--text-2);
    stroke-width: 1.5;
  }
  .centroid.is-probed {
    stroke: var(--c-attention);
    stroke-width: 2;
  }
  .rank-chip {
    fill: var(--surface);
    stroke: var(--c-attention);
  }
  .rank {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    fill: var(--text);
  }
  .truth {
    fill: none;
    stroke-width: 2;
  }
  .truth.is-found {
    stroke: var(--c-prob);
  }
  .truth.is-missed {
    stroke: var(--c-grad);
    stroke-width: 2.5;
  }
  .query path {
    fill: none;
    stroke: var(--c-token);
    stroke-width: 2.5;
    stroke-linecap: round;
  }
  .query .halo {
    stroke: var(--surface-sunk);
    stroke-width: 5.5;
  }
  .side {
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    min-width: 0;
  }
  .side-title {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .bar-row {
    display: grid;
    grid-template-columns: 7.4rem minmax(0, 1fr) 2.4rem;
    align-items: center;
    gap: var(--sp-2);
    margin-bottom: var(--sp-1);
    color: var(--text-2);
  }
  .track {
    display: block;
    height: 10px;
    border-radius: 3px;
    background: var(--surface-sunk);
  }
  .fill {
    display: block;
    height: 100%;
    min-width: 2px;
    border-radius: 3px;
    background: var(--c-neutral);
  }
  .fill.is-centroid {
    background: var(--c-attention);
  }
  .fill.is-scan {
    background: var(--c-vector);
  }
  .bar-value {
    text-align: right;
    color: var(--text);
  }
  .order {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    color: var(--text-2);
  }
  .verdict {
    margin: var(--sp-4) 0 0;
    font-family: var(--font-body);
    color: var(--text);
  }
  .verdict.is-miss {
    border-left: 3px solid var(--c-grad);
    padding-left: var(--sp-2);
  }
</style>
