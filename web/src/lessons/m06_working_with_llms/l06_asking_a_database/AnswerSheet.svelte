<!--
  AnswerSheet: thirty questions, three models, three prompts. Each square is one recorded query,
  run on the store and compared with a query checked by hand.

  Data: answers.json, written by lessons/m06_working_with_llms/l06_asking_a_database/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import Query from './Query.svelte';
  import Rows from './Rows.svelte';
  import { LESSON, isWrong, type Answers, type Prompt, type Verdict } from './answers';

  const START = { model: 'Qwen3.5 9B', prompt: 'tables' as Prompt, id: 'sales-by-genre' };
  const PROMPTS = [
    { value: 'tables' as Prompt, label: 'Tables only' },
    { value: 'rows' as Prompt, label: 'Plus first rows' },
    { value: 'notes' as Prompt, label: 'Plus notes' },
  ];
  const MARK: Record<Verdict, string> = { right: '✓', lucky: '✗', wrong: '✗', error: '!' };
  const SAY: Record<Verdict, string> = {
    right: 'right',
    lucky: 'right by luck: wrong on a store with other rows',
    wrong: 'wrong, and nothing says so',
    error: 'SQLite refused it twice',
  };

  let data = $state<Answers | null>(null);
  let model = $state(START.model);
  let prompt = $state<Prompt>(START.prompt);
  let id = $state(START.id);
  onMount(async () => {
    data = await loadData<Answers>(LESSON, 'answers');
  });

  const runs = $derived(data?.runs[model][prompt]);
  const question = $derived(data?.questions.find((q) => q.id === id));
  const run = $derived(runs?.[id]);
  const all = $derived(Object.values(runs ?? {}));
  const count = (test: (v: Verdict) => boolean) => all.filter((r) => test(r.verdict)).length;
</script>

<Piece
  id="answer-sheet"
  title="Thirty questions to the store"
  data="real"
  prompt="Go from “Tables only” to “Plus notes”. Then select a red square: how would you notice?"
  source="lessons/m06_working_with_llms/l06_asking_a_database/asking.py"
  onreset={() => ({ model, prompt, id } = START)}
  grid={false}
>
  <div class="sheet" role="group" aria-label="One square per question">
    {#each data?.questions ?? [] as q, i (q.id)}
      {@const v = runs?.[q.id]?.verdict ?? 'error'}
      <button
        type="button"
        class={isWrong(v) ? 'wrong' : v}
        aria-pressed={q.id === id}
        aria-label={`Question ${i + 1}: ${q.text} ${SAY[v]}`}
        title={q.text}
        onclick={() => (id = q.id)}
      >
        {MARK[v]}
      </button>
    {/each}
  </div>
  <p class="key">
    <span><i class="right">✓</i> right</span>
    <span><i class="wrong">✗</i> wrong, without a warning</span>
    <span><i class="error">!</i> error</span>
  </p>

  {#if run && question}
    <div class="one" aria-live="polite">
      <p class="ask">{question.text}</p>
      {#if run.tries.length > 1}
        <Query sql={run.tries[0].sql} label="first try" struck />
        <p class="says">SQLite: {run.tries[0].error}</p>
      {/if}
      <Query
        sql={run.tries.at(-1)!.sql}
        label={run.tries.length > 1 ? 'second try, after reading the error' : 'the model wrote'}
        struck={run.verdict !== 'right'}
      />
      {#if run.answer}
        <div class="pair">
          <Rows label={`it returns: ${SAY[run.verdict]}`} shown={run.answer} />
          {#if run.verdict !== 'right'}
            <Rows label="the right answer" shown={question.answer} quiet />
          {/if}
        </div>
      {:else}
        <p class="says">SQLite: {run.tries.at(-1)!.error}</p>
      {/if}
    </div>
  {/if}

  {#snippet readout()}
    <Readout label="right" value={`${count((v) => v === 'right')} of 30`} kind="prob" />
    <Readout label="wrong, without a warning" value={String(count(isWrong))} kind="grad" />
    <Readout label="error" value={String(count((v) => v === 'error'))} />
  {/snippet}
  {#snippet controls()}
    <Segmented label="Model" bind:value={model} options={data?.models ?? [START.model]} />
    <Segmented label="What the prompt says" bind:value={prompt} options={PROMPTS} />
  {/snippet}
</Piece>

<style>
  .sheet {
    display: grid;
    grid-template-columns: repeat(15, minmax(0, 1fr));
    gap: var(--sp-1);
  }
  @media (max-width: 40rem) {
    .sheet {
      grid-template-columns: repeat(10, minmax(0, 1fr));
    }
  }
  button,
  .key i {
    display: grid;
    place-items: center;
    border: 1px solid transparent;
    border-radius: var(--r-chip);
    font-family: var(--font-mono);
    font-style: normal;
    font-size: var(--fs-1);
    color: var(--text);
  }
  button {
    min-height: 2.4rem;
    padding: 0;
    cursor: pointer;
  }
  button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  button[aria-pressed='true'] {
    border-color: var(--text);
  }
  .right {
    background: color-mix(in oklab, var(--c-prob) 32%, var(--surface));
  }
  .wrong {
    background: color-mix(in oklab, var(--c-grad) 62%, var(--surface));
  }
  .error {
    background: var(--surface-raised);
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-1) var(--sp-4);
    margin: var(--sp-3) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .key span {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .key i {
    width: 1.3rem;
    height: 1.3rem;
    font-size: var(--fs-00);
  }
  .one {
    display: grid;
    gap: var(--sp-3);
    align-content: start;
    min-height: 18rem;
    margin-top: var(--sp-5);
  }
  .ask {
    margin: 0;
    font-family: var(--font-body);
    font-size: var(--fs-3);
    color: var(--c-token);
  }
  .says {
    margin: 0;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .pair {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-4) var(--sp-6);
  }
</style>
