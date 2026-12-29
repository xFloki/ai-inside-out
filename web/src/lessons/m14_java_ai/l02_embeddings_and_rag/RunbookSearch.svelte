<!--
  RunbookSearch: ask a runbook, and see what retrieval puts in front of the model.

  The learner picks a question, an embedder and k, and sees all chunks ranked by score, the
  request that is sent, and the reply. The searches are real; the replies are scripted.

  Data: web/public/data/m14_java_ai/l02_embeddings_and_rag/retrieval.json, written by Export.java.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, Slider, Readout, Legend } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import {
    answerRank,
    LESSON,
    splitEvidence,
    type EmbedderName,
    type Retrieval,
  } from './retrieval';

  /** The RAM question, which the page opens with. */
  const START = 2;

  let data = $state<Retrieval | null>(null);
  let picked = $state(START);
  let embedder = $state<EmbedderName>('minilm');
  let k = $state(1);

  onMount(() => {
    loadData<Retrieval>(LESSON, 'retrieval').then((d) => (data = d));
  });

  const question = $derived(data?.questions[picked] ?? null);
  const search = $derived(question?.search[embedder] ?? null);
  const asked = $derived(search?.asked[k] ?? null);
  const rank = $derived(question ? answerRank(question, embedder) : null);
  const top = $derived(search ? search.ranking.slice(0, k) : []);
  /** Chunks that share nothing with the question all score 0, so their order means nothing. */
  const answerScore = $derived(
    search?.ranking.find((r) => r.id === question?.answerChunk)?.score ?? null,
  );
  const wasFound = $derived(rank !== null && rank <= k);

  function reset() {
    picked = START;
    embedder = 'minilm';
    k = 1;
  }
</script>

<Piece
  id="runbook-search"
  title="Ask the runbook"
  data="real"
  prompt="Read which chunk was sent. Switch to “Count equal words” and find where the right chunk went. Switch back and ask for the Wi-Fi password."
  source="lessons/m14_java_ai/l02_embeddings_and_rag/src/main/java/aiinsideout/m14_java_ai/l02_embeddings_and_rag/Export.java"
  grid={false}
  onreset={reset}
>
  {#if data && question && search && asked}
    <label class="question-select">
      <span>Question</span>
      <select bind:value={picked}>
        {#each data.questions as q, i (q.text)}
          <option value={i}>{q.text}</option>
        {/each}
      </select>
      <span class="chosen">{question.text}</span>
    </label>
    <div class="questions" role="group" aria-label="Question">
      {#each data.questions as q, i (q.text)}
        <button type="button" aria-pressed={i === picked} onclick={() => (picked = i)}>
          {q.text}
        </button>
      {/each}
    </div>
    <div class="embedder">
      <Segmented
        label="Embedder"
        bind:value={embedder}
        options={[
          { value: 'minilm', label: 'Embedding model' },
          { value: 'words', label: 'Count equal words' },
        ]}
      />
    </div>
    <div class="panels">
      <section aria-label="The chunks, closest first">
        <h4>{data.chunks.length} chunks, closest first</h4>
        <ol class="ranking">
          {#each search.ranking as r, i (r.id)}
            <li class:is-in={i < k} class:is-answer={r.id === question.answerChunk}>
              <span class="n">{i + 1}</span>
              <span class="title">
                {data.chunks[r.id].title}{#if r.id === question.answerChunk}<span class="tag">
                    has the answer
                  </span>{/if}
              </span>
              <span class="bar" aria-hidden="true">
                <span style:width={`${Math.max(0, r.score) * 100}%`}></span>
              </span>
              <span class="score">{fmt(r.score, 2)}</span>
            </li>
          {/each}
        </ol>
      </section>
      <section aria-label="What the model receives">
        <h4>What the model receives</h4>
        <div class="prompt">
          <p class="system">{data.system}</p>
          {#each top as r (r.id)}
            {@const parts = splitEvidence(data.chunks[r.id].text, question.evidence)}
            <div class="excerpt" class:is-answer={r.id === question.answerChunk}>
              <span class="excerpt-title">{data.chunks[r.id].title}</span>
              <p>
                {parts[0]}{#if parts[1] && r.id === question.answerChunk}<mark>
                    {parts[1]}
                  </mark>{/if}{parts[2]}
              </p>
            </div>
          {:else}
            <p class="none">no excerpts</p>
          {/each}
          <p class="question">Question: {question.text}</p>
        </div>
        <h4 class="reply-title">What it replies (scripted)</h4>
        <p class="reply" class:is-lost={!wasFound}>{asked.answer}</p>
      </section>
    </div>
  {:else}
    <p class="loading">Loading…</p>
  {/if}

  {#snippet readout()}
    <Readout label="input tokens" value={String(asked?.inputTokens ?? 0)} kind="token" large />
    <Readout
      label="right chunk is number"
      value={rank === null
        ? 'none exists'
        : answerScore === 0
          ? 'tied at 0'
          : `${rank} of ${data?.chunks.length ?? 0}`}
    />
    <Legend
      items={[
        { kind: 'vector', label: 'sent to the model' },
        { kind: 'prob', label: 'has the answer' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    <Slider
      label="k, chunks in the prompt"
      bind:value={k}
      min={0}
      max={5}
      step={1}
      format={(v) => String(v)}
      kind="vector"
    />
  {/snippet}
</Piece>

<style>
  .questions {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
    margin-bottom: var(--sp-4);
  }
  .question-select {
    display: none;
    gap: var(--sp-1);
    margin-bottom: var(--sp-4);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .chosen {
    font-family: var(--font-body);
    color: var(--text);
    /* Room for the longest question, so the panel below does not move. */
    min-height: 3em;
  }
  .question-select select {
    width: 100%;
    min-height: 40px;
    padding: 0 var(--sp-2);
    font: inherit;
    font-family: var(--font-body);
    color: var(--text);
    background: var(--surface-raised);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  @media (max-width: 760px) {
    .questions {
      display: none;
    }
    .question-select {
      display: grid;
    }
  }
  .questions button {
    font: inherit;
    font-family: var(--font-body);
    font-size: var(--fs-0);
    text-align: left;
    padding: var(--sp-1) var(--sp-3);
    min-height: 32px;
    color: var(--text-2);
    background: transparent;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    cursor: pointer;
  }
  .questions button:hover {
    color: var(--text);
  }
  .questions button[aria-pressed='true'] {
    color: var(--text);
    background: var(--surface-raised);
    border-color: var(--c-token);
  }
  .embedder {
    margin-bottom: var(--sp-4);
  }
  .panels {
    display: grid;
    grid-template-columns: minmax(0, 6fr) minmax(0, 7fr);
    gap: var(--sp-5);
    align-items: start;
  }
  @media (max-width: 760px) {
    .panels {
      grid-template-columns: minmax(0, 1fr);
    }
  }
  h4 {
    margin: 0 0 var(--sp-2);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-weight: 600;
    color: var(--text-2);
  }
  .ranking {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .ranking li {
    display: grid;
    grid-template-columns: 1.6em minmax(0, 1fr) 5rem 3.2em;
    align-items: center;
    column-gap: var(--sp-2);
    margin: 0;
    padding: 4px var(--sp-2);
    border-left: 3px solid transparent;
    font-size: var(--fs-0);
    font-family: var(--font-body);
    line-height: 1.4;
    color: var(--text-2);
  }
  .ranking li.is-in {
    border-left-color: var(--c-vector);
    background: var(--surface-raised);
    color: var(--text);
  }
  .n,
  .score {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
  .title {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    column-gap: var(--sp-2);
  }
  .tag {
    padding: 0 var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text);
    border: 1px solid var(--c-prob);
    border-radius: var(--r-chip);
  }
  .bar {
    height: 6px;
    background: var(--surface-sunk);
  }
  .bar span {
    display: block;
    height: 100%;
    background: var(--text-3);
  }
  .is-in .bar span {
    background: var(--c-vector);
  }
  .prompt {
    padding: var(--sp-3);
    background: var(--surface-sunk);
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
  }
  .prompt p {
    margin: 0;
  }
  .system,
  .none {
    color: var(--text-2);
  }
  .excerpt {
    margin-top: var(--sp-3);
    padding-left: var(--sp-2);
    border-left: 3px solid var(--c-vector);
  }
  .excerpt-title {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .none,
  .question {
    margin-top: var(--sp-3) !important;
  }
  mark {
    color: inherit;
    background: transparent;
    box-shadow: inset 0 -2px 0 var(--c-prob);
  }
  .reply-title {
    margin-top: var(--sp-3);
  }
  .reply {
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    font-family: var(--font-body);
    font-size: var(--fs-0);
    line-height: 1.5;
    border: 1px solid var(--line);
    border-left: 3px solid var(--c-prob);
    border-radius: var(--r-chip);
  }
  .reply.is-lost {
    border-left-color: var(--line);
    color: var(--text-2);
  }
  .loading {
    margin: 0;
    min-height: 24rem;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
