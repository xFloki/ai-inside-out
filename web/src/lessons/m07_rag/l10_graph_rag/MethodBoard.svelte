<!--
  MethodBoard: five ways to search on the same 80 questions. One square per question; press one
  to read what that method returned.

    <MethodBoard client:visible />

  Every result comes from methods.json (export.py, evaluate.py).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import {
    KINDS,
    KIND_LABEL,
    LESSON,
    METHODS,
    SOURCE_DIR,
    markQuote,
    place,
    total,
    type Method,
    type MethodsData,
  } from './graph';

  const FIRST = 'm13';

  let data = $state<MethodsData | null>(null);
  let failed = $state('');
  let method = $state<Method>('graph');
  let id = $state(FIRST);

  onMount(() => {
    loadData<MethodsData>(LESSON, 'methods')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
  });

  const question = $derived(data?.questions.find((q) => q.id === id) ?? null);
  const info = $derived(METHODS.find((m) => m.id === method)!);
  const missed = $derived(
    question ? question.evidence.filter((c) => !question.top[method].includes(c)) : [],
  );

  function reset() {
    method = 'graph';
    id = FIRST;
  }
</script>

<Piece
  id="method-board"
  title="Five searches, 80 questions"
  data="real"
  prompt="The walk finds the bait stations but not who looks after them. Switch to Reranked, then press any half-filled square."
  source={`${SOURCE_DIR}/evaluate.py`}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data || !question}
    <p class="status">Loading…</p>
  {:else}
    <Segmented
      label="Search"
      bind:value={method}
      options={METHODS.map((m) => ({ value: m.id, label: m.label }))}
    />
    <p class="note">{info.note}</p>

    <div class="board">
      {#each KINDS as kind (kind)}
        {@const group = data.questions.filter((q) => q.kind === kind)}
        <div class="group">
          <p class="group-title">{KIND_LABEL[kind]}</p>
          {#each METHODS as m (m.id)}
            <div class="row" class:is-row={m.id === method}>
              <span class="label">{m.label}</span>
              <span class="cells">
                {#each group as q (q.id)}
                  <button
                    type="button"
                    tabindex="-1"
                    class="cell"
                    class:is-current={m.id === method && q.id === id}
                    style:--fill="{Math.round(
                      100 *
                        (kind === 'list'
                          ? q.score[m.id]
                          : q.evidence.filter((c) => q.top[m.id].includes(c)).length /
                            q.evidence.length),
                    )}%"
                    title={q.question}
                    aria-label={`${m.label}: ${q.question}`}
                    onclick={() => {
                      method = m.id;
                      id = q.id;
                    }}
                  ></button>
                {/each}
              </span>
              <span class="total">{total(data, m.id, kind)}</span>
            </div>
          {/each}
        </div>
      {/each}
    </div>

    <label class="picker">
      <span class="tag">Question</span>
      <select bind:value={id}>
        {#each KINDS as kind (kind)}
          <optgroup label={KIND_LABEL[kind]}>
            {#each data.questions.filter((q) => q.kind === kind) as q (q.id)}
              <option value={q.id}>{q.question}</option>
            {/each}
          </optgroup>
        {/each}
      </select>
    </label>

    <ol class="results">
      {#each question.top[method] as chunk, i (chunk)}
        {@const parts = markQuote(data.chunks[chunk].text, question.quotes)}
        <li class:is-evidence={question.evidence.includes(chunk)}>
          <span class="rank">{i + 1}</span>
          <span>
            <span class="tag">{place(data.chunks[chunk])}</span>
            {#if parts.quote}
              <mark>{parts.quote}</mark>
            {/if}
          </span>
        </li>
      {/each}
    </ol>
    {#if missed.length}
      <p class="missed">
        Not found:
        {#each missed as chunk, i (chunk)}
          {i ? '; ' : ''}{place(data.chunks[chunk])}{/each}.
      </p>
    {/if}
    {#if question.answer}<p class="note">Answer: {question.answer}</p>{/if}
  {/if}
</Piece>

<style>
  .status {
    margin: 0;
    min-height: 20rem;
    display: grid;
    place-items: center;
    color: var(--inst-ink-3);
  }
  .note,
  .missed {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-0);
    color: var(--inst-ink-2);
  }
  .missed {
    color: var(--c-grad);
  }
  .tag {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--inst-ink-3);
  }
  .board {
    container-type: inline-size;
    display: grid;
    gap: var(--sp-4);
    margin: var(--sp-4) 0;
  }
  .group-title {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-0);
    color: var(--inst-ink);
  }
  .row {
    display: grid;
    grid-template-columns: 7rem minmax(0, 1fr) 4.2rem;
    align-items: center;
    gap: var(--sp-2);
    padding: 2px 0;
    font-size: var(--fs-00);
    color: var(--inst-ink-3);
  }
  .row.is-row {
    color: var(--inst-ink);
    font-weight: 600;
  }
  @container (max-width: 560px) {
    .row {
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 2px var(--sp-2);
    }
    .cells {
      grid-column: 1 / -1;
      grid-row: 2;
    }
  }
  .cells {
    display: flex;
    flex-wrap: wrap;
    gap: 3px;
  }
  .cell {
    width: 12px;
    height: 12px;
    padding: 0;
    border: 1px solid var(--c-prob);
    border-radius: 2px;
    background: linear-gradient(to top, var(--c-prob) var(--fill), transparent var(--fill));
    cursor: pointer;
    opacity: 0.6;
  }
  .is-row .cell {
    opacity: 1;
  }
  .cell.is-current {
    box-shadow: 0 0 0 2px var(--inst-ink);
  }
  .total {
    font-family: var(--font-mono);
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .picker {
    display: grid;
    gap: var(--sp-1);
  }
  select {
    width: 100%;
    min-width: 0;
    padding: var(--sp-2);
    border: 1px solid var(--inst-edge);
    border-radius: var(--r-chip);
    background: var(--inst-bg);
    color: var(--inst-ink);
    font: inherit;
    font-size: var(--fs-0);
  }
  .results {
    display: grid;
    gap: var(--sp-1);
    margin: var(--sp-3) 0 0;
    padding: 0;
    list-style: none;
    font-size: var(--fs-0);
  }
  .results li {
    display: grid;
    grid-template-columns: 1.6rem minmax(0, 1fr);
    padding: var(--sp-1) var(--sp-2);
    border-left: 2px solid var(--inst-edge);
  }
  .results li.is-evidence {
    border-color: var(--c-prob);
  }
  .rank {
    font-family: var(--font-mono);
    color: var(--inst-ink-3);
  }
  mark {
    display: block;
    background: none;
    color: var(--c-prob);
  }
</style>
