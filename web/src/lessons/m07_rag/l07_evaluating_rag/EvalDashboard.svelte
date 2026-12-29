<!--
  EvalDashboard: five RAG systems run over the same 48 questions. For the selected system
  it shows the headline metrics, one column per question (evidence in the prompt? answer
  supported? answer correct?), and everything recorded for the selected question.

    <EvalDashboard client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import {
    KINDS,
    KIND_LABEL,
    LESSON,
    ROWS,
    cellState,
    explain,
    questionsOfKind,
    split,
    type EvalData,
  } from './evaluation';

  const ROW_SHORT = {
    retrieved: 'in prompt',
    faithful: 'supported',
    correct: 'correct',
  } as const;
  const STATE_WORD = { full: 'yes', part: 'partly', none: 'no', na: 'does not apply' } as const;
  const FIRST_SYSTEM = 'dense_k3';
  const FIRST_QUESTION = 'q13';

  let data = $state<EvalData | null>(null);
  let failed = $state('');
  let systemId = $state(FIRST_SYSTEM);
  let questionId = $state(FIRST_QUESTION);

  onMount(() => {
    loadData<EvalData>(LESSON, 'eval')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
  });

  const system = $derived(data?.systems.find((s) => s.id === systemId) ?? null);
  const records = $derived(data ? data.records[systemId] : []);
  const byQuestion = $derived(new Map(records.map((r) => [r.question, r])));
  const question = $derived(data?.questions.find((q) => q.id === questionId) ?? null);
  const record = $derived(byQuestion.get(questionId) ?? null);
  const summary = $derived(data ? data.summary[systemId] : null);
  const parts = $derived(data ? split(records, data.questions) : null);
  const answerable = $derived(data ? data.questions.filter((q) => q.answer !== null).length : 0);

  function reset() {
    systemId = FIRST_SYSTEM;
    questionId = FIRST_QUESTION;
  }
</script>

<Piece
  id="eval-dashboard"
  title="One test set, five systems"
  data="real"
  prompt="This question is lost in retrieval. Find one that is lost in generation, then switch to Closed book and watch the middle row."
  source="lessons/m07_rag/l07_evaluating_rag/evaluating_rag.py"
  onreset={reset}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data || !system || !question || !record || !summary || !parts}
    <p class="status">Loading…</p>
  {:else}
    <div class="dash">
      <Segmented
        label="System"
        bind:value={systemId}
        options={data.systems.map((s) => ({ value: s.id, label: s.label }))}
      />
      <div class="split" aria-label="Where the answerable questions end up">
        <p class="split-title">
          {answerable} answerable questions on “{system.label}”
        </p>
        <div
          class="bar"
          role="img"
          aria-label={`${parts.correct} correct, ${parts.retrieval} lost in retrieval, ${parts.generation} lost in generation`}
        >
          {#if parts.correct}
            <span class="seg is-correct" style:flex-grow={parts.correct}>{parts.correct}</span>
          {/if}
          {#if parts.retrieval}
            <span class="seg is-retrieval" style:flex-grow={parts.retrieval}>
              {parts.retrieval}
            </span>
          {/if}
          {#if parts.generation}
            <span class="seg is-generation" style:flex-grow={parts.generation}>
              {parts.generation}
            </span>
          {/if}
        </div>
        <p class="key">
          <span class="item"><span class="swatch is-correct"></span> correct</span>
          <span class="item"><span class="swatch is-retrieval"></span> lost in retrieval</span>
          <span class="item"><span class="swatch is-generation"></span> lost in generation</span>
        </p>
      </div>

      <div class="scoreline">
        <Readout
          label={system.k ? `Recall@${system.k}` : 'Recall'}
          value={system.k ? fmtPct(summary.recall_at_k, 0) : 'none'}
          kind="attention"
        />
        <Readout label="MRR" value={system.k ? fmt(summary.mrr, 2) : 'none'} kind="attention" />
        <Readout label="Faithfulness" value={fmtPct(summary.faithfulness, 0)} kind="prob" />
        <Readout label="Correct" value={fmtPct(summary.correct, 0)} kind="prob" />
        <Readout
          label="Says so when there is no answer"
          value={fmtPct(summary.abstained_unanswerable, 0)}
        />
      </div>

      <div class="overview">
        {#each KINDS as kind (kind)}
          {@const group = questionsOfKind(data.questions, kind)}
          <div class="group">
            <p class="group-title">{KIND_LABEL[kind]} <span class="dim">({group.length})</span></p>
            <div class="grid" style:--cols={group.length}>
              <span class="labels">
                {#each ROWS as row (row.id)}<span class="row-label">
                    {ROW_SHORT[row.id]}
                  </span>{/each}
              </span>
              {#each group as q (q.id)}
                {@const r = byQuestion.get(q.id)}
                {@const verdicts = ROWS.map((row) => ({
                  id: row.id,
                  state: r ? cellState(row.id, r, q, system.k) : 'na',
                }))}
                {@const label = [
                  q.question,
                  ...verdicts.map((v) => `${ROW_SHORT[v.id]}: ${STATE_WORD[v.state]}`),
                ].join(' · ')}
                <button
                  type="button"
                  tabindex="-1"
                  class="column"
                  class:is-col={q.id === questionId}
                  title={label}
                  aria-label={label}
                  onclick={() => (questionId = q.id)}
                >
                  {#each verdicts as v (v.id)}<span class={`cell is-${v.id} is-${v.state}`}
                    ></span>{/each}
                </button>
              {/each}
            </div>
          </div>
        {/each}
        <p class="key rows">
          <span class="item">
            <span class="cell is-static is-retrieved is-full"></span>
            <span class="cell is-static is-correct is-full"></span> yes
          </span>
          <span class="item"><span class="cell is-static"></span> no</span>
          <span class="item"><span class="cell is-static is-na"></span> does not apply</span>
          <span class="item">select a column to open its question</span>
        </p>
      </div>

      <label class="picker">
        <span class="picker-label">Question</span>
        <select bind:value={questionId}>
          {#each KINDS as kind (kind)}
            <optgroup label={KIND_LABEL[kind]}>
              {#each questionsOfKind(data.questions, kind) as q (q.id)}
                <option value={q.id}>{q.question}</option>
              {/each}
            </optgroup>
          {/each}
        </select>
      </label>

      <div class="detail">
        <p class="diagnosis is-{record.diagnosis}">{explain(record, question, system)}</p>

        <div class="cols">
          <div class="col">
            <p class="col-title">In the prompt (top {system.k})</p>
            {#if system.k === 0}
              <p class="empty">Nothing: this system does not retrieve.</p>
            {:else}
              <ol class="context">
                {#each record.ranking.slice(0, system.k) as chunkId, i (chunkId)}
                  {@const chunk = data.chunks[chunkId]}
                  {@const isEvidence = record.rank === i + 1}
                  <li class:is-evidence={isEvidence}>
                    <span class="n">[{i + 1}]</span>
                    <span class="chunk-text">
                      {chunk.text}
                      {#if isEvidence}<span class="badge">evidence</span>{/if}
                    </span>
                  </li>
                {/each}
              </ol>
            {/if}
          </div>

          <div class="col">
            <p class="col-title">The model answered</p>
            {#if record.abstained || record.claims.length === 0}
              <p class="answer">{record.answer}</p>
            {:else}
              <ul class="claims">
                {#each record.claims as claim, i (i)}
                  <li class:is-supported={claim.supported}>
                    <span class="claim-text">{claim.claim}</span>
                    <span class="claim-verdict">
                      {claim.supported ? 'supported by the prompt' : 'not supported by the prompt'}
                    </span>
                  </li>
                {/each}
              </ul>
            {/if}
            <p class="col-title">Reference answer</p>
            <p class="answer is-reference">
              {question.answer ?? 'None: the handbook does not say.'}
            </p>
            <dl class="scores">
              <div>
                <dt>faithfulness (judge)</dt>
                <dd>{fmtPct(record.faithfulness, 0)}</dd>
              </div>
              <div>
                <dt>groundedness (word overlap)</dt>
                <dd>{fmtPct(record.groundedness, 0)}</dd>
              </div>
              <div>
                <dt>correct (key facts)</dt>
                <dd>{record.correct ? 'yes' : 'no'}</dd>
              </div>
              <div class:is-disagreement={record.correct !== record.judged_correct}>
                <dt>correct (judge)</dt>
                <dd>{record.judged_correct ? 'yes' : 'no'}</dd>
              </div>
            </dl>
          </div>
        </div>
      </div>
    </div>
  {/if}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .dash {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: var(--sp-4);
    min-width: 0;
  }
  .dim {
    color: var(--text-3);
  }

  .split-title,
  .group-title,
  .col-title,
  .picker-label {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .bar {
    display: flex;
    gap: 2px;
    height: 26px;
  }
  .seg {
    display: grid;
    place-items: center;
    min-width: 1.6em;
    border-radius: 3px;
    color: var(--surface);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    flex-basis: 0;
  }
  .seg.is-correct,
  .swatch.is-correct {
    background: var(--c-prob);
  }
  .seg.is-retrieval,
  .swatch.is-retrieval {
    border: 2px solid var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 25%, transparent);
  }
  .seg.is-retrieval {
    color: var(--text);
  }
  .seg.is-generation,
  .swatch.is-generation {
    background: var(--c-grad);
  }
  .key {
    margin: var(--sp-1) 0 0;
    font-size: var(--fs-00);
    color: var(--text-2);
    display: flex;
    flex-wrap: wrap;
    gap: 0 var(--sp-3);
  }
  .item {
    display: inline-flex;
    align-items: center;
    gap: 0.5em;
    white-space: nowrap;
  }
  .swatch {
    box-sizing: border-box;
    width: 10px;
    height: 10px;
    border-radius: 2px;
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
  .grid {
    display: grid;
    grid-template-columns: max-content repeat(var(--cols), minmax(0, 14px));
  }
  .labels,
  .column {
    display: grid;
    grid-template-rows: repeat(3, 11px);
    align-items: center;
    gap: 3px;
    padding: 3px 0;
  }
  .column {
    min-width: 0;
    padding: 3px 1.5px;
    border: 0;
    border-radius: 3px;
    background: none;
    cursor: pointer;
  }
  .column:hover {
    background: color-mix(in oklab, var(--text) 18%, transparent);
  }
  .column.is-col {
    box-shadow: 0 0 0 2px var(--text);
  }
  .scoreline {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2) var(--sp-5);
  }
  .row-label {
    padding-right: var(--sp-1);
    font-size: 11px;
    line-height: 1;
    color: var(--text-2);
  }
  .cell {
    box-sizing: border-box;
    display: block;
    width: 100%;
    height: 11px;
    border: 1px solid var(--line-strong);
    border-radius: 2px;
  }
  .cell.is-static {
    width: 11px;
  }
  .cell.is-retrieved.is-full {
    background: var(--c-attention);
    border-color: var(--c-attention);
  }
  .cell.is-faithful.is-full,
  .cell.is-correct.is-full {
    background: var(--c-prob);
    border-color: var(--c-prob);
  }
  .cell.is-faithful.is-part {
    background: linear-gradient(to top, var(--c-prob) 50%, transparent 50%);
    border-color: var(--c-prob);
  }
  .cell.is-na {
    border-style: dotted;
    opacity: 0.5;
  }
  .key.rows {
    flex-basis: 100%;
    display: flex;
    flex-wrap: wrap;
    gap: 0 var(--sp-4);
    margin: 0;
  }

  .picker {
    display: grid;
    min-width: 0;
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

  .detail {
    display: grid;
    gap: var(--sp-3);
    min-width: 0;
  }
  .diagnosis {
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-prob);
    font-family: var(--font-body);
    line-height: 1.5;
    color: var(--text);
    background: color-mix(in oklab, var(--c-prob) 10%, transparent);
  }
  .diagnosis.is-retrieval {
    border-left: 3px dashed var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 10%, transparent);
  }
  .diagnosis.is-generation {
    border-left-color: var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 10%, transparent);
  }
  .cols {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: var(--sp-4);
  }
  .col {
    min-width: 0;
  }
  .context,
  .claims {
    list-style: none;
    margin: 0 0 var(--sp-3);
    padding: 0;
    display: grid;
    gap: var(--sp-2);
  }
  .context li {
    display: grid;
    grid-template-columns: 2.2em 1fr;
    padding: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  .context li.is-evidence {
    border-color: var(--c-attention);
    background: color-mix(in oklab, var(--c-attention) 8%, transparent);
  }
  .n {
    color: var(--text-3);
  }
  .chunk-text,
  .answer,
  .claim-text,
  .empty {
    font-family: var(--font-body);
    line-height: 1.5;
    overflow-wrap: anywhere;
  }
  .badge {
    display: inline-block;
    margin-left: var(--sp-1);
    padding: 0 0.4em;
    border-radius: 2px;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
    background: color-mix(in oklab, var(--c-attention) 30%, transparent);
  }
  .empty {
    margin: 0 0 var(--sp-3);
    color: var(--text-2);
  }
  .answer {
    margin: 0 0 var(--sp-3);
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--line-strong);
    color: var(--text);
  }
  .answer.is-reference {
    border-left-color: var(--line-strong);
    background: none;
    color: var(--text-2);
  }
  .claims li {
    display: grid;
    gap: 2px;
    padding: var(--sp-2) var(--sp-3);
    border-left: 3px solid var(--c-grad);
    background: color-mix(in oklab, var(--c-grad) 10%, transparent);
  }
  .claims li.is-supported {
    border-left-color: var(--c-prob);
    background: color-mix(in oklab, var(--c-prob) 10%, transparent);
  }
  .claim-verdict {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .scores {
    margin: 0;
    display: grid;
    gap: 2px;
  }
  .scores div {
    display: flex;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: 2px 0;
    border-bottom: 1px solid var(--line);
  }
  .scores dt {
    color: var(--text-2);
  }
  .scores dd {
    margin: 0;
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  .scores .is-disagreement dd {
    font-weight: 600;
    text-decoration: underline dotted;
  }
  @media (max-width: 40rem) {
    .cols {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
