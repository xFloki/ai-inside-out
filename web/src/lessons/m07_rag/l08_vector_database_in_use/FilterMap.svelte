<!--
  FilterMap: a search with a condition on a map of 300 points. The learner chooses how many points
  match and where in the search the condition is applied, and watches which points get measured and
  how many of the 3 rows they asked for come back. The graph is real (export.py); the search runs
  here, in filtered.ts, which the tests check against the Python code.

    <FilterMap client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import {
    ElementSize,
    Goal,
    Legend,
    Piece,
    Readout,
    Scene,
    Segmented,
    Slider,
    Timeline,
    kindMix,
  } from '@kit';
  import { loadData } from '@core/data';
  import { clamp } from '@core/math';
  import {
    LESSON,
    SOURCE_DIR,
    matching,
    search,
    type MapFile,
    type Point,
    type Way,
  } from './filtered';

  const START_STOP = 1;
  const PAD = 12;

  let map = $state<MapFile | null>(null);
  let failed = $state('');
  let way = $state<Way>('after');
  let stop = $state(START_STOP);
  let query = $state<Point>([0.5, 0.5]);

  const tl = new Timeline({ duration: 5 });
  const frame = new ElementSize(640, 0);

  onMount(() => {
    tl.seek(tl.duration); // at rest the search is over; Play runs it again
    loadData<MapFile>(LESSON, 'map')
      .then((data) => {
        map = data;
        query = data.queries[0];
      })
      .catch((error: Error) => (failed = error.message));
  });

  const size = $derived(map?.sizes[stop] ?? 150);
  const matches = $derived(map ? matching(map, size) : []);
  const run = $derived(map ? search(map, way, query, matches) : null);
  const truth = $derived(map ? search(map, 'scan', query, matches).found : []);
  const right = $derived(run ? truth.filter((row) => run.found.includes(row)).length : 0);

  const shown = $derived(run ? Math.ceil(tl.progress * run.measured.length - 1e-9) : 0);
  const measured = $derived(new Set(run?.measured.slice(0, shown)));
  const repeated = $derived(run ? run.measured.length - new Set(run.measured).size : 0);
  const latest = $derived(tl.atEnd ? -1 : (run?.measured[shown - 1] ?? -1));

  // Square, with one scale for both axes: what looks nearest is what the search measures as nearest.
  const side = $derived(Math.min(520, Math.max(200, frame.width)));
  const x = (p: Point) => PAD + p[0] * (side - 2 * PAD);
  const y = (p: Point) => PAD + (1 - p[1]) * (side - 2 * PAD);

  function place(event: MouseEvent) {
    const box = (event.currentTarget as SVGElement).getBoundingClientRect();
    const px = (event.clientX - box.left - PAD) / (side - 2 * PAD);
    const py = 1 - (event.clientY - box.top - PAD) / (side - 2 * PAD);
    query = [clamp(px, 0, 1), clamp(py, 0, 1)];
    tl.pause();
    tl.seek(tl.duration);
  }

  function nudge(event: KeyboardEvent) {
    const move = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[
      event.key
    ];
    if (!move) return;
    event.preventDefault();
    query = [clamp(query[0] + move[0] * 0.03, 0, 1), clamp(query[1] + move[1] * 0.03, 0, 1)];
  }

  function reset() {
    way = 'after';
    stop = START_STOP;
    if (map) query = map.queries[0];
    tl.pause();
    tl.seek(tl.duration);
  }
</script>

<Piece
  id="filter-map"
  title="The 3 nearest rows that match"
  data="real"
  grid={false}
  width="text"
  prompt="Lower “Rows that match” until the search comes back empty. Then change where the condition is applied. Click the map to move the query."
  source={`${SOURCE_DIR}/filtered.py`}
  onreset={reset}
>
  <Scene timeline={tl} ready={map !== null}>
    {#snippet children()}
      {#if failed}
        <p class="status">{failed}</p>
      {:else if !map || !run}
        <p class="status">Loading the map…</p>
      {:else}
        <Legend
          items={[
            { label: 'matches', kind: 'token' },
            { label: 'does not match', kind: 'neutral' },
            { label: 'measured', kind: 'vector' },
            { label: 'returned', kind: 'prob' },
            { label: 'missed', kind: 'grad', mark: 'dash' },
          ]}
        />
        <div class="map" use:frame.observe>
          <!-- svelte-ignore a11y_no_noninteractive_element_interactions, a11y_no_noninteractive_tabindex -->
          <svg
            width={side}
            height={side}
            role="application"
            tabindex="0"
            aria-label={`Map of ${map.points.length} points, ${size} of which match. ${run.found.length} of ${map.k} rows returned after ${run.measured.length} distances. Arrow keys move the query.`}
            onclick={place}
            onkeydown={nudge}
          >
            {#each map.points as point, row (row)}
              {@const hit = matches[row]}
              {#if measured.has(row)}
                <circle
                  class="measured"
                  class:is-latest={row === latest}
                  cx={x(point)}
                  cy={y(point)}
                  r={hit ? 8 : 6}
                />
              {/if}
              <circle
                cx={x(point)}
                cy={y(point)}
                r={hit ? 4.5 : 2}
                fill={hit ? 'var(--c-token)' : kindMix('neutral', 0.6)}
              />
            {/each}
            {#if tl.atEnd}
              {#each truth as row (row)}
                {@const p = map.points[row]}
                {@const got = run.found.includes(row)}
                <line
                  class="link"
                  class:is-missed={!got}
                  x1={x(query)}
                  y1={y(query)}
                  x2={x(p)}
                  y2={y(p)}
                />
                <circle class="answer" class:is-missed={!got} cx={x(p)} cy={y(p)} r="8" />
              {/each}
            {/if}
            <path
              class="halo"
              d={`M${x(query) - 9} ${y(query)}h18M${x(query)} ${y(query) - 9}v18`}
            />
            <path
              class="query"
              d={`M${x(query) - 9} ${y(query)}h18M${x(query)} ${y(query) - 9}v18`}
            />
          </svg>
        </div>
        <p class="note">
          {#if !tl.atEnd}
            Measuring row {shown} of {run.measured.length}.
          {:else if way === 'after'}
            The search kept the {map.ef} nearest rows of any kind. {run.candidates.filter(
              (row) => matches[row],
            ).length} of them match.
          {:else if way === 'inside'}
            {#if size < map.ef}
              Only {size} rows match and it wants {map.ef}, so it never stops early: it measures the
              whole map.
            {:else}
              The search went on until it had the {map.ef} nearest rows that match.
            {/if}
            {#if repeated}{repeated} were measured twice, on two layers of the graph.{/if}
          {:else}
            No graph: the distance to each of the {size} matching rows.
          {/if}
        </p>
      {/if}
    {/snippet}
  </Scene>

  {#snippet readout()}
    {#if run && map}
      <Readout
        label="rows returned"
        value={tl.atEnd ? `${run.found.length} of ${map.k}` : '–'}
        kind="prob"
      />
      <Readout
        label="of the true 3"
        value={tl.atEnd ? `${right} of ${truth.length}` : '–'}
        kind="prob"
      />
      <Readout label="distances" value={String(shown)} kind="vector" />
    {/if}
    <Goal
      id="filter-map-empty"
      label="Make the search return nothing, although matching rows exist."
      met={run !== null && run.found.length === 0}
      success="No error, no warning: an empty answer looks the same as “we have nothing on that”."
    />
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Apply the condition"
      bind:value={way}
      options={[
        { value: 'after', label: 'After the search' },
        { value: 'inside', label: 'During it' },
        { value: 'scan', label: 'Before it' },
      ]}
    />
    <Slider
      label="Rows that match"
      bind:value={() => -stop, (value) => (stop = -value)}
      min={-5}
      max={0}
      step={1}
      format={(value) => `${map?.sizes[-value] ?? ''}/300`}
      kind="token"
    />
  {/snippet}
</Piece>

<style>
  .status,
  .note {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .map {
    margin-top: var(--sp-2);
  }
  svg {
    display: block;
    margin: 0 auto;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    cursor: crosshair;
  }
  svg:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .measured {
    fill: none;
    stroke: var(--c-vector);
    stroke-width: 1.5;
  }
  .measured.is-latest {
    stroke-width: 4;
  }
  .link {
    stroke: var(--c-prob);
    stroke-width: 2;
  }
  .answer {
    fill: none;
    stroke: var(--c-prob);
    stroke-width: 3;
  }
  .link.is-missed,
  .answer.is-missed {
    stroke: var(--c-grad);
    stroke-dasharray: 3 3;
  }
  .halo {
    stroke: var(--surface-sunk);
    stroke-width: 6;
  }
  .query {
    stroke: var(--text);
    stroke-width: 2.5;
  }
</style>
