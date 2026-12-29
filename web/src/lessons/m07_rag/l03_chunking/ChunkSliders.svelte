<!--
  ChunkSliders: one handbook page with its chunks drawn as bands over the real text.
  The learner picks a chunker, a size and an overlap, and sees where the boundaries fall,
  whether the sentence that answers a question survives, at which rank retrieval returns it,
  and what the same setting does to all 46 questions (the heatmap and the readouts).
  Every number comes from sweep.json and document.json.

    <ChunkSliders client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Segmented, Readout, Heatmap, ElementSize } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import {
    LESSON,
    SOURCE,
    countWords,
    evidenceState,
    findSpan,
    holders,
    overlapWords,
    segments,
    toSpans,
    type DocumentFile,
    type MetricId,
    type StrategyId,
    type Segment,
    type SweepFile,
  } from './chunking';

  type ShownMetric = 'recall_at_1' | 'recall_at_3' | 'mrr' | 'cut';

  const METRICS: { value: ShownMetric; label: string; long: string }[] = [
    { value: 'recall_at_1', label: 'Recall@1', long: 'Recall@1' },
    { value: 'recall_at_3', label: 'Recall@3', long: 'Recall@3' },
    { value: 'mrr', label: 'MRR', long: 'MRR' },
    { value: 'cut', label: 'Cut', long: 'Share of evidence cut' },
  ];
  const START = {
    strategy: 'fixed' as StrategyId,
    size: 3, // 60 words
    overlap: 0,
    page: 0,
    question: 2, // "How is electricity kept for the hours of darkness?": cut at the start
    metric: 'recall_at_3' as ShownMetric,
  };

  let sweep = $state<SweepFile | null>(null);
  let doc = $state<DocumentFile | null>(null);
  let failed = $state('');

  let strategy = $state<StrategyId>(START.strategy);
  let sizeIdx = $state(START.size);
  let overlapIdx = $state(START.overlap);
  let pageIdx = $state(START.page);
  let questionIdx = $state(START.question);
  let metric = $state<ShownMetric>(START.metric);
  let box: HTMLDivElement | undefined = $state();
  const frame = new ElementSize(1060, 0);
  const wide = $derived(frame.width >= 780);

  onMount(() => {
    Promise.all([loadData<SweepFile>(LESSON, 'sweep'), loadData<DocumentFile>(LESSON, 'document')])
      .then(([s, d]) => {
        sweep = s;
        doc = d;
      })
      .catch((error: Error) => (failed = error.message));
  });

  const page = $derived(doc ? doc.pages[pageIdx] : null);
  const question = $derived(
    page ? page.questions[Math.min(questionIdx, page.questions.length - 1)] : null,
  );
  const size = $derived(sweep ? sweep.sizes[sizeIdx] : 0);
  const fraction = $derived(sweep ? sweep.overlaps[overlapIdx] : 0);
  const spans = $derived(page ? toSpans(page.chunks[strategy][sizeIdx][overlapIdx]) : []);
  const contexts = $derived(
    page && strategy === 'structure' ? page.contexts[sizeIdx][overlapIdx] : null,
  );
  const segs = $derived(
    page && question ? segments(page.text.length, spans, question.evidence) : [],
  );
  const evidence = $derived(question ? evidenceState(spans, question.evidence) : null);
  const holding = $derived(question ? holders(spans, question.evidence) : []);
  const rank = $derived(question ? question.rank[strategy][sizeIdx][overlapIdx] : 0);

  /** Where the best-scored chunk for this question is: a chunk of this page, or another page. */
  const top = $derived.by(() => {
    if (!doc || !page || !question) return null;
    const [docIndex, start, end] = question.top1[strategy][sizeIdx][overlapIdx];
    const here = docIndex === doc.titles.indexOf(page.title);
    return { here, chunk: here ? findSpan(spans, start, end) : -1, title: doc.titles[docIndex] };
  });

  const cell = (id: MetricId): number =>
    sweep ? (sweep.metrics[strategy][id][sizeIdx][overlapIdx] ?? NaN) : NaN;
  const heat = $derived(
    sweep ? sweep.metrics[strategy][metric].map((row) => row.map((v) => v ?? NaN)) : [],
  );
  const strategyLabel = $derived(sweep?.strategies.find((s) => s.id === strategy)?.label ?? '');
  const metricLabel = $derived(METRICS.find((m) => m.value === metric)?.long ?? '');
  const chunksPhrase = $derived(
    strategy === 'fixed'
      ? 'windows of fixed size'
      : strategy === 'sentence'
        ? 'chunks of whole sentences'
        : strategy === 'recursive'
          ? 'recursive chunks'
          : 'structure-aware chunks',
  );
  const chunkWords = $derived(page ? spans.map(([a, b]) => countWords(page.text.slice(a, b))) : []);

  // Keep the evidence sentence in view inside the scrolling page, whatever changes.
  $effect(() => {
    void segs;
    if (!box) return;
    const mark = box.querySelector<HTMLElement>('[data-evidence]');
    if (mark) box.scrollTop = Math.max(0, mark.offsetTop - box.clientHeight / 3);
  });

  function reset() {
    strategy = START.strategy;
    sizeIdx = START.size;
    overlapIdx = START.overlap;
    pageIdx = START.page;
    questionIdx = START.question;
    metric = START.metric;
  }

  function choosePage(index: number) {
    pageIdx = index;
    questionIdx = 0;
  }
</script>

<!-- The sheet is pre-wrap, so white space between these tags would show up in the page text. -->
<!-- prettier-ignore -->
{#snippet segment(seg: Segment)}{@const blank = page!.text.slice(seg.start, seg.end).trim() === ''}{#each seg.starts as index (index)}<span
      class="mark"
      class:is-holder={holding.includes(index)}
      class:is-top={top?.here && index === top.chunk}
      title={`chunk ${index + 1}: ${chunkWords[index]} words`}
    >{index + 1}{#if contexts}<span class="path">{contexts[index]}</span>{/if}</span>{/each}<span
      class="seg"
      class:is-gap={seg.chunks.length === 0 || blank}
      class:is-odd={!blank && seg.chunks.length === 1 && seg.chunks[0] % 2 === 1}
      class:is-even={!blank && seg.chunks.length === 1 && seg.chunks[0] % 2 === 0}
      class:is-overlap={!blank && seg.chunks.length > 1}
      class:is-evidence={seg.marked && !blank}
      class:is-cut={seg.marked && !blank && evidence?.holder === null}
      data-evidence={seg.marked ? '' : undefined}
    >{page!.text.slice(seg.start, seg.end)}</span>{/snippet}

<Piece
  id="chunk-sliders"
  title="Where you cut decides what can be found"
  data="real"
  grid={false}
  prompt="The sentence that answers the selected question is cut in two. Switch the chunker to Sentences and watch it become whole."
  source={SOURCE}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !sweep || !doc || !page || !question || !evidence}
    <p class="status">Loading…</p>
  {:else}
    <div class="wrap" use:frame.observe>
      <div class="layout">
        <section class="doc" aria-label="The page and its chunks">
          <div class="questions" role="radiogroup" aria-label="Question to follow">
            {#each page.questions as item, i (item.id)}
              {@const r = item.rank[strategy][sizeIdx][overlapIdx]}
              <button
                type="button"
                role="radio"
                aria-checked={i === questionIdx}
                class="question"
                class:is-on={i === questionIdx}
                onclick={() => (questionIdx = i)}
              >
                <span class="question-text">{item.question}</span>
                <span class="pill" class:is-cut={r === 0}>{r === 0 ? 'cut' : `rank ${r}`}</span>
              </button>
            {/each}
          </div>

          <p class="verdict" class:is-cut={evidence.holder === null} aria-live="polite">
            {#if evidence.holder === null}
              <strong>Cut.</strong> A boundary falls inside the underlined text that answers this question,
              so no chunk holds all of it and retrieval cannot return it.
            {:else}
              <strong>Whole</strong>, in
              {holding.length > 1
                ? `chunks ${holding.map((h) => h + 1).join(' and ')}. The better one is returned`
                : `chunk ${evidence.holder + 1}. It is returned`}
              at rank {rank} of {fmt(cell('n_chunks'), 0)}.
              {#if rank > 1 && top}
                {#if top.here && top.chunk >= 0}
                  The top hit is chunk {top.chunk + 1}.
                {:else}
                  The top hit is a chunk of “{top.title}”.
                {/if}
              {/if}
            {/if}
          </p>

          <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
          <div
            class="sheet"
            bind:this={box}
            tabindex="0"
            role="region"
            aria-label={`${page.title}, cut into ${spans.length} chunks`}
          >
            <!-- No whitespace between the tags: the sheet is pre-wrap, so it would show. -->
            {#each segs as seg (seg.start)}{@render segment(seg)}{/each}
          </div>

          <ul class="key">
            <li><span class="mark">n</span>a chunk starts here</li>
            <li><span class="mark is-holder">n</span>holds the evidence</li>
            <li><span class="mark is-top">n</span>top hit</li>
            <li><span class="seg is-even">text</span><span class="seg is-odd">text</span>chunks</li>
            <li><span class="seg is-overlap">text</span>in two chunks</li>
            <li><span class="seg is-evidence">text</span>evidence, whole</li>
            <li><span class="seg is-evidence is-cut">text</span>evidence, cut</li>
          </ul>
        </section>

        <details class="grid" open={wide}>
          <summary>Results for every size and overlap</summary>
          <p class="grid-title">
            {metricLabel} over all {sweep.questions.length} questions, {chunksPhrase}
          </p>
          <Segmented label="Metric" hideLabel bind:value={metric} options={METRICS} />
          <Heatmap
            values={heat}
            rowLabels={sweep.sizes.map(String)}
            colLabels={sweep.overlaps.map((o) => fmtPct(o, 0))}
            rowTitle="size (words)"
            colTitle="overlap"
            kind={metric === 'cut' ? 'grad' : 'attention'}
            domain={metric === 'cut' ? [0, 0.6] : [0, 1]}
            format={(v) => (metric === 'cut' ? fmtPct(v, 0) : fmt(v, 2))}
            showValues
            cellSize={62}
            aspect={1.9}
            legend={false}
            label={`${metricLabel} for every size and overlap with ${strategyLabel} chunks`}
            bind:selected={
              () => ({ row: sizeIdx, col: overlapIdx }),
              (picked) => {
                if (picked) {
                  sizeIdx = picked.row;
                  overlapIdx = picked.col;
                }
              }
            }
          />
          <p class="grid-note">
            The ringed cell is the setting of the sliders. Click a cell to jump to it. One question
            moves a cell by {metric === 'cut'
              ? fmtPct(1 / sweep.questions.length, 0)
              : fmt(1 / sweep.questions.length, 2)}.
          </p>
        </details>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if sweep}
      <Readout
        label="evidence cut"
        value={fmtPct(cell('cut'), 0)}
        kind="grad"
        hint={`of ${sweep.questions.length}`}
      />
      <Readout label="recall@1" value={fmt(cell('recall_at_1'), 2)} kind="attention" />
      <Readout label="recall@3" value={fmt(cell('recall_at_3'), 2)} kind="attention" />
      <Readout
        label="chunks"
        value={fmt(cell('n_chunks'), 0)}
        kind="token"
        hint={`${sweep.n_documents} pages`}
      />
      <Readout label="words in top 3" value={fmt(cell('context_words_at_3'), 0)} kind="token" />
      <Readout label="index size" value={`×${fmt(cell('redundancy'), 2)}`} kind="token" />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if sweep && doc}
      <Segmented
        label="Chunker"
        bind:value={strategy}
        options={sweep.strategies.map((s) => ({ value: s.id, label: s.label }))}
      />
      <Slider
        label="Size"
        bind:value={sizeIdx}
        min={0}
        max={sweep.sizes.length - 1}
        step={1}
        format={(i) => `${sweep?.sizes[Math.round(i)] ?? 0} words`}
        kind="token"
        width="12rem"
      />
      <Slider
        label="Overlap"
        bind:value={overlapIdx}
        min={0}
        max={sweep.overlaps.length - 1}
        step={1}
        format={() => `${fmtPct(fraction, 0)} · ${overlapWords(size, fraction)} words`}
        kind="token"
        width="12rem"
      />
      <Segmented
        label="Page"
        bind:value={() => pageIdx, choosePage}
        options={doc.pages.map((p, i) => ({ value: i, label: p.title }))}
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
  .wrap {
    container-type: inline-size;
  }
  .layout {
    display: grid;
    gap: var(--sp-5);
    align-items: start;
  }
  @container (min-width: 780px) {
    .layout {
      grid-template-columns: minmax(0, 1fr) 21rem;
    }
  }
  .doc {
    display: grid;
    gap: var(--sp-3);
    min-width: 0;
  }
  .grid {
    min-width: 0;
  }

  .grid summary {
    padding: var(--sp-2) 0;
    color: var(--text-2);
    cursor: pointer;
  }
  .grid summary:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .grid > :global(* + *) {
    margin-top: var(--sp-3);
  }
  @container (min-width: 780px) {
    .grid summary {
      display: none;
    }
    .questions {
      min-height: 11.5rem;
      align-content: start;
    }
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    font-size: var(--fs-00);
    line-height: 1.9;
    color: var(--text-2);
  }
  .key li {
    display: inline-flex;
    align-items: center;
    gap: 0.4em;
    margin: 0;
  }
  .key .seg {
    padding: 0 0.3em;
    color: var(--text);
  }

  .questions {
    display: grid;
    gap: var(--sp-1);
  }
  .question {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: var(--sp-3);
    width: 100%;
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: none;
    color: var(--text-2);
    font: inherit;
    text-align: left;
    cursor: pointer;
    transition: border-color var(--t-fast);
  }
  .question:hover {
    border-color: var(--line-strong);
  }
  .question:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .question.is-on {
    border-color: var(--line-strong);
    background: var(--surface-raised);
    color: var(--text);
  }
  .question-text {
    font-family: var(--font-body);
    font-size: var(--fs-1);
    min-width: 0;
  }
  .pill {
    flex: none;
    padding: 0 0.5em;
    border: 1px solid var(--c-attention);
    border-radius: var(--r-chip);
    color: var(--text);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .pill.is-cut {
    border-color: var(--c-grad);
    border-style: dashed;
  }

  .verdict {
    margin: 0;
    padding-left: var(--sp-3);
    border-left: 2px solid var(--c-attention);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.45;
    color: var(--text-2);
    min-height: 2.9em;
  }
  .verdict.is-cut {
    border-left-color: var(--c-grad);
  }
  .verdict strong {
    color: var(--text);
  }

  .sheet {
    position: relative;
    max-height: 15rem;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: var(--line-strong) transparent;
    /* The text fades out at the bottom edge: there is more to scroll to. */
    mask-image: linear-gradient(to bottom, var(--text) calc(100% - 2.5rem), transparent);
    padding: var(--sp-3) var(--sp-4);
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: var(--surface-sunk);
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.9;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    color: var(--text);
  }
  @container (min-width: 780px) {
    .sheet {
      max-height: 22rem;
    }
  }
  .sheet:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .seg {
    padding: 0.2em 0;
    box-decoration-break: clone;
    -webkit-box-decoration-break: clone;
  }
  .seg.is-gap {
    color: var(--text-3);
  }
  .seg.is-even {
    background: color-mix(in oklab, var(--c-token) 40%, transparent);
  }
  .seg.is-odd {
    background: color-mix(in oklab, var(--c-token) 20%, transparent);
  }
  .seg.is-overlap {
    background: repeating-linear-gradient(
      135deg,
      color-mix(in oklab, var(--c-token) 58%, transparent) 0 4px,
      color-mix(in oklab, var(--c-token) 26%, transparent) 4px 8px
    );
  }
  .seg.is-evidence {
    text-decoration: underline solid var(--c-attention) 3px;
    text-underline-offset: 0.28em;
    font-weight: 600;
  }
  .seg.is-evidence.is-cut {
    text-decoration: underline dashed var(--c-grad) 3px;
  }
  .mark {
    display: inline-block;
    margin: 0 0.35em 0 0.1em;
    padding: 0 0.4em;
    border: 1px solid var(--c-token);
    border-radius: var(--r-chip);
    background: var(--surface);
    color: var(--text);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    line-height: 1.5;
    white-space: normal;
    vertical-align: 0.1em;
  }
  .mark.is-holder {
    border-color: var(--c-attention);
    border-width: 2px;
  }
  .mark.is-top {
    background: color-mix(in oklab, var(--c-attention) 35%, var(--surface));
  }
  .path {
    margin-left: 0.5em;
    color: var(--text-2);
  }

  .grid-title,
  .grid-note {
    margin: 0;
    color: var(--text-2);
  }
  .grid-title {
    color: var(--text);
  }
  .grid > .grid-note {
    margin-top: var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.45;
    color: var(--text-2);
  }
</style>
