<!--
  Three classic classifiers on the same 200 points. The learner picks one, turns its single
  knob and watches the plane being divided, with training and test accuracy beside it.
  Every grid and every accuracy is exported from the lesson's from-scratch Python.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { ElementSize, Piece, Readout, Segmented, Slider, Tooltip } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LEVELS, halfLine, shadePaths } from './plane';

  const LESSON = 'm01_learning_from_data/l04_classic_algorithms';

  interface Setting {
    value: number;
    train: number;
    test: number;
    percent: number[];
    leaves?: number;
    /** The tree's regions: x from, x to, y from, y to, percent of class 1. */
    boxes?: [number, number, number, number, number][];
  }
  type ModelName = 'tree' | 'forest' | 'knn';
  interface Plane {
    extent: number;
    cells: number;
    points: { x: number[]; y: number[]; label: number[] };
    n_test: number;
    models: Record<ModelName, Setting[]>;
    splits: { depth: number; line: [number, number, number, number] }[];
  }

  const MODELS = [
    { value: 'tree', label: 'Tree' },
    { value: 'forest', label: 'Forest' },
    { value: 'knn', label: 'k-NN' },
  ] as const;
  const KNOB: Record<ModelName, string> = {
    tree: 'Questions in a row (depth)',
    forest: 'Trees that vote',
    knn: 'Neighbors that vote (k)',
  };
  const START: Record<ModelName, number> = { tree: 1, forest: 0, knn: 0 };
  const NOTE: Record<ModelName, string> = {
    tree: 'Each line is one yes-or-no question about x₁ or x₂. It only cuts the region that reached it.',
    forest:
      'Every tree here is grown to depth 12 on its own resampled copy of the points. The shade is the average of their answers.',
    knn: 'Nothing was trained. Each spot of the plane looks up its nearest training points and takes the share of class 1.',
  };

  const PROMPT: Record<ModelName, string> = {
    tree: 'Give the tree more questions, one at a time. Stop when you think it is at its best, then read the test accuracy.',
    forest: 'Add trees and watch the hard corners of the first one soften.',
    knn: 'Start at one neighbor and add more. When does the island around a single odd point disappear?',
  };

  let plane = $state<Plane | null>(null);
  let model = $state<ModelName>('tree');
  let index = $state(START.tree);

  onMount(async () => {
    plane = await loadData<Plane>(LESSON, 'plane');
  });

  const settings = $derived(plane?.models[model] ?? []);
  const current = $derived(settings[Math.min(index, settings.length - 1)]);
  const best = $derived(Math.max(...settings.map((s) => s.test)));
  // The slider skips some depths, so everything asked since the last stop counts as new.
  const previous = $derived(settings[index - 1]?.value ?? 0);

  const box = new ElementSize(900, 420);
  const wide = $derived(box.width >= 700);
  const size = $derived(Math.max(240, Math.min(wide ? box.width * 0.48 : box.width, 440)));
  const extent = $derived(plane?.extent ?? 1.6);
  const px = (v: number) => ((v + extent) / (2 * extent)) * size;
  const py = (v: number) => ((extent - v) / (2 * extent)) * size;
  const shades = $derived(plane && current ? shadePaths(current.percent, plane.cells, size) : []);
  const lines = $derived(
    plane && model === 'tree' && current
      ? plane.splits.filter((s) => s.depth <= current.value)
      : [],
  );

  const boundary = $derived(plane && current ? halfLine(current.percent, plane.cells, size) : '');

  // Accuracy chart: one position per setting, because the settings are not evenly spaced.
  const C = { left: 44, right: 14, top: 12, bottom: 40 };
  const chartW = $derived(wide ? box.width - size - 28 : box.width);
  const chartH = $derived(wide ? 370 : 230);
  const LOW = 0.5;
  const cx = (i: number) =>
    C.left + (i / Math.max(1, settings.length - 1)) * (chartW - C.left - C.right);
  const cy = (v: number) =>
    chartH - C.bottom - ((v - LOW) / (1 - LOW)) * (chartH - C.top - C.bottom);
  const path = (key: 'train' | 'test') =>
    settings.map((s, i) => `${i ? 'L' : 'M'}${cx(i).toFixed(1)} ${cy(s[key]).toFixed(1)}`).join('');

  function choose(name: ModelName) {
    index = START[name];
  }
  function reset() {
    model = 'tree';
    index = START.tree;
  }
  let hovered = $state<number | null>(null);
  function settingAt(event: PointerEvent): number {
    const rect = (event.currentTarget as SVGElement).getBoundingClientRect();
    const share = (event.clientX - rect.left - C.left) / (chartW - C.left - C.right);
    return Math.round(Math.max(0, Math.min(1, share)) * (settings.length - 1));
  }
</script>

<Piece
  id="plane-divider"
  title="Three ways to divide the plane"
  data="real"
  prompt={PROMPT[model]}
  source={`lessons/m01_learning_from_data/l04_classic_algorithms/${model === 'knn' ? 'neighbors' : 'tree'}.py`}
  grid={false}
  onreset={reset}
>
  <div class="layout" class:is-wide={wide} use:box.observe>
    {#if plane && current}
      <div class="main">
        <p class="chart-title">200 training points and the model's answer everywhere</p>
        <svg
          width={size}
          height={size}
          role="img"
          aria-label={`The plane as divided by ${model} at setting ${current.value}`}
        >
          {#if model === 'tree' && current.boxes}
            {#each current.boxes as [x0, x1, y0, y1, percent], i (i)}
              <rect
                class="shade"
                x={px(x0)}
                y={py(y1)}
                width={px(x1) - px(x0)}
                height={py(y0) - py(y1)}
                style={`opacity: ${(percent / 100) * 0.55}`}
              />
            {/each}
          {:else}
            {#each shades as d, level (level)}
              {#if d && level > 0}
                <path {d} class="shade" style={`opacity: ${(level / LEVELS) * 0.55}`} />
              {/if}
            {/each}
            <path class="half" d={boundary} />
          {/if}
          {#each lines as split, i (i)}
            <line
              class="split"
              class:is-new={split.depth > previous}
              x1={px(split.line[0])}
              y1={py(split.line[1])}
              x2={px(split.line[2])}
              y2={py(split.line[3])}
            />
          {/each}
          {#each plane.points.x as x, i (i)}
            <circle
              class="point"
              class:is-one={plane.points.label[i] === 1}
              cx={px(x)}
              cy={py(plane.points.y[i])}
              r={size > 330 ? 4 : 3.2}
            />
          {/each}
          <rect class="frame" x="0.5" y="0.5" width={size - 1} height={size - 1} />
          <text class="tick on-plane" x={size - 8} y={size - 8} text-anchor="end">x₁ →</text>
          <text class="tick on-plane" x="8" y="16">↑ x₂</text>
        </svg>
      </div>
      <div class="side">
        <p class="chart-title">Share of points it gets right</p>
        <div class="hover">
          <svg
            class="chart"
            width={chartW}
            height={chartH}
            role="img"
            aria-label="Training and test accuracy at every setting of the knob"
            onpointerdown={(e) => (index = settingAt(e))}
            onpointermove={(e) => (hovered = settingAt(e))}
            onpointerleave={() => (hovered = null)}
          >
            {#each [0.5, 0.75, 1] as tick (tick)}
              <line class="rule" x1={C.left} x2={chartW - C.right} y1={cy(tick)} y2={cy(tick)} />
              <text class="tick" x={C.left - 6} y={cy(tick) + 4} text-anchor="end">
                {fmtPct(tick, 0)}
              </text>
            {/each}
            {#each settings as s, i (s.value)}
              <text
                class="tick"
                class:is-here={i === index}
                x={cx(i)}
                y={chartH - C.bottom + 17}
                text-anchor="middle"
              >
                {s.value}
              </text>
            {/each}
            <text class="tick" x={(C.left + chartW) / 2} y={chartH - 5} text-anchor="middle">
              {model === 'tree' && !wide ? 'depth' : KNOB[model].toLowerCase().replace(' (k)', '')} ·
              not to scale
            </text>
            <line class="guide" x1={cx(index)} x2={cx(index)} y1={C.top} y2={chartH - C.bottom} />
            <path class="train" d={path('train')} />
            <path class="test" d={path('test')} />
            <circle class="train-dot" cx={cx(index)} cy={cy(current.train)} r="4.5" />
            <circle class="test-dot" cx={cx(index)} cy={cy(current.test)} r="5" />
          </svg>
          {#if hovered !== null && settings[hovered]}
            <Tooltip x={cx(hovered)} y={cy(settings[hovered].test)} bound={chartW} visible>
              {settings[hovered].value}: training {fmtPct(settings[hovered].train, 1)}, new
              {fmtPct(settings[hovered].test, 1)}
            </Tooltip>
          {/if}
        </div>
        <p class="note">{NOTE[model]}</p>
      </div>
    {:else}
      <p class="loading">Loading…</p>
    {/if}
  </div>

  {#snippet readout()}
    <Readout label="right on training points" value={current ? fmtPct(current.train, 1) : '–'} />
    <Readout
      label="right on 1,000 new points"
      value={current ? fmtPct(current.test, 1) : '–'}
      kind="prob"
      large
      hint={current && current.test === best ? 'the best here' : ''}
    />
    {#if model === 'tree'}
      <Readout label="regions" value={String(current?.leaves ?? '–')} />
    {/if}
    <ul class="key" aria-label="Legend">
      <li>
        <svg width="14" height="14" aria-hidden="true">
          <circle class="point is-one" cx="7" cy="7" r="4.5" />
        </svg>
        class 1
      </li>
      <li>
        <svg width="14" height="14" aria-hidden="true">
          <circle class="point" cx="7" cy="7" r="4.5" />
        </svg>
        class 0
      </li>
      <li><span class="key-ramp"></span>share of class 1</li>
      {#if model === 'tree'}
        <li><span class="key-line is-question"></span>a question</li>
      {:else}
        <li><span class="key-line is-half"></span>one half: the answer flips</li>
      {/if}
      <li><span class="key-line is-dashed"></span>chart: training</li>
      <li><span class="key-line"></span>chart: new points</li>
    </ul>
  {/snippet}

  {#snippet controls()}
    <Segmented label="Model" bind:value={model} options={MODELS} onchange={choose} />
    <Slider
      label={KNOB[model]}
      bind:value={index}
      min={0}
      max={Math.max(1, settings.length - 1)}
      step={1}
      format={(i) => String(settings[i]?.value ?? '')}
    />
  {/snippet}
</Piece>

<style>
  .layout {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    align-items: center;
    min-width: 0;
    min-height: 15rem;
  }
  .layout.is-wide {
    flex-direction: row;
    align-items: flex-start;
    gap: 28px;
  }
  svg {
    display: block;
    flex: none;
  }
  .chart {
    cursor: pointer;
  }
  .chart-title {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .shade {
    fill: var(--c-prob);
  }
  .half {
    fill: none;
    stroke: var(--text);
    stroke-width: 1.5;
  }
  .split {
    stroke: var(--c-param);
    stroke-width: 1.5;
  }
  .split.is-new {
    stroke-width: 3;
  }
  .frame {
    fill: none;
    stroke: var(--line);
  }
  /* Class by shape, as in the classification lesson: filled is class 1, hollow is class 0. */
  .point {
    fill: var(--surface);
    stroke: var(--c-token);
    stroke-width: 1.75;
  }
  .point.is-one {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 1;
  }
  .rule {
    stroke: var(--grid-strong);
  }
  .guide {
    stroke: var(--text-3);
    stroke-dasharray: 2 3;
  }
  .tick {
    fill: var(--text-3);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .tick.on-plane {
    fill: var(--text);
    stroke: var(--surface);
    stroke-width: 3;
    paint-order: stroke;
  }
  .tick.is-here {
    fill: var(--text);
  }
  .train,
  .test {
    fill: none;
    stroke-width: 2.5;
    stroke-linejoin: round;
  }
  .train {
    stroke: var(--text-2);
    stroke-dasharray: 5 4;
    stroke-width: 1.75;
  }
  .test {
    stroke: var(--c-prob);
  }
  .train-dot {
    fill: var(--surface);
    stroke: var(--text-2);
    stroke-width: 2;
  }
  .test-dot {
    fill: var(--c-prob);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .note {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
  }
  .is-wide .note {
    min-height: 4.4em;
  }
  .hover {
    position: relative;
  }
  .main {
    flex: none;
  }
  .side {
    flex: 1 1 0;
    min-width: 0;
  }
  .key {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: 0;
    padding: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key li {
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
    margin: 0;
    white-space: nowrap;
  }
  .key-line {
    width: 1.2rem;
    border-top: 2.5px solid var(--c-prob);
  }
  .key-line.is-half {
    border-top: 1.5px solid var(--text);
  }
  .key-line.is-question {
    border-top-color: var(--c-param);
  }
  .key-line.is-dashed {
    border-top: 2px dashed var(--text-2);
  }
  .key-ramp {
    width: 1rem;
    height: 0.8rem;
    border-radius: 2px;
    background: color-mix(in oklab, var(--c-prob) 55%, transparent);
  }
  .loading {
    margin: auto;
    color: var(--text-3);
  }
</style>
