<!--
  SendOrHold: you are the last check. A model answered the boss with a query; you see the rows, you
  may look at the query, and you decide whether the answer goes out.

  Data: answers.json, written by lessons/m06_working_with_llms/l06_asking_a_database/export.py. The
  cards in deck.ts pick recorded replies and explain them.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import Query from './Query.svelte';
  import Rows from './Rows.svelte';
  import { LESSON, type Answers } from './answers';
  import { DECK } from './deck';

  let data = $state<Answers | null>(null);
  let at = $state(0);
  let peeked = $state(false);
  /** What the learner decided for each card: true is "sent". */
  let sent = $state<boolean[]>([]);
  onMount(async () => {
    data = await loadData<Answers>(LESSON, 'answers');
  });

  const card = $derived(DECK[Math.min(at, DECK.length - 1)]);
  const question = $derived(data?.questions.find((q) => q.id === card.id));
  const run = $derived(data?.runs[card.model][card.prompt][card.id]);
  const decided = $derived(sent.length > at);
  const over = $derived(at >= DECK.length);
  const good = (i: number) =>
    data?.runs[DECK[i].model][DECK[i].prompt][DECK[i].id].verdict === 'right';
  const wrongSent = $derived(data ? sent.filter((s, i) => s && !good(i)).length : 0);
  const rightHeld = $derived(data ? sent.filter((s, i) => !s && good(i)).length : 0);

  function reset() {
    at = 0;
    peeked = false;
    sent = [];
  }
  function next() {
    at += 1;
    peeked = false;
  }
</script>

<Piece
  id="send-or-hold"
  title="Would you send this answer?"
  data="real"
  prompt="Your boss asks, a model answers. Send the answer or hold it back. You may look at the query first."
  source="lessons/m06_working_with_llms/l06_asking_a_database/recorded/replies.jsonl"
  onreset={reset}
  grid={false}
>
  <div class="screen" aria-live="polite">
    {#if over}
      <p class="end">
        {#if wrongSent === 0 && rightHeld === 0}
          Not one wrong answer got past you.
        {:else if wrongSent === 0}
          Nothing wrong went out. You held back {rightHeld} right
          {rightHeld === 1 ? 'answer' : 'answers'}.
        {:else}
          Your boss now believes {wrongSent} wrong {wrongSent === 1 ? 'answer' : 'answers'}.
        {/if}
      </p>
      <p class="why">
        All {DECK.length} queries ran without an error. The database had no complaint about any of them.
      </p>
    {:else if question && run?.answer}
      <p class="ask">{question.text}</p>
      <div class="sides">
        <div class="side">
          <Rows label="the answer" shown={run.answer} />
          {#if decided && run.verdict !== 'right'}
            <Rows label="the right answer" shown={question.answer} quiet />
          {/if}
        </div>
        <div class="side">
          {#if peeked || decided}
            <Query
              sql={run.tries.at(-1)!.sql}
              label={`the query, by ${card.model}`}
              struck={decided && run.verdict !== 'right'}
            />
          {/if}
          {#if decided}
            <p class="verdict">
              {run.verdict === 'right' ? 'The answer is right.' : 'The answer is wrong.'}
              {sent[at] ? 'You sent it.' : 'You held it back.'}
            </p>
            <p class="why">{card.why}</p>
          {/if}
        </div>
      </div>
    {/if}
  </div>

  {#snippet readout()}
    <Readout label="question" value={`${Math.min(at + 1, DECK.length)} of ${DECK.length}`} />
    <Readout label="wrong answers sent" value={String(wrongSent)} kind="grad" />
    <Readout label="right answers held back" value={String(rightHeld)} />
  {/snippet}
  {#snippet controls()}
    {#if over}
      <Button onclick={reset}>Start again</Button>
    {:else if decided}
      <Button onclick={next}>{at + 1 === DECK.length ? 'How did it go?' : 'Next question'}</Button>
    {:else}
      <Button onclick={() => (sent = [...sent, true])}>Send it</Button>
      <Button onclick={() => (sent = [...sent, false])}>Hold it back</Button>
      <Button variant="quiet" onclick={() => (peeked = true)} disabled={peeked}>
        Look at the query
      </Button>
    {/if}
  {/snippet}
</Piece>

<style>
  .screen {
    display: grid;
    gap: var(--sp-4);
    align-content: start;
    min-height: 15rem;
  }
  p {
    margin: 0;
  }
  .ask {
    font-family: var(--font-body);
    font-size: var(--fs-3);
    color: var(--c-token);
  }
  .end {
    font-family: var(--font-body);
    font-size: var(--fs-3);
    color: var(--text);
  }
  .sides {
    display: grid;
    gap: var(--sp-4) var(--sp-7);
  }
  @media (min-width: 56rem) {
    .sides {
      grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
    }
  }
  .side {
    display: grid;
    gap: var(--sp-4);
    align-content: start;
  }
  .verdict {
    font-family: var(--font-body);
    font-size: var(--fs-2);
    color: var(--text);
  }
  .why {
    max-width: 38rem;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    color: var(--text-2);
  }
</style>
