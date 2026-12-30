<!--
  HnswSearch: the star piece of the lesson. The three layers of a real HNSW graph over the
  same 300 points, and one search stepping through them: a greedy walk on the sparse upper
  layers, then a beam of `ef` kept nodes on layer 0.

    <HnswSearch client:visible />

  The graph and the eight preset traces come from graph.json (export.py). A query placed by
  the learner is searched in the browser by search.ts, which the tests check against every
  exported trace.
-->
<script lang="ts">
  import { onMount, tick } from 'svelte';
  import {
    Piece,
    Scene,
    Slider,
    Segmented,
    Readout,
    Legend,
    Timeline,
    ElementSize,
    kindMix,
    prefersReducedMotion,
    captureTarget,
  } from '@kit';
  import { loadData } from '@core/data';
  import { clamp, easeOut } from '@core/math';
  import { fmt } from '@core/format';
  import {
    LESSON,
    SOURCE_DIR,
    describeFrame,
    exactNearest,
    framesOf,
    searchHnsw,
    squaredDistance,
    type Frame,
    type GraphFile,
    type Point,
  } from './search';

  const STEP_SECONDS = 0.7;
  const GAP = 14;
  const LABEL = 22;
  const PAD = 10;

  let graph = $state<GraphFile | null>(null);
  let failed = $state('');
  /** Index of the preset query, or -1 when the learner placed their own. */
  let preset = $state(0);
  let custom = $state<Point>([0.5, 0.5]);
  let ef = $state(6);

  onMount(() => {
    loadData<GraphFile>(LESSON, 'graph')
      .then((data) => {
        graph = data;
        ef = data.params.ef;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const k = $derived(graph?.params.k ?? 3);
  const total = $derived(graph?.points.length ?? 300);
  const query = $derived<Point>(preset >= 0 && graph ? graph.queries[preset].point : custom);
  const run = $derived(graph ? searchHnsw(graph, query, k, ef) : null);
  const frames = $derived<Frame[]>(graph && run ? framesOf(graph, run) : []);
  const truth = $derived(graph ? exactNearest(graph.points, query, k) : []);
  const found = $derived(run ? truth.filter((id) => run.result.includes(id)).length : 0);

  // One timeline per search: its length follows the trace. The scene is re-mounted with it.
  const tl = $derived(
    new Timeline({
      duration: Math.max(1, frames.length) * STEP_SECONDS,
      steps: Math.max(1, frames.length),
    }),
  );

  const index = $derived(Math.min(Math.max(0, frames.length - 1), tl.step));
  const frame = $derived<Frame | null>(frames[index] ?? null);
  const next = $derived<Frame | null>(frames[index + 1] ?? null);
  /** 0..1 while the next step draws itself in, during the last part of the current one. */
  const incoming = $derived(next ? easeOut(clamp((tl.stepT - 0.5) / 0.5, 0, 1)) : 0);
  const atAnswer = $derived(frame?.kind === 'answer');

  /** What each layer's panel shows, from every frame up to the current one. */
  const layers = $derived.by(() => {
    const top = graph ? graph.levels[graph.entry] : 2;
    const views = Array.from({ length: top + 1 }, () => ({
      path: [] as number[],
      measured: new Set<number>(),
      kept: [] as number[],
    }));
    for (let i = 0; i <= index && i < frames.length; i++) {
      const f = frames[i];
      if (f.kind === 'answer') continue;
      const view = views[f.layer];
      if (f.kind !== 'stop') view.path.push(f.node);
      view.measured.add(f.node);
      for (const e of f.evaluated) view.measured.add(e);
      view.kept = f.results;
    }
    return views;
  });

  // ------------------------------------------------------------------ geometry

  const outer = new ElementSize(960, 480);
  const box = new ElementSize(680, 480);
  const twoColumns = $derived(outer.width >= 860);
  const wide = $derived(box.width >= 560);
  // The box can report a width of zero for one frame while the page lays out: never go below a
  // size that keeps every radius positive.
  const big = $derived(
    wide
      ? Math.min(450, (box.width - GAP / 2 + LABEL / 2) / 1.5)
      : Math.max(120, Math.min(box.width, 400)),
  );
  const small = $derived(
    wide ? (big - GAP - LABEL) / 2 : Math.max(60, Math.min(190, (big - GAP) / 2)),
  );
  const drawingWidth = $derived(wide ? big + GAP + small : big);
  const height = $derived(wide ? big + LABEL : LABEL + small + GAP + LABEL + big);
  const left = $derived(Math.max(0, (box.width - drawingWidth) / 2));

  interface Panel {
    layer: number;
    x: number;
    y: number;
    size: number;
  }
  const panels = $derived<Panel[]>(
    wide
      ? [
          { layer: 0, x: left + small + GAP, y: LABEL, size: big },
          { layer: 1, x: left, y: LABEL + small + GAP + LABEL, size: small },
          { layer: 2, x: left, y: LABEL, size: small },
        ]
      : [
          { layer: 0, x: left, y: LABEL + small + GAP + LABEL, size: big },
          { layer: 1, x: left + big - small, y: LABEL, size: small },
          { layer: 2, x: left, y: LABEL, size: small },
        ],
  );

  const sx = (panel: Panel, p: Point) => panel.x + PAD + p[0] * (panel.size - 2 * PAD);
  const sy = (panel: Panel, p: Point) => panel.y + PAD + (1 - p[1]) * (panel.size - 2 * PAD);
  const at = (panel: Panel, node: number): Point =>
    graph ? [sx(panel, graph.points[node]), sy(panel, graph.points[node])] : [0, 0];

  /** Node ids on each layer, and every link of a layer as one path string per panel. */
  const members = $derived(
    graph ? panels.map((p) => graph!.levels.flatMap((l, i) => (l >= p.layer ? [i] : []))) : [],
  );
  const linkPaths = $derived(
    graph
      ? panels.map((panel, pi) => {
          let d = '';
          for (const a of members[pi]) {
            const [ax, ay] = at(panel, a);
            for (const b of graph!.links[a][panel.layer]) {
              // A link that exists in both directions is drawn once.
              if (b < a && graph!.links[b][panel.layer].includes(a)) continue;
              const [bx, by] = at(panel, b);
              d += `M${ax.toFixed(1)},${ay.toFixed(1)}L${bx.toFixed(1)},${by.toFixed(1)}`;
            }
          }
          return d;
        })
      : [],
  );

  const distanceTo = (node: number) =>
    graph ? Math.sqrt(squaredDistance(graph.points[node], query)) : 0;

  function nodeFill(panel: Panel, node: number): string {
    if (!frame) return kindMix('vector', 0.5);
    const view = layers[panel.layer];
    if (atAnswer && panel.layer === 0) {
      if (frame.results.includes(node)) return 'var(--c-prob)';
      return view.measured.has(node) ? 'var(--c-vector)' : kindMix('vector', 0.5);
    }
    if (view.kept.includes(node)) return 'var(--c-prob)';
    if (view.measured.has(node)) return 'var(--c-vector)';
    return kindMix('vector', 0.5);
  }

  /** Radius, in panel pixels, of the circle through the worst kept node of the layer in view. */
  function keptRadius(panel: Panel): number | null {
    if (!frame || atAnswer || panel.layer !== frame.layer || frame.results.length === 0)
      return null;
    const width = frame.layer === 0 ? Math.max(ef, k) : 1;
    if (frame.results.length < width) return null;
    return Math.max(
      0,
      distanceTo(frame.results[frame.results.length - 1]) * (panel.size - 2 * PAD),
    );
  }

  // ------------------------------------------------------------------ actions

  function place(point: Point, then: 'play' | 'end') {
    custom = [clamp(point[0], 0, 1), clamp(point[1], 0, 1)];
    preset = -1;
    void tick().then(() => {
      if (then === 'play' && !prefersReducedMotion() && captureTarget() === null) tl.play();
      else tl.seek(tl.duration);
    });
  }

  function onpanelclick(event: MouseEvent, panel: Panel) {
    const svg = (event.currentTarget as SVGGElement).ownerSVGElement;
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    const x = (event.clientX - rect.left - panel.x - PAD) / (panel.size - 2 * PAD);
    const y = 1 - (event.clientY - rect.top - panel.y - PAD) / (panel.size - 2 * PAD);
    place([Math.round(x * 100) / 100, Math.round(y * 100) / 100], 'play');
  }

  function choosePreset(value: string) {
    preset = Number(value);
  }

  function setEf(value: number) {
    ef = value;
    void tick().then(() => tl.seek(tl.duration));
  }

  function reset() {
    preset = 0;
    ef = graph?.params.ef ?? 6;
    void tick().then(() => tl.reset());
  }

  const presetOptions = $derived(
    (graph?.queries ?? []).map((_, i) => ({ value: String(i), label: String(i + 1) })),
  );
  const keptShown = $derived(frame ? frame.results.slice(0, 10) : []);
</script>

<Piece
  id="hnsw-search"
  title="One search through a layered graph"
  data="real"
  prompt="Press play and watch the count of distance computations. Then choose preset 7 and lower `ef` to 3: the search misses two of the three true neighbors."
  source={`${SOURCE_DIR}/hnsw.py`}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {/if}
  {#key tl}
    <Scene timeline={tl} ready={graph !== null} speeds>
      {#snippet children()}
        <div class="layout" class:two={twoColumns} use:outer.observe>
          <div class="drawing" use:box.observe>
            {#if graph && frame}
              <svg
                width={box.width}
                {height}
                role="img"
                aria-label={`An HNSW graph of ${total} points on three layers, with a search for the query at ${fmt(query[0])}, ${fmt(query[1])}. ${describeFrame(frame, Math.max(ef, k), k, total)}`}
              >
                <defs>
                  {#each panels as panel (panel.layer)}
                    <clipPath id={`hnsw-clip-${panel.layer}`}>
                      <rect x={panel.x} y={panel.y} width={panel.size} height={panel.size} rx="6" />
                    </clipPath>
                  {/each}
                </defs>

                {#each panels as panel, pi (panel.layer)}
                  {@const view = layers[panel.layer]}
                  {@const active = frame.layer === panel.layer}
                  {@const radius = keptRadius(panel)}
                  {@const r = 4}
                  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
                  <g
                    class="panel"
                    clip-path={`url(#hnsw-clip-${panel.layer})`}
                    onclick={(event) => onpanelclick(event, panel)}
                  >
                    <rect
                      class="frame"
                      class:is-active={active}
                      x={panel.x + 0.5}
                      y={panel.y + 0.5}
                      width={panel.size - 1}
                      height={panel.size - 1}
                      rx="6"
                    />
                    {#if panel.layer > 0}
                      {#each graph.points as p, i (i)}
                        {#if graph.levels[i] < panel.layer}
                          <circle class="ghost" cx={sx(panel, p)} cy={sy(panel, p)} r="1" />
                        {/if}
                      {/each}
                    {/if}
                    <path class="links" class:dense={panel.layer === 0} d={linkPaths[pi]} />

                    {#if radius !== null}
                      <circle
                        class="reach"
                        cx={sx(panel, query)}
                        cy={sy(panel, query)}
                        r={radius}
                      />
                    {/if}

                    <!-- the greedy walk on the upper layers -->
                    {#if panel.layer > 0 && view.path.length > 1}
                      <polyline
                        class="walk"
                        points={view.path.map((n) => at(panel, n).join(',')).join(' ')}
                      />
                    {/if}

                    <!-- the neighbors measured in this step -->
                    {#if active && !atAnswer}
                      {#each frame.evaluated as e (e)}
                        {@const a = at(panel, frame.node)}
                        {@const b = at(panel, e)}
                        <line
                          class="probe"
                          x1={a[0]}
                          y1={a[1]}
                          x2={b[0]}
                          y2={b[1]}
                          opacity={1 - 0.55 * incoming}
                        />
                      {/each}
                    {/if}
                    <!-- the next step drawing itself in -->
                    {#if next && next.kind !== 'answer' && next.layer === panel.layer && incoming > 0}
                      {#each next.evaluated as e (e)}
                        {@const a = at(panel, next.node)}
                        {@const b = at(panel, e)}
                        <line
                          class="probe"
                          x1={a[0]}
                          y1={a[1]}
                          x2={a[0] + (b[0] - a[0]) * incoming}
                          y2={a[1] + (b[1] - a[1]) * incoming}
                        />
                      {/each}
                    {/if}

                    {#if atAnswer && panel.layer === 0}
                      {#each frame.results as node (node)}
                        {@const b = at(panel, node)}
                        <line
                          class="answer"
                          x1={sx(panel, query)}
                          y1={sy(panel, query)}
                          x2={b[0]}
                          y2={b[1]}
                        />
                      {/each}
                    {/if}

                    {#each members[pi] as node (node)}
                      {@const c = at(panel, node)}
                      <circle class="node" cx={c[0]} cy={c[1]} {r} fill={nodeFill(panel, node)}>
                        <title>
                          node {node} · distance to the query {fmt(distanceTo(node), 3)}
                        </title>
                      </circle>
                    {/each}

                    {#if panel.layer === 0}
                      {#each view.path as node (node)}
                        {@const c = at(panel, node)}
                        <circle class="expanded" cx={c[0]} cy={c[1]} r={r + 2.5} />
                      {/each}
                      {#each truth as node (node)}
                        {@const c = at(panel, node)}
                        <circle
                          class="truth"
                          class:is-found={atAnswer && frame.results.includes(node)}
                          class:is-missed={atAnswer && !frame.results.includes(node)}
                          cx={c[0]}
                          cy={c[1]}
                          r={r + 5}
                        />
                      {/each}
                    {/if}

                    {#if active && !atAnswer}
                      {@const c = at(panel, frame.node)}
                      <circle
                        class="current"
                        class:is-stop={frame.kind === 'stop'}
                        cx={c[0]}
                        cy={c[1]}
                        r={r + 4}
                        opacity={1 - 0.6 * incoming}
                      />
                    {/if}
                    {#if next && next.kind !== 'answer' && next.layer === panel.layer && incoming > 0}
                      {@const c = at(panel, next.node)}
                      <circle class="current" cx={c[0]} cy={c[1]} r={r + 4} opacity={incoming} />
                    {/if}

                    <!-- the query -->
                    <g
                      class="query"
                      transform={`translate(${sx(panel, query)},${sy(panel, query)})`}
                    >
                      <path class="halo" d="M-9,0H9M0,-9V9" />
                      <path d="M-9,0H9M0,-9V9" />
                    </g>
                  </g>
                {/each}

                <!-- the drop from one layer to the next: the same node, one layer down -->
                {#each panels as panel (panel.layer)}
                  {#if panel.layer > 0}
                    {@const below = panels.find((p) => p.layer === panel.layer - 1)}
                    {@const reached = frame.layer < panel.layer}
                    {@const arriving =
                      next !== null && next.dropped && next.layer === panel.layer - 1}
                    {#if below && (reached || arriving)}
                      {@const node = reached ? layers[panel.layer].kept[0] : frame.results[0]}
                      {@const a = at(panel, node)}
                      {@const b = at(below, node)}
                      {@const grow = reached ? 1 : incoming}
                      {#if grow > 0}
                        <line
                          class="drop"
                          x1={a[0]}
                          y1={a[1]}
                          x2={a[0] + (b[0] - a[0]) * grow}
                          y2={a[1] + (b[1] - a[1]) * grow}
                        />
                      {/if}
                    {/if}
                  {/if}
                {/each}

                {#each panels as panel (panel.layer)}
                  <text
                    class="panel-label"
                    class:is-active={frame.layer === panel.layer}
                    x={panel.x}
                    y={panel.y - 7}
                  >
                    layer {panel.layer} · {graph.nodes_per_layer[panel.layer]} nodes
                  </text>
                {/each}
              </svg>
            {:else}
              <p class="status" style:height={`${height}px`}>Loading the graph…</p>
            {/if}
          </div>

          {#if graph && frame}
            <div class="side">
              <div class="count">
                <p class="side-title">distance computations</p>
                <div class="bar-row">
                  <span class="bar-label">this search</span>
                  <span class="track">
                    <span class="fill is-hnsw" style:width={`${(100 * frame.nDist) / total}%`}
                    ></span>
                  </span>
                  <span class="bar-value">{frame.nDist}</span>
                </div>
                <div class="bar-row">
                  <span class="bar-label">brute force</span>
                  <span class="track"><span class="fill" style:width="100%"></span></span>
                  <span class="bar-value">{total}</span>
                </div>
              </div>
              <div class="kept">
                <p class="side-title">
                  {#if atAnswer}
                    the answer: the {k} nearest kept
                  {:else if frame.layer === 0}
                    kept on layer 0 (at most {Math.max(ef, k)})
                  {:else}
                    kept on layer {frame.layer} (at most 1)
                  {/if}
                </p>
                <div class="chips" role="list">
                  {#each keptShown as node, i (node)}
                    <span class="chip" role="listitem" class:is-top={frame.layer === 0 && i < k}>
                      <span class="chip-id">{node}</span>
                      <span class="chip-d">{fmt(distanceTo(node), 3)}</span>
                    </span>
                  {/each}
                  {#if frame.results.length > keptShown.length}
                    <span class="chip more" role="listitem">
                      +{frame.results.length - keptShown.length} more
                    </span>
                  {/if}
                </div>
                {#if atAnswer}
                  <p class="verdict" class:is-miss={found < k}>
                    {#if found === k}
                      All {k} true nearest neighbors found.
                    {:else}
                      {found} of {k} true nearest neighbors found. A ring in the error color marks each
                      one this search missed.
                    {/if}
                  </p>
                {/if}
              </div>
            </div>
          {/if}
        </div>
      {/snippet}
      {#snippet caption()}
        {#if frame}
          <p class="say">{describeFrame(frame, Math.max(ef, k), k, total)}</p>
        {/if}
      {/snippet}
    </Scene>
  {/key}

  {#snippet readout()}
    {#if graph && run}
      <Readout
        label="distance computations"
        value={`${frame?.nDist ?? 0} of ${total}`}
        hint={atAnswer ? 'whole search' : 'so far'}
        kind="attention"
      />
      <Readout
        label="true neighbors found"
        value={atAnswer ? `${found} of ${k}` : '–'}
        hint={atAnswer ? undefined : 'known at the end'}
        kind={!atAnswer ? 'neutral' : found === k ? 'prob' : 'grad'}
      />
      <Legend
        items={[
          { kind: 'token', label: 'query', mark: 'dot' },
          { kind: 'vector', label: 'measured', mark: 'dot' },
          { kind: 'attention', label: 'expanding, expanded (ring)', mark: 'line' },
          { kind: 'prob', label: 'kept', mark: 'dot' },
          { kind: 'neutral', label: 'true neighbor (ring)', mark: 'dash' },
          { kind: 'prob', label: 'found (ring)', mark: 'line' },
          { kind: 'grad', label: 'missed (ring)', mark: 'line' },
        ]}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if graph}
      <Segmented
        label={preset >= 0 ? 'Preset query' : 'Preset query (yours is placed)'}
        options={presetOptions}
        value={String(preset)}
        onchange={choosePreset}
      />
      <Slider
        label="`ef`, nodes kept on layer 0"
        value={ef}
        min={k}
        max={30}
        step={1}
        kind="prob"
        width="12rem"
        format={(v) => String(v)}
        oninput={setEf}
      />
      <Slider
        label="Query x"
        value={query[0]}
        min={0}
        max={1}
        step={0.01}
        kind="token"
        width="9rem"
        format={(v) => fmt(v, 2)}
        oninput={(v) => place([v, query[1]], 'end')}
      />
      <Slider
        label="Query y"
        value={query[1]}
        min={0}
        max={1}
        step={0.01}
        kind="token"
        width="9rem"
        format={(v) => fmt(v, 2)}
        oninput={(v) => place([query[0], v], 'end')}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    display: grid;
    place-items: center;
    color: var(--text-2);
    font-family: var(--font-body);
  }
  .layout {
    display: grid;
    gap: var(--sp-4);
    grid-template-columns: minmax(0, 1fr);
    align-items: start;
  }
  .layout.two {
    grid-template-columns: minmax(0, 1fr) 17rem;
    max-width: 62rem;
    margin-inline: auto;
  }
  /* The video is 720px high: a smaller drawing leaves room for the whole legend. */
  :global(.instrument.is-capture) .layout.two {
    max-width: 55rem;
  }
  .drawing {
    min-width: 0;
  }
  svg {
    display: block;
    overflow: visible;
  }
  .panel {
    cursor: crosshair;
  }
  .panel-label {
    paint-order: stroke;
    stroke: var(--inst-bg);
    stroke-width: 5px;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    fill: var(--text-3);
  }
  .panel-label.is-active {
    fill: var(--text);
  }
  .frame {
    fill: var(--surface-sunk);
    stroke: var(--line);
  }
  .frame.is-active {
    stroke: var(--text-2);
    stroke-width: 1.5;
  }
  .ghost {
    fill: var(--grid-strong);
  }
  .links {
    fill: none;
    stroke: var(--line-strong);
    stroke-width: 1;
    opacity: 0.8;
  }
  .links.dense {
    opacity: 0.45;
  }
  .node {
    stroke: var(--surface-sunk);
    stroke-width: 1.5;
  }
  .reach {
    fill: color-mix(in oklab, var(--c-prob) 7%, transparent);
    stroke: var(--c-prob);
    stroke-width: 1;
    stroke-dasharray: 3 3;
  }
  .walk {
    fill: none;
    stroke: var(--c-attention);
    stroke-width: 2.5;
    stroke-linejoin: round;
    stroke-linecap: round;
    opacity: 0.55;
  }
  .probe {
    stroke: var(--c-attention);
    stroke-width: 2;
    stroke-linecap: round;
  }
  .answer {
    stroke: var(--c-prob);
    stroke-width: 2;
    stroke-linecap: round;
  }
  .expanded {
    fill: none;
    stroke: var(--c-attention);
    stroke-width: 1.5;
    opacity: 0.7;
  }
  .current {
    fill: none;
    stroke: var(--c-attention);
    stroke-width: 2.5;
  }
  .current.is-stop {
    stroke-dasharray: 3 3;
  }
  .truth {
    fill: none;
    stroke: var(--text-2);
    stroke-width: 1.5;
    stroke-dasharray: 2 3;
  }
  .truth.is-found {
    stroke: var(--c-prob);
    stroke-dasharray: none;
    stroke-width: 2;
  }
  .truth.is-missed {
    stroke: var(--c-grad);
    stroke-dasharray: none;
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
  .drop {
    stroke: var(--c-attention);
    stroke-width: 1.5;
    stroke-dasharray: 4 4;
    opacity: 0.8;
    pointer-events: none;
  }

  .side {
    display: grid;
    gap: var(--sp-4);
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
    grid-template-columns: 6.2rem minmax(0, 1fr) 2.4rem;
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
  .fill.is-hnsw {
    background: var(--c-attention);
  }
  .bar-value {
    text-align: right;
    color: var(--text);
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1);
  }
  .chip {
    display: inline-flex;
    gap: var(--sp-2);
    align-items: baseline;
    padding: 0.15em 0.5em;
    border-radius: var(--r-chip);
    border: 1px solid color-mix(in oklab, var(--c-prob) 55%, transparent);
    background: color-mix(in oklab, var(--c-prob) 10%, transparent);
    color: var(--text);
  }
  .chip.is-top {
    background: color-mix(in oklab, var(--c-prob) 30%, transparent);
  }
  .chip.more {
    border-color: var(--line);
    background: none;
    color: var(--text-3);
  }
  .chip-d {
    color: var(--text-2);
    font-size: var(--fs-00);
  }
  .verdict {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    color: var(--text);
  }
  .verdict.is-miss {
    color: var(--text);
    border-left: 3px solid var(--c-grad);
    padding-left: var(--sp-2);
  }
  .say {
    margin: 0;
    min-height: 3.2em;
  }
  @media (max-width: 520px) {
    .say {
      min-height: 5.6em;
    }
  }
</style>
