<!--
  LanguageCost: the same sentence (Article 1 of the Universal Declaration of Human Rights)
  in eight languages, counted in tokens by GPT-2 (2019, trained on English web text) and by
  Qwen3 (2025, trained on multilingual text). Both counts come from export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Segmented, BarList, Readout } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtCount } from '@core/format';
  import { LESSON, type ComparisonFile } from './data';

  type Model = 'gpt2' | 'qwen3';
  const NAMES: Record<Model, string> = { gpt2: 'GPT-2', qwen3: 'Qwen3' };

  let file = $state<ComparisonFile | null>(null);
  let failed = $state('');
  let model = $state<Model>('gpt2');
  let selected = $state<number | null>(4);

  onMount(() => {
    loadData<ComparisonFile>(LESSON, 'comparison')
      .then((data) => (file = data))
      .catch((error: Error) => (failed = error.message));
  });

  const other = $derived<Model>(model === 'gpt2' ? 'qwen3' : 'gpt2');
  const count = (row: ComparisonFile['languages'][number], m: Model) =>
    m === 'gpt2' ? row.gpt2_tokens : row.qwen3_tokens;
  const languages = $derived(file?.languages ?? []);
  const items = $derived(
    languages.map((row) => ({ label: row.language, value: count(row, model) })),
  );
  const ghosts = $derived(languages.map((row) => count(row, other)));
  const max = $derived(Math.max(1, ...languages.map((row) => row.gpt2_tokens)));
  const english = $derived(languages.find((row) => row.language === 'English') ?? null);
  const picked = $derived(selected === null ? null : (languages[selected] ?? null));
</script>

<Piece
  id="language-cost"
  title="One sentence, eight languages"
  data="real"
  prompt="Switch between the two tokenizers and watch the Russian bar. Click a bar to read its sentence."
  source="lessons/m03_text_to_numbers/l01_tokenization/export.py"
  onreset={() => {
    model = 'gpt2';
    selected = 4;
  }}
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !file}
    <p class="status">Loading…</p>
  {:else}
    <BarList
      {items}
      {max}
      kind="token"
      compare={ghosts}
      compareLabel={NAMES[other]}
      format={(v) => `${fmtCount(v)} tokens`}
      bind:selected
      label={`Tokens that ${NAMES[model]} needs for the same sentence in eight languages`}
    />
    <p class="key">Filled bar: {NAMES[model]}. Outline: {NAMES[other]}.</p>
    {#if picked}
      <p class="sentence" lang="mul" dir="auto">{picked.text}</p>
    {/if}
  {/if}

  {#snippet readout()}
    {#if picked && english}
      <Readout
        label={`${picked.language}, ${NAMES[model]}`}
        value={`${fmtCount(count(picked, model))} tokens`}
        kind="token"
        large
      />
      <Readout
        label="compared with English"
        value={`${fmt(count(picked, model) / count(english, model), 1)}×`}
        hint="same sentence"
      />
      <Readout
        label="characters per token"
        value={fmt(picked.chars / count(picked, model), 2)}
        hint={`${fmtCount(picked.chars)} characters, ${fmtCount(picked.bytes)} bytes`}
      />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Tokenizer"
      options={[
        { value: 'gpt2', label: 'GPT-2 (2019)' },
        { value: 'qwen3', label: 'Qwen3 (2025)' },
      ]}
      bind:value={model}
    />
  {/snippet}
</Piece>

<style>
  .key {
    margin: var(--sp-3) 0 0;
    font-size: var(--fs-0);
    color: var(--text-2);
  }
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .sentence {
    margin: var(--sp-4) 0 0;
    padding: var(--sp-2) var(--sp-3);
    border-left: 2px solid var(--c-token);
    font-size: var(--fs-0);
    line-height: 1.5;
    color: var(--text-2);
    overflow-wrap: anywhere;
  }
</style>
