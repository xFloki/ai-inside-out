<!--
  Truncation: what happens when a chunk is longer than the embedding model reads.
  Every page of the handbook is one chunk. Each dot is a question: across, how many tokens
  into its page the evidence ends; up, the rank at which retrieval returns that page.
  The learner moves the model's token limit; evidence to the right of the line was never read.
  Data: truncation.json (the experiment in evaluate.py) and the question texts of sweep.json.

    <Truncation client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { scaleLinear, scaleLog } from 'd3-scale';
  import { Piece, Segmented, Readout, Legend, Axes, axisMargin, ElementSize } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    LESSON,
    dodge,
    truncationPoints,
    type SweepFile,
    type TruncationFile,
    type TruncationPoint,
  } from './chunking';

  const HEIGHT = 300;
  const RANK_TICKS = [1, 2, 3, 5, 10, 24];
  const TIP_WIDTH = 272;

  let file = $state<TruncationFile | null>(null);
  let texts = $state<Record<string, string>>({});
  let failed = $state('');
  let limitIdx = $state(2); // 256, what the model does by default
  let hovered = $state<TruncationPoint | null>(null);
  const box = new ElementSize(640, HEIGHT);

  onMount(() => {
    Promise.all([
      loadData<TruncationFile>(LESSON, 'truncation'),
      loadData<SweepFile>(LESSON, 'sweep'),
    ])
      .then(([t, s]) => {
        file = t;
        texts = Object.fromEntries(s.questions.map((q) => [q.id, q.question]));
      })
      .catch((error: Error) => (failed = error.message));
  });

  const limit = $derived(file ? file.limits[limitIdx] : 256);
  const result = $derived(file ? file.results[limitIdx] : null);
  const points = $derived(file ? truncationPoints(file, limitIdx) : []);
  const titles = $derived(
    file
      ? Object.fromEntries(file.pages.map((p) => [p.id, p.title]))
      : ({} as Record<string, string>),
  );
  const longest = $derived(file ? Math.max(...file.pages.map((p) => p.tokens)) : 400);
  const worst = $derived(file ? Math.max(...file.questions.flatMap((q) => q.ranks)) : 24);

  const xLabel = 'where the evidence ends in its page (tokens)';
  const yLabel = 'rank of the page (1 is best)';
  const margin = $derived(axisMargin({ yTickLabels: RANK_TICKS.map(String), xLabel, yLabel }));
  const width = $derived(box.width);
  const x = $derived(
    scaleLinear()
      .domain([0, Math.ceil(longest / 50) * 50])
      .range([margin.left, Math.max(margin.left + 20, width - margin.right - 8)]),
  );
  const y = $derived(
    scaleLog()
      .domain([worst * 1.15, 0.6])
      .range([HEIGHT - margin.bottom, margin.top]),
  );
  /** Questions with almost the same position and rank sit side by side, not on top. */
  const lift = $derived(
    dodge(
      points.map((p) => ({ x: x(p.token), row: p.rank })),
      10,
      10,
    ),
  );
  /** Two places of the limit go to the special tokens, so the text gets limit − 2. */
  const edge = $derived(Math.min(x(limit - 2), x.range()[1]));
  const allRead = $derived(limit - 2 >= longest);

  /** Questions whose evidence lies past the default limit: the same dots at every setting. */
  const late = $derived(
    file ? truncationPoints(file, file.limits.indexOf(file.max_tokens)).filter((p) => !p.seen) : [],
  );
  const lateIds = $derived(new Set(late.map((p) => p.id)));
  const lateFirst = $derived(points.filter((p) => lateIds.has(p.id) && p.rank === 1).length);

  /** The hover box: as wide as fits, centered on the dot, kept inside the plot. */
  const tip = $derived.by(() => {
    if (!hovered) return null;
    const w = Math.min(TIP_WIDTH, width - 8);
    const px = x(hovered.token);
    const py = y(hovered.rank);
    return {
      width: w,
      left: Math.max(4, Math.min(px - w / 2, width - w - 4)),
      top: py,
      below: py < 110,
    };
  });

  const recall = (v: number | null | undefined) =>
    v === null || v === undefined ? '–' : fmt(v, 2);

  function reset() {
    limitIdx = 2;
    hovered = null;
  }
</script>

<Piece
  id="truncation"
  title="The model stops reading"
  data="real"
  width="text"
  grid={false}
  prompt="Each page is one chunk. Lower the limit to 64 tokens and watch the dots right of the line sink, then raise it to 512."
  source="lessons/m07_rag/l02_chunking/evaluate.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file || !result}
    <p class="status">Loading…</p>
  {:else}
    <div class="plot" use:box.observe>
      <svg
        {width}
        height={HEIGHT}
        role="img"
        aria-label={`Rank of the right page for 46 questions against the position of the evidence, with a token limit of ${limit}. ${result.unseen.n} questions have evidence the model did not read.`}
      >
        {#if !allRead}
          <rect
            class="unread"
            x={edge}
            y={margin.top}
            width={Math.max(0, x.range()[1] - edge)}
            height={HEIGHT - margin.bottom - margin.top}
          />
        {/if}
        <Axes
          {x}
          {y}
          {width}
          height={HEIGHT}
          {margin}
          yTicks={RANK_TICKS.filter((t) => t <= worst)}
          yFormat={(v) => String(v)}
          xFormat={(v) => String(v)}
          {xLabel}
          {yLabel}
        />
        {#if !allRead}
          <line class="limit" x1={edge} x2={edge} y1={margin.top} y2={HEIGHT - margin.bottom} />
          <text class="limit-label" x={edge + 6} y={margin.top + 12}>not read</text>
          <text class="limit-label is-left" x={edge - 6} y={margin.top + 12} text-anchor="end">
            read
          </text>
        {/if}
        {#each points as p, i (p.id)}
          {@const cy = y(p.rank) + lift[i]}
          <!-- svelte-ignore a11y_no_static_element_interactions -->
          <g
            class="dot"
            class:is-unseen={!p.seen}
            class:is-on={hovered?.id === p.id}
            onpointerenter={() => (hovered = p)}
            onpointerleave={() => (hovered = null)}
          >
            <circle class="hit" cx={x(p.token)} {cy} r="11" />
            {#if lateIds.has(p.id)}
              <circle class="late" cx={x(p.token)} {cy} r="8.5" />
            {/if}
            <circle class="disc" cx={x(p.token)} {cy} r="5" />
          </g>
        {/each}
      </svg>
      {#if hovered && tip}
        <!-- The kit Tooltip keeps its text on one line; a question is longer than a phone is wide. -->
        <div
          class={['tip', tip.below && 'is-below']}
          style:left={`${tip.left}px`}
          style:top={`${tip.top}px`}
          style:width={`${tip.width}px`}
          role="status"
        >
          <strong>{texts[hovered.id] ?? hovered.id}</strong>
          <span class="tip-line">
            “{titles[hovered.doc]}”, evidence ends at token {hovered.token}
          </span>
          <span class="tip-line">
            {hovered.seen ? 'read by the model' : 'not read by the model'}, page at rank {hovered.rank}
          </span>
        </div>
      {/if}
    </div>
  {/if}

  {#snippet readout()}
    {#if result}
      <Readout label="recall@1, all 46" value={recall(result.recall_at_1)} kind="attention" />
      <Readout
        label="recall@1, evidence read"
        value={recall(result.seen.recall_at_1)}
        kind="token"
        hint={`${result.seen.n} questions`}
      />
      <Readout
        label="recall@1, evidence not read"
        value={recall(result.unseen.recall_at_1)}
        kind="grad"
        hint={`${result.unseen.n} questions`}
      />
      <Readout label="ringed dots at rank 1" value={`${lateFirst} of ${late.length}`} />
      <Legend
        items={[
          { kind: 'token', label: 'evidence inside what the model read', mark: 'dot' },
          { kind: 'grad', label: 'evidence past the limit', mark: 'dot' },
        ]}
      />
      <span class="ring-key"><span class="ring"></span>ring: past the default limit of 256</span>
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if file}
      <Segmented
        label="The model reads"
        bind:value={limitIdx}
        options={file.limits.map((l, i) => ({
          value: i,
          label: l === file?.max_tokens ? `${l} tokens (default)` : `${l} tokens`,
        }))}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .plot {
    position: relative;
    min-width: 0;
  }
  svg {
    display: block;
    overflow: visible;
  }
  .unread {
    fill: color-mix(in oklab, var(--c-grad) 10%, transparent);
  }
  .limit {
    stroke: var(--text-2);
    stroke-width: 2;
    stroke-dasharray: 5 4;
  }
  .limit-label {
    fill: var(--text-2);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .hit {
    fill: transparent;
  }
  .late {
    fill: none;
    stroke: var(--text);
    stroke-width: 1.5;
  }
  .ring-key {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    color: var(--text-2);
    font-size: var(--fs-00);
  }
  .ring {
    width: 12px;
    height: 12px;
    border: 1.5px solid var(--text);
    border-radius: 50%;
  }
  .disc {
    fill: var(--c-token);
    stroke: var(--surface);
    stroke-width: 2;
  }
  .dot.is-unseen .disc {
    fill: var(--c-grad);
  }
  .dot.is-on .disc {
    stroke: var(--text);
  }
  .tip {
    position: absolute;
    z-index: 5;
    transform: translateY(calc(-100% - 12px));
    padding: 0.35rem 0.55rem;
    border-radius: var(--r-chip);
    border: 1px solid var(--line);
    background: var(--surface-raised);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    line-height: 1.4;
    font-variant-numeric: tabular-nums;
    pointer-events: none;
    box-shadow: 0 6px 16px -6px color-mix(in oklab, var(--inst-bg) 50%, transparent);
  }
  .tip.is-below {
    transform: translateY(14px);
  }
  .tip-line {
    display: block;
    color: var(--text-2);
  }
</style>
