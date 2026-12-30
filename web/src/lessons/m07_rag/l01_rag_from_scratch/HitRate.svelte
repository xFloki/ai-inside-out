<!--
  HitRate: how often the evidence is among the k retrieved chunks, by kind of question.

  One slider for k; four bars (all questions, then the three kinds). The numbers are the
  `evaluation` block of questions.json, computed by evaluate.py over the 46 answerable
  questions of the question set.

    <HitRate client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, BarList, Slider, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmtPct } from '@core/format';
  import { LESSON, hitRateRows, type ChunksFile, type QuestionsFile } from './pipeline';

  const DEFAULT_K = 4;

  let file = $state<QuestionsFile | null>(null);
  let index = $state<ChunksFile | null>(null);
  let failed = $state('');
  let position = $state(0);

  onMount(() => {
    Promise.all([
      loadData<QuestionsFile>(LESSON, 'questions'),
      loadData<ChunksFile>(LESSON, 'chunks'),
    ])
      .then(([questions, chunks]) => {
        file = questions;
        index = chunks;
        position = Math.max(0, questions.evaluation.k.indexOf(DEFAULT_K));
      })
      .catch((error: Error) => (failed = error.message));
  });

  const ks = $derived(file?.evaluation.k ?? [DEFAULT_K]);
  const k = $derived(ks[Math.min(position, ks.length - 1)]);
  const rows = $derived(file ? hitRateRows(file.evaluation, position) : []);

  function reset() {
    position = Math.max(0, ks.indexOf(DEFAULT_K));
  }
</script>

<Piece
  id="hit-rate"
  title="Is the evidence among the k chunks?"
  data="real"
  prompt="Drag `k` from 1 to 10. Which kind of question stays below 100% to the end?"
  source="lessons/m07_rag/l01_rag_from_scratch/evaluate.py"
  width="text"
  grid={false}
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file || !index}
    <p class="status">Loading the evaluation…</p>
  {:else}
    <BarList
      label={`Share of questions whose evidence is among the top ${k} chunks`}
      items={rows.map((row) => ({ label: `${row.label} (${row.n})`, value: row.rate }))}
      kind="attention"
      max={1}
      format={(value) => fmtPct(value, 0)}
      labelWidth="13rem"
    />
  {/if}

  {#snippet readout()}
    {#if file && index}
      <Readout label="hit rate" value={fmtPct(rows[0]?.rate ?? 0, 0)} kind="attention" large />
      <Readout
        label="excerpts"
        value={`about ${k * index.settings.chunk_size} words`}
        kind="token"
        hint={`${k} chunks`}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Slider
      label="Chunks retrieved, `k`"
      bind:value={position}
      min={0}
      max={ks.length - 1}
      step={1}
      format={() => String(k)}
      kind="attention"
      width="16rem"
    />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
</style>
