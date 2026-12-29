<!--
  HybridScore: how often each way of ranking puts the evidence in the top k, over the
  46 answerable questions of the handbook's test set. Three bars and a k switch.

    <HybridScore client:visible />
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Segmented } from '@kit';
  import { loadData } from '@core/data';
  import { LESSON, type Retrieval } from './chat';

  const FIRST_K = 3;
  const NAMES = [
    { id: 'dense', label: 'meaning (vectors)' },
    { id: 'bm25', label: 'words (BM25)' },
    { id: 'hybrid', label: 'both, fused' },
  ] as const;

  let data = $state<Retrieval | null>(null);
  let failed = $state('');
  let k = $state(FIRST_K);

  onMount(() => {
    loadData<Retrieval>(LESSON, 'retrieval')
      .then((loaded) => (data = loaded))
      .catch((error: Error) => (failed = error.message));
  });

  const items = $derived(
    data
      ? NAMES.map((name) => ({
          label: name.label,
          value: data!.hits[name.id][data!.ks.indexOf(k)],
        }))
      : [],
  );
</script>

<Piece
  id="hybrid-score"
  title="Evidence in the top k, by way of ranking"
  data="real"
  width="text"
  prompt="Compare the three at k = 1 and at k = 5."
  source="lessons/m13_capstones/c01_chat_with_your_documents/retrieve.py"
  onreset={() => (k = FIRST_K)}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !data}
    <p class="status">Loading…</p>
  {:else}
    <p class="unit">Questions with their evidence in the top {k}, out of {data.n}</p>
    <BarList
      label={`Questions with their evidence in the top ${k}, out of ${data.n}`}
      {items}
      kind="attention"
      max={data.n}
      format={(v) => `${v} of ${data!.n}`}
      labelWidth="11.5rem"
    />
  {/if}

  {#snippet controls()}
    {#if data}
      <Segmented
        label="k, chunks kept"
        bind:value={k}
        options={data.ks.map((value) => ({ value, label: String(value) }))}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .unit {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
</style>
