<!--
  RepairScores: the 24 pages of the handbook read in six ways, each scored with 46 questions.
  Switch between three counts: the quote is in the text, a top 3 chunk holds it, the right page
  is found. All numbers come from scores.json, written by evaluate.py.

    <RepairScores client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, type ScoresFile } from './reading';

  type Count = 'intact' | 'top3' | 'page';
  const NAMES: Record<string, string> = {
    across: 'Straight across',
    columns: '+ column by column',
    furniture: '+ no header, footer',
    hyphens: '+ lines joined',
    headings: '+ headings marked',
    original: 'Before printing',
  };
  const COUNTS: Record<Count, string> = {
    intact: 'questions whose answer is in the text, word for word',
    top3: 'questions with the whole answer in one of the 3 best chunks',
    page: 'questions with a chunk of the right page among the 3 best',
  };

  let scores = $state<ScoresFile | null>(null);
  let failed = $state('');
  let shown = $state<Count>('intact');

  onMount(() => {
    loadData<ScoresFile>(LESSON, 'scores')
      .then((data) => (scores = data))
      .catch((error: Error) => (failed = error.message));
  });

  const items = $derived(
    scores?.readings.map((reading) => ({ label: NAMES[reading.id], value: reading[shown] })) ?? [],
  );
</script>

<Piece
  id="repair-scores"
  title="What each repair is worth"
  data="real"
  prompt="Switch to Right page found. The scrambled text still scores 40 of 46. Then look at Answer retrieved."
  source="lessons/m07_rag/l07_text_from_files/evaluate.py"
  width="text"
  onreset={() => (shown = 'intact')}
>
  {#if failed}
    <p class="note">{failed}</p>
  {:else if !scores}
    <p class="note">Loading the scores…</p>
  {:else}
    <p class="note">{COUNTS[shown]}, of {scores.n_questions}</p>
    <BarList
      label={COUNTS[shown]}
      {items}
      kind="attention"
      max={scores.n_questions}
      format={(value) => String(value)}
      labelWidth="11rem"
    />
  {/if}

  {#snippet readout()}
    {#if scores}
      <Readout label="scrambled" value={`${scores.readings[0][shown]} of 46`} kind="grad" />
      <Readout label="repaired" value={`${scores.readings[4][shown]} of 46`} kind="attention" />
    {/if}
  {/snippet}
  {#snippet controls()}
    <Segmented
      label="Count"
      bind:value={shown}
      options={[
        { value: 'intact', label: 'Answer in the text' },
        { value: 'top3', label: 'Answer retrieved' },
        { value: 'page', label: 'Right page found' },
      ]}
    />
  {/snippet}
</Piece>

<style>
  .note {
    margin: 0 0 var(--sp-3);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
</style>
