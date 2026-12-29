<!--
  TokenizerComparison: nine short texts through six tokenizers. Four are the lesson's own
  code; BERT WordPiece and Qwen3 come from the tokenizers library, so their output is
  exported by export.py instead of computed in the page.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, TokenStrip } from '@kit';
  import { loadData } from '@core/data';
  import { fmtCount, showWhitespace } from '@core/format';
  import { LESSON, exact, visible, type ComparisonFile } from './data';

  let file = $state<ComparisonFile | null>(null);
  let failed = $state('');
  let sampleId = $state('english');

  onMount(() => {
    loadData<ComparisonFile>(LESSON, 'comparison')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const sample = $derived(file?.samples.find((s) => s.id === sampleId) ?? null);
  const options = $derived(file?.samples.map((s) => ({ value: s.id, label: s.title })) ?? []);
  const vocab = (name: string) => {
    const size = file?.vocab_sizes[name];
    return size ? `vocabulary ${exact(size)}` : '';
  };
</script>

<Piece
  id="tokenizer-comparison"
  title="Six tokenizers, one text"
  data="real"
  prompt="Pick Chinese, then Emoji: which tokenizers give up, and which pay with many tokens?"
  source="lessons/m03_text_to_numbers/l01_tokenization/export.py"
  onreset={() => (sampleId = 'english')}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file || !sample}
    <p class="status">Loading…</p>
  {:else}
    <p class="sample">{showWhitespace(sample.text)}</p>
    <ul class="rows">
      {#each sample.rows as row (row.tokenizer)}
        <li>
          <div class="head">
            <span class="name">{row.tokenizer}</span>
            <span class="count">{fmtCount(row.tokens.length)} tokens</span>
            <span class="vocab">{vocab(row.tokenizer)}</span>
          </div>
          <TokenStrip
            tokens={row.tokens.map(visible)}
            kind="token"
            dense
            label={`${sample.title} as ${row.tokenizer} tokens`}
          />
        </li>
      {/each}
    </ul>
  {/if}

  {#snippet controls()}
    <Segmented label="Text" {options} bind:value={sampleId} />
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .sample {
    margin: 0 0 var(--sp-4);
    padding: var(--sp-2) var(--sp-3);
    border-left: 2px solid var(--c-token);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    color: var(--text);
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .rows {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
  }
  li {
    min-width: 0;
  }
  .head {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: var(--sp-1) var(--sp-3);
    margin-bottom: var(--sp-1);
    font-family: var(--font-mono);
    font-size: var(--fs-00);
  }
  .name {
    color: var(--text);
    font-weight: 600;
  }
  .count {
    color: var(--text);
  }
  .vocab {
    color: var(--text-3);
  }
</style>
