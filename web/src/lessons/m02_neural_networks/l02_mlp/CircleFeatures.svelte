<!--
  CircleFeatures: what the three hidden neurons of a trained 2-3-1 network
  respond to on the circles dataset, how the output neuron combines them, and
  the arithmetic for one point inside the ring and one outside.

  Data: circle_features.json (the trained network, a 40 × 40 map per neuron,
  two probe points) and datasets.json, both written by
  lessons/m02_neural_networks/l02_mlp/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, ElementSize } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import Plane from '../_shared/Plane.svelte';
  import Field from '../_shared/Field.svelte';
  import ClassLegend from '../_shared/ClassLegend.svelte';

  const LESSON = 'm02_neural_networks/l02_mlp';
  type ProbeName = 'inside' | 'outside';

  interface Probe {
    x: [number, number];
    hidden: number[];
    z: number;
    p: number;
  }
  interface Features {
    sizes: number[];
    steps: number;
    accuracy: number;
    params: { W: number[][]; b: number[] }[];
    map_size: number;
    hidden_maps: number[][][];
    output_map: number[][];
    probes: Record<ProbeName, Probe>;
  }
  interface Datasets {
    domain: [number, number];
    datasets: { circles: { x: number[][]; y: number[] } };
  }

  const PROBES: { value: ProbeName; label: string }[] = [
    { value: 'inside', label: 'A point inside' },
    { value: 'outside', label: 'A point outside' },
  ];

  let features = $state<Features | null>(null);
  let data = $state<Datasets | null>(null);
  let which = $state<ProbeName>('inside');

  const box = new ElementSize(600, 300);

  onMount(async () => {
    [features, data] = await Promise.all([
      loadData<Features>(LESSON, 'circle_features'),
      loadData<Datasets>(LESSON, 'datasets'),
    ]);
  });

  const domain = $derived<[number, number]>(data?.domain ?? [-1.3, 1.3]);
  const n = $derived(features?.map_size ?? 40);
  const hiddenMaps = $derived(features?.hidden_maps.map((m) => Float64Array.from(m.flat())) ?? []);
  const outputMap = $derived(features ? Float64Array.from(features.output_map.flat()) : null);
  const points = $derived(data ? Float64Array.from(data.datasets.circles.x.flat()) : undefined);
  const labels = $derived(data?.datasets.circles.y);
  const probe = $derived(features?.probes[which] ?? null);
  const outW = $derived(features?.params[1].W[0] ?? []);
  const outB = $derived(features?.params[1].b[0] ?? 0);

  // Layout: three small maps and the output map in one row when there is room,
  // otherwise the three maps in a row and the output underneath.
  const stacked = $derived(box.width < 520);
  const small = $derived(
    Math.floor(stacked ? (box.width - 2 * 12) / 3 : Math.min(120, (box.width - 5 * 14) / 5)),
  );
  const big = $derived(Math.floor(stacked ? Math.min(box.width, 300) : small * 1.9));

  /** Position of the probe inside a map of `size` pixels. */
  const px = $derived((size: number) =>
    probe ? ((probe.x[0] - domain[0]) / (domain[1] - domain[0])) * size : 0,
  );
  const py = $derived((size: number) =>
    probe ? size - ((probe.x[1] - domain[0]) / (domain[1] - domain[0])) * size : 0,
  );

  const signed = (v: number, digits = 2) => (v < 0 ? `(${fmt(v, digits)})` : fmt(v, digits));
  const says = (h: number) => (h < 0 ? 'off' : 'on');
</script>

<Piece
  id="circle-features"
  title="Three edges make a ring"
  data="real"
  prompt="Switch between the two points and watch which hidden neuron changes its mind."
  source="lessons/m02_neural_networks/l02_mlp/export.py"
  width="text"
  onreset={() => (which = 'inside')}
  grid={false}
>
  <div class="figure" use:box.observe>
    <div class="row" class:is-stacked={stacked}>
      <div class="hidden-row">
        {#each hiddenMaps as map, j (j)}
          <figure class="cell">
            <div class="map" style:width={`${small}px`} style:height={`${small}px`}>
              <Field
                values={map}
                size={n}
                lo={-1}
                hi={1}
                token="--c-vector"
                label={`What hidden neuron ${j + 1} responds to`}
              />
              {#if probe}
                <span
                  class="probe"
                  style:left={`${px(small)}px`}
                  style:top={`${py(small)}px`}
                  aria-hidden="true"
                ></span>
              {/if}
            </div>
            <figcaption>
              <span class="name">h{j + 1}</span>
              {#if probe}<b>{fmt(probe.hidden[j], 3)}</b>{/if}
            </figcaption>
          </figure>
        {/each}
      </div>

      <div class="arrow" aria-hidden="true">{stacked ? '↓' : '→'}</div>

      <figure class="cell">
        <div class="map-big" style:width={`${big}px`}>
          <Plane
            size={big}
            {domain}
            label="The network's output over the plane, with the circles dataset on top"
            field={{ values: outputMap, size: n, lo: 0, hi: 1, token: '--c-prob' }}
            {points}
            {labels}
            radius={2.5}
          >
            {#snippet marks(sx, sy)}
              {#if probe}
                {@const cx = sx(probe.x[0])}
                {@const cy = sy(probe.x[1])}
                <!-- Crosshair to the edges, so the point is found among 200 others. -->
                <g class="probe-mark" aria-hidden="true">
                  <line class="hair-back" x1={0} x2={big} y1={cy} y2={cy} />
                  <line class="hair-back" x1={cx} x2={cx} y1={0} y2={big} />
                  <line class="hair" x1={0} x2={big} y1={cy} y2={cy} />
                  <line class="hair" x1={cx} x2={cx} y1={0} y2={big} />
                  <circle class="ring-back" {cx} {cy} r="9" />
                  <circle class="ring" {cx} {cy} r="9" />
                </g>
              {/if}
            {/snippet}
          </Plane>
        </div>
        <figcaption>
          <span class="name">output p</span>
          {#if probe}<b>{fmt(probe.p, 3)}</b>{/if}
        </figcaption>
      </figure>
    </div>

    {#if probe}
      <div class="math">
        <p>
          x = ({fmt(probe.x[0], 1)}, {fmt(probe.x[1], 1)}): the three hidden neurons say
          {#each probe.hidden as h, j (j)}
            <b class="vec">{fmt(h, 3)}</b>{j < 2 ? ', ' : ''}
          {/each}
          ({probe.hidden.map(says).join(', ')}).
        </p>
        <p>
          z =
          {#each probe.hidden as h, j (j)}
            <b class="par">{signed(outW[j])}</b>·<b class="vec">{signed(h, 3)}</b>
            {' + '}
          {/each}
          <b class="par">{signed(outB)}</b>
          ≈ <b>{fmt(probe.z, 2)}</b>
        </p>
        <p>
          p = sigmoid({fmt(probe.z, 2)}) = <b class="prob">{fmt(probe.p, 3)}</b>, so the network
          says class {probe.p >= 0.5 ? 1 : 0}.
        </p>
      </div>
    {/if}

    <div class="legends">
      <ClassLegend one="class 1 (ring)" zero="class 0 (middle)" field="P(class 1)" />
      <p class="ramp-legend">
        h1, h2, h3: activation
        <span class="end">−1</span>
        <span class="ramp" aria-hidden="true"></span>
        <span class="end">1</span>
      </p>
    </div>
  </div>

  {#snippet controls()}
    <Segmented label="Point" bind:value={which} options={PROBES} />
  {/snippet}
</Piece>

<style>
  .figure {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    min-width: 0;
  }
  .row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 14px;
    min-width: 0;
  }
  .row.is-stacked {
    flex-direction: column;
  }
  .hidden-row {
    display: flex;
    gap: 12px;
    min-width: 0;
  }
  .cell {
    margin: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--sp-2);
    min-width: 0;
  }
  .map-big {
    position: relative;
  }
  .map {
    position: relative;
    border-radius: var(--r-chip);
    outline: 1px solid var(--line);
    overflow: hidden;
  }
  .probe {
    position: absolute;
    width: 12px;
    height: 12px;
    margin: -6px 0 0 -6px;
    border-radius: 50%;
    border: 2px solid var(--text);
    box-shadow: 0 0 0 2px var(--surface);
  }
  .probe-mark {
    pointer-events: none;
  }
  .hair-back {
    stroke: var(--surface);
    stroke-width: 3;
    opacity: 0.6;
  }
  .hair {
    stroke: var(--text);
    stroke-width: 1;
    stroke-dasharray: 3 3;
  }
  .ring-back {
    fill: none;
    stroke: var(--surface);
    stroke-width: 6;
  }
  .ring {
    fill: none;
    stroke: var(--text);
    stroke-width: 2.5;
  }
  .legends {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2) var(--sp-4);
    align-items: center;
  }
  .ramp-legend {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .ramp-legend .ramp {
    width: 3.5rem;
    height: 0.6rem;
    border-radius: 2px;
    border: 1px solid var(--line);
    background: linear-gradient(90deg, var(--surface), var(--c-vector));
  }
  .ramp-legend .end {
    color: var(--text-3);
  }
  figcaption {
    display: flex;
    gap: 0.6em;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  figcaption b {
    color: var(--text);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .arrow {
    font-family: var(--font-mono);
    font-size: var(--fs-3);
    color: var(--text-3);
  }
  .math {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    line-height: 1.7;
    color: var(--text-2);
  }
  .math p {
    margin: 0;
  }
  .math b {
    color: var(--text);
    font-weight: 600;
  }
  .math .vec {
    box-shadow: inset 0 -2px 0 var(--c-vector);
  }
  .math .par {
    box-shadow: inset 0 -2px 0 var(--c-param);
  }
  .math .prob {
    box-shadow: inset 0 -2px 0 var(--c-prob);
  }
</style>
