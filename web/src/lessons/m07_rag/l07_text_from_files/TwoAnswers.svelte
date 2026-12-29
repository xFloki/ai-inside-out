<!--
  TwoAnswers: the same question, the same model and the same prompt, once over scrambled pages and
  once over repaired ones. The answers were recorded by record.py and are shown as they came.

    <TwoAnswers client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Button, Piece, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, type ScoresFile } from './reading';

  const START = 'q05';
  const SIDES = [
    { id: 'across', title: 'From the scrambled pages' },
    { id: 'headings', title: 'From the repaired pages' },
  ] as const;

  let scores = $state<ScoresFile | null>(null);
  let failed = $state('');
  let questionId = $state(START);

  onMount(() => {
    loadData<ScoresFile>(LESSON, 'scores')
      .then((data) => (scores = data))
      .catch((error: Error) => (failed = error.message));
  });

  const answers = $derived(scores?.answers ?? []);
  const answer = $derived(answers.find((a) => a.id === questionId) ?? null);
  const differ = $derived(answers.filter((a) => a.across.right !== a.headings.right));

  function nextDifferent() {
    const at = differ.findIndex((a) => a.id === questionId);
    questionId = differ[(at + 1) % differ.length].id;
  }
</script>

<Piece
  id="two-answers"
  title="The same question, asked of both texts"
  data="real"
  prompt="Press “Next difference” a few times. Which wrong answers would you have believed?"
  source="lessons/m07_rag/l07_text_from_files/record.py"
  width="text"
  onreset={() => (questionId = START)}
>
  {#if failed}
    <p class="how">{failed}</p>
  {:else if !scores || !answer}
    <p class="how">Loading the answers…</p>
  {:else}
    <p class="question">{answer.question}</p>
    <div class="cards">
      {#each SIDES as side (side.id)}
        <section class:is-wrong={!answer[side.id].right}>
          <h4>{side.title}</h4>
          <p class="said">{answer[side.id].text}</p>
          <p class="how">
            {answer[side.id].right ? '✓ has the facts' : '✗ facts missing or wrong'}
          </p>
        </section>
      {/each}
    </div>
    <p class="how">
      {scores.model.split('/')[1]}, temperature 0, 4 chunks. Right means that the answer contains
      every fact on a fixed list.
    </p>
  {/if}

  {#snippet readout()}
    {#if scores}
      <Readout label="scrambled, right" value={`${scores.right.across} of 46`} kind="grad" />
      <Readout label="repaired, right" value={`${scores.right.headings} of 46`} kind="prob" />
    {/if}
  {/snippet}
  {#snippet controls()}
    {#if scores}
      <label class="picker">
        <span>Question</span>
        <select bind:value={questionId}>
          {#each answers as item (item.id)}
            <option value={item.id}>{item.question}</option>
          {/each}
        </select>
      </label>
      <Button variant="quiet" onclick={nextDifferent}>Next difference</Button>
    {/if}
  {/snippet}
</Piece>

<style>
  .question {
    margin: 0 0 var(--sp-3);
    padding-left: var(--sp-3);
    border-left: 3px solid var(--c-token);
    font-family: var(--font-body);
    font-size: var(--fs-2);
    color: var(--text);
  }
  .cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
    gap: var(--sp-3);
  }
  section {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    min-height: 11rem;
    padding: var(--sp-3);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
  }
  section.is-wrong {
    border: 1px dashed var(--c-grad);
  }
  h4,
  .said,
  .how {
    margin: 0;
  }
  h4 {
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .said {
    flex: 1;
    font-family: var(--font-body);
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text);
  }
  .how {
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .cards + .how {
    margin-top: var(--sp-3);
  }
  .picker {
    display: grid;
    gap: var(--sp-1);
    min-width: 0;
    max-width: 100%;
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  select {
    width: 100%;
    height: 2.25rem;
    padding: 0 var(--sp-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r-ctl);
    background: var(--surface-raised);
    color: var(--text);
    font: inherit;
  }
  select:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
</style>
