<!--
  The scores of the whole experiment side by side: right answers in the new wording, the new
  answer after the shop's change, the house format, and questions about the world. Bars are
  colored by where each method acts: the context (retrieval) or the weights (fine-tune).
  Everything is read from helpdesk.json, written by
  lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout, Segmented } from '@kit';
  import type { BarItem } from '@kit';
  import { loadData } from '@core/data';
  import {
    LESSON,
    type HelpDesk,
    type MethodSummary,
  } from '@lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/helpdesk';

  type Measure = 'new' | 'changed' | 'format' | 'world';
  let data = $state<HelpDesk | null>(null);
  let measure = $state<Measure>('new');

  onMount(async () => {
    data = await loadData<HelpDesk>(LESSON, 'helpdesk');
  });

  // Short names, so that no two rows look alike when the label column is narrow.
  const SHORT: Record<string, string> = {
    prompt: 'prompt',
    whole_page: 'whole page',
    rag: 'RAG',
    fine_tune: 'fine-tune',
    fine_tune_rag: 'fine-tune + RAG',
    careful_fine_tune: 'careful FT',
    careful_fine_tune_rag: 'careful FT + RAG',
  };
  const kindOf = (m: MethodSummary) =>
    m.id.includes('fine_tune') ? 'param' : m.id === 'prompt' ? 'token' : 'attention';

  const view = $derived.by((): { items: BarItem[]; max: number; unit: string } => {
    if (!data) return { items: [], max: 1, unit: '' };
    const methods = data.summary.methods;
    if (measure === 'new')
      return {
        items: methods.map((m) => ({
          label: SHORT[m.id] ?? m.label,
          value: m.paraphrase.right,
          kind: kindOf(m),
        })),
        max: 30,
        unit: 'right of 30, in words the fine-tune never saw',
      };
    if (measure === 'changed')
      return {
        items: methods
          .filter((m) => m.changed)
          .map((m) => ({
            label: SHORT[m.id] ?? m.label,
            value: m.changed!.new,
            kind: kindOf(m),
            note: `old answer ${m.changed!.old} times`,
          })),
        max: 12,
        unit: 'new answer of 12, after six facts changed',
      };
    if (measure === 'format')
      return {
        items: methods.map((m) => ({
          label: SHORT[m.id] ?? m.label,
          value: m.question.format + m.paraphrase.format,
          kind: kindOf(m),
          note: `${Math.round(m.prompt_tokens)} prompt tokens`,
        })),
        max: 60,
        unit: 'replies of 60 in the house format',
      };
    const g = data.summary.general;
    return {
      items: [
        { label: 'base model', value: g.base, kind: 'neutral' },
        {
          label: 'fine-tune',
          value: g.fine_tuned,
          kind: 'param',
          note: `${g.shop_format} of ${g.n} replies in the shop's JSON`,
        },
        {
          label: 'careful FT',
          value: g.careful,
          kind: 'param',
          note: `${g.careful_shop_format} in the shop's JSON`,
        },
      ],
      max: g.n,
      unit: `right of ${g.n} questions about the world`,
    };
  });
</script>

<Piece
  id="score-board"
  title="Every method on every test"
  data="real"
  prompt="Compare “fine-tune” in the new wording (FT is short for fine-tune) with its bar in the house format. Then see what it did to questions about the world."
  source="lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/experiment.py"
  width="text"
  onreset={() => (measure = 'new')}
>
  {#if data}
    <BarList
      label={`${view.unit}: ${view.items.map((i) => `${i.label} ${i.value}`).join(', ')}`}
      items={view.items}
      max={view.max}
      format={(v) => `${v} of ${view.max}`}
      labelWidth="9.5rem"
    />
  {:else}
    <p class="loading">Loading the scores…</p>
  {/if}

  {#snippet readout()}
    {#if data}
      <Readout label="measure" value={view.unit} />
    {/if}
  {/snippet}

  {#snippet controls()}
    <Segmented
      label="Test"
      options={[
        { value: 'new', label: 'new wording' },
        { value: 'changed', label: 'after the change' },
        { value: 'format', label: 'house format' },
        { value: 'world', label: 'the world' },
      ]}
      bind:value={measure}
    />
  {/snippet}
</Piece>

<style>
  .loading {
    margin: 0;
    min-height: 220px;
    display: grid;
    place-items: center;
    color: var(--text-3);
  }
</style>
