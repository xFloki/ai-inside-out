<!--
  PatternExplorer: the basic RAG pipeline as a diagram, and three patterns that each add
  one box to it. Pick a pattern and a question: the diagram shows what changed, and the
  panel below shows the real run (what was searched with, the top 5 chunks, which of them
  hold the evidence).

    <PatternExplorer client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { FlowDiagram, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    KIND_LABEL,
    LESSON,
    PATTERNS,
    chunkPlace,
    foundCount,
    patternInfo,
    pipeline,
    questionsOfKind,
    splitEvidence,
    type PatternId,
    type PatternsData,
  } from './patterns';

  const FIRST_QUESTION = 'm04';

  let data = $state<PatternsData | null>(null);
  let failed = $state('');
  let pattern = $state<PatternId>('baseline');
  let questionId = $state(FIRST_QUESTION);

  onMount(() => {
    loadData<PatternsData>(LESSON, 'patterns')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
  });

  const info = $derived(patternInfo(pattern));
  const flow = $derived(pipeline(pattern));
  const question = $derived(data?.questions.find((q) => q.id === questionId) ?? null);
  const run = $derived(data && question ? data.runs[pattern][question.id] : null);
  const baseRun = $derived(data && question ? data.runs.baseline[question.id] : null);

  function reset() {
    pattern = 'baseline';
    questionId = FIRST_QUESTION;
  }

  function pick(id: string, withPattern: PatternId) {
    questionId = id;
    pattern = withPattern;
  }

  const count = (c: { hits: number; n: number }) => `${c.hits} of ${c.n}`;
</script>

<Piece
  id="pattern-explorer"
  title="Three patterns on one pipeline"
  data="real"
  prompt="The basic pipeline finds half of the evidence for this question. Switch to Multi-hop and read its second search, then try HyDE."
  source="lessons/m07_rag/l06_advanced_rag/advanced_rag.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data || !question || !run || !baseRun}
    <p class="status">Loading…</p>
  {:else}
    {@const found = foundCount(run)}
    {@const baseFound = foundCount(baseRun)}
    <div class="explorer">
      <Segmented
        label="Pattern"
        bind:value={pattern}
        options={PATTERNS.map((p) => ({ value: p.id, label: p.label }))}
      />
      <FlowDiagram
        label={`The RAG pipeline with the pattern "${info.label}"`}
        nodes={flow.nodes}
        edges={flow.edges}
        active={info.node ? [info.node] : []}
      />
      <p class="note">
        <span class="changes">Changes {info.changes}.</span>
        {info.note}
      </p>

      <div class="overview" aria-label="Which pattern finds the evidence for which question">
        {#each data.kinds as kind (kind)}
          {@const group = questionsOfKind(data.questions, kind)}
          <div class="group">
            <p class="group-title">{KIND_LABEL[kind]} <span class="dim">({group.length})</span></p>
            <div class="grid" style:--cols={group.length}>
              {#each PATTERNS as p (p.id)}
                <span class="row-label" class:is-row={p.id === pattern}>{p.label}</span>
                {#each group as q (q.id)}
                  {@const cell = data.runs[p.id][q.id]}
                  <button
                    type="button"
                    tabindex="-1"
                    class="cell"
                    class:is-hit={cell.hit}
                    class:is-part={!cell.hit && cell.found.some(Boolean)}
                    class:is-row={p.id === pattern}
                    class:is-current={p.id === pattern && q.id === questionId}
                    title={`${p.label}: ${q.question}`}
                    aria-label={`${p.label}, ${q.question}: ${cell.hit ? 'evidence found' : 'evidence missed'}`}
                    onclick={() => pick(q.id, p.id)}
                  ></button>
                {/each}
              {/each}
            </div>
          </div>
        {/each}
        <p class="key">
          <span class="cell is-hit is-static"></span> all evidence in the top 5
          <span class="cell is-part is-static"></span> one of two
          <span class="cell is-static"></span> missed
        </p>
      </div>

      <label class="picker">
        <span class="picker-label">Question</span>
        <select bind:value={questionId}>
          {#each data.kinds as kind (kind)}
            <optgroup label={KIND_LABEL[kind]}>
              {#each questionsOfKind(data.questions, kind) as q (q.id)}
                <option value={q.id}>{q.question}</option>
              {/each}
            </optgroup>
          {/each}
        </select>
      </label>

      <div class="run">
        <div class="searched">
          {#each run.queries as query, i (i)}
            <p class="query">
              <span class="tag">
                {#if pattern === 'hyde'}
                  searched with the made-up answer
                {:else if pattern === 'multi_hop' && i === 1}
                  second search, written by the model
                {:else if pattern === 'contextual'}
                  searched with the question, in the index with context
                {:else}
                  searched with the question
                {/if}
              </span>
              <span class="query-text" class:is-model={pattern === 'hyde' || i === 1}>{query}</span>
            </p>
          {/each}
          {#if pattern === 'multi_hop' && run.queries.length === 1}
            <p class="query"><span class="tag">the model asked for no second search</span></p>
          {/if}
        </div>

        <ol class="results">
          {#each run.results as result, i (result.chunk)}
            {@const chunk = data.chunks[result.chunk]}
            {@const hop = result.hop >= 0 ? question.hops[result.hop] : null}
            {@const parts = splitEvidence(chunk.text, hop ? hop.evidence : [])}
            {#if run.first !== null && i === run.first}
              <li class="divider">from the second search</li>
            {/if}
            <li class="result" class:is-evidence={hop !== null}>
              <span class="rank">{i + 1}</span>
              <div class="body">
                <p class="place">
                  {chunkPlace(chunk)}
                  <span class="score">similarity {fmt(result.score, 2)}</span>
                  {#if hop}
                    <span class="evidence">
                      evidence{question.hops.length > 1
                        ? ` ${result.hop + 1} of ${question.hops.length}`
                        : ''}
                    </span>
                  {/if}
                </p>
                {#if pattern === 'contextual'}
                  <p class="text context">
                    <span class="tag">added by the model:</span>
                    {chunk.context}{#if !/[.!?]$/.test(chunk.context)}… <span class="tag">
                        (reply cut off at the length limit)
                      </span>{/if}
                  </p>
                {/if}
                <p class="text">
                  {parts.before}{#if parts.quote}<mark>
                      {parts.quote}
                    </mark>{/if}{parts.after}
                </p>
              </div>
            </li>
          {/each}
        </ol>

        <p class="verdict">
          Evidence in the top {data.k}:
          <strong>{found.found} of {found.needed}</strong>
          {#if pattern !== 'baseline'}
            <span class="dim">· basic pipeline: {baseFound.found} of {baseFound.needed}</span>
          {/if}
          <span class="dim">· reference answer: {question.answer}</span>
        </p>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    {#if data && question}
      <Readout
        label={`${info.label}, all questions`}
        value={count(data.summary[pattern].all)}
        kind="attention"
        large
      />
      <Readout
        label={`${info.label}, ${KIND_LABEL[question.kind]} questions`}
        value={count(data.summary[pattern][question.kind])}
      />
      {#if pattern !== 'baseline'}
        <Readout label="Basic, all questions" value={count(data.summary.baseline.all)} />
        <Readout
          label={`Basic, ${KIND_LABEL[question.kind]} questions`}
          value={count(data.summary.baseline[question.kind])}
        />
      {/if}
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
  .explorer {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-4);
    min-width: 0;
  }
  .note {
    margin: 0;
    font-family: var(--font-body);
    color: var(--text-2);
    line-height: 1.5;
  }
  .changes {
    color: var(--text);
    font-weight: 600;
  }
  .dim {
    color: var(--text-3);
  }

  .overview {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-3) var(--sp-5);
    padding: var(--sp-3) 0;
    border-top: 1px solid var(--line);
    border-bottom: 1px solid var(--line);
  }
  .group {
    min-width: 0;
    max-width: 100%;
  }
  .group-title {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .grid {
    display: grid;
    grid-template-columns: max-content repeat(var(--cols), minmax(0, 11px));
    align-items: center;
    gap: 3px;
  }
  .row-label {
    padding-right: var(--sp-1);
    font-size: 11px;
    line-height: 1;
    color: var(--text-3);
  }
  .row-label.is-row {
    color: var(--text);
    font-weight: 600;
  }
  .cell {
    display: block;
    width: 100%;
    height: 11px;
    padding: 0;
    border: 1px solid var(--line-strong);
    border-radius: 2px;
    background: none;
    cursor: pointer;
    opacity: 0.65;
  }
  .cell.is-hit {
    background: var(--c-attention);
    border-color: var(--c-attention);
  }
  .cell.is-part {
    background: linear-gradient(to top, var(--c-attention) 50%, transparent 50%);
    border-color: var(--c-attention);
  }
  .cell.is-row,
  .cell.is-static {
    opacity: 1;
  }
  .cell.is-current {
    box-shadow: 0 0 0 2px var(--text);
    opacity: 1;
  }
  .cell.is-static {
    display: inline-block;
    width: 11px;
    vertical-align: -1px;
    margin-left: var(--sp-2);
    cursor: default;
  }
  .cell.is-static:first-child {
    margin-left: 0;
  }
  .key {
    flex-basis: 100%;
    margin: 0;
    font-size: var(--fs-00);
    color: var(--text-2);
  }

  .picker {
    display: grid;
    gap: var(--sp-1);
    min-width: 0;
  }
  .picker-label {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  select {
    width: 100%;
    min-width: 0;
    padding: var(--sp-2) var(--sp-3);
    font: inherit;
    color: var(--text);
    background: var(--surface-raised);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    text-overflow: ellipsis;
  }
  select:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }

  .run {
    display: grid;
    gap: var(--sp-3);
    min-width: 0;
  }
  .searched {
    display: grid;
    gap: var(--sp-2);
  }
  .query {
    margin: 0;
    display: grid;
    gap: 2px;
  }
  .tag {
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .query-text {
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-token);
    background: color-mix(in oklab, var(--c-token) 10%, transparent);
    color: var(--text);
    font-family: var(--font-body);
    line-height: 1.5;
    overflow-wrap: anywhere;
  }
  .query-text.is-model {
    border-left-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 12%, transparent);
  }

  .results {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: var(--sp-2);
  }
  .result {
    display: grid;
    grid-template-columns: 1.6em 1fr;
    gap: var(--sp-2);
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    min-width: 0;
  }
  .result.is-evidence {
    border-color: var(--c-attention);
    background: color-mix(in oklab, var(--c-attention) 8%, transparent);
  }
  .divider {
    font-size: var(--fs-00);
    color: var(--text-2);
    padding-top: var(--sp-1);
    border-top: 1px dashed var(--c-prob);
  }
  .rank {
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .body {
    min-width: 0;
  }
  .place {
    margin: 0 0 2px;
    display: flex;
    flex-wrap: wrap;
    gap: 0 var(--sp-3);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .score {
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .evidence {
    color: var(--text);
    font-weight: 600;
  }
  .evidence::before {
    content: '';
    display: inline-block;
    width: 8px;
    height: 8px;
    margin-right: 0.4em;
    border-radius: 2px;
    background: var(--c-attention);
  }
  .text {
    margin: 0;
    font-family: var(--font-body);
    line-height: 1.5;
    color: var(--text);
    overflow-wrap: anywhere;
  }
  .context {
    color: var(--text-2);
    background: color-mix(in oklab, var(--c-prob) 14%, transparent);
    border-radius: 2px;
    padding: 0 0.2em;
    font-style: italic;
  }
  mark {
    background: color-mix(in oklab, var(--c-attention) 30%, transparent);
    color: inherit;
    border-radius: 2px;
    padding: 0 0.1em;
  }
  .verdict {
    margin: 0;
    font-family: var(--font-body);
    color: var(--text-2);
    line-height: 1.5;
  }
  .verdict strong {
    color: var(--text);
  }
</style>
