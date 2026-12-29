<!--
  SimilarityMatrix: ten sentences and the cosine similarity of every pair, from the real
  model. Five pairs were written to go together; two of them show what the model misses
  (word order and negation).
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Heatmap, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON, type SimilarityFile } from './data';

  const START = { row: 2, col: 3 };

  let file = $state<SimilarityFile | null>(null);
  let failed = $state('');
  let selected = $state<{ row: number; col: number } | null>(START);

  onMount(() => {
    loadData<SimilarityFile>(LESSON, 'similarity')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const numbers = $derived(file?.sentences.map((_, i) => String(i + 1)) ?? []);
  const pair = $derived(selected ?? START);
</script>

<Piece
  id="similarity-matrix"
  title="Ten sentences, every pair compared"
  data="real"
  prompt="Click the cell where row 7 meets column 8, then row 9 and column 10. Should those pairs score this high?"
  source="lessons/m03_text_to_numbers/l03_sentence_embeddings/export.py"
  onreset={() => (selected = START)}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <div class="layout">
      <div class="grid">
        <Heatmap
          values={file.matrix}
          rowLabels={numbers}
          colLabels={numbers}
          kind="vector"
          domain={[-0.1, 1]}
          showValues="auto"
          format={(v) => fmt(v, 2)}
          cellSize={44}
          bind:selected
          rowTitle="sentence"
          colTitle="sentence"
          label="Cosine similarity between every pair of ten sentences"
        />
      </div>
      <ol class="sentences">
        {#each file.sentences as sentence, i (sentence)}
          <li class:is-on={i === pair.row || i === pair.col}>{sentence}</li>
        {/each}
      </ol>
    </div>
  {/if}

  {#snippet readout()}
    {#if file}
      <Readout
        label={`sentences ${pair.row + 1} and ${pair.col + 1}`}
        value={fmt(file.matrix[pair.row][pair.col], 2)}
        kind="vector"
        large
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .layout {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-4) var(--sp-5);
    align-items: flex-start;
  }
  .grid {
    flex: 1 1 22rem;
    min-width: 0;
  }
  .sentences {
    flex: 1 1 16rem;
    margin: 0;
    padding-left: 2.2rem;
    font-size: var(--fs-1);
    line-height: 1.5;
    color: var(--text-2);
  }
  .sentences li {
    padding-left: var(--sp-1);
  }
  .sentences li::marker {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .sentences li.is-on {
    color: var(--text);
    font-weight: 600;
  }
  .sentences li.is-on::marker {
    color: var(--c-vector);
  }
</style>
