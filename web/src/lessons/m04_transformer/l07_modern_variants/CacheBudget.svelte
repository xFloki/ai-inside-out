<!--
  CacheBudget: how large the KV cache of a DeepSeek-V3-sized model gets, for four ways of storing
  keys and values. The real model uses the latent design; the others are the same shape with
  another design.

  Data: budget.json, written by lessons/m04_transformer/l07_modern_variants/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { BarList, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  interface Budget {
    shape: { n_layer: number };
    bytes_each: number;
    designs: { name: string; per_token: number }[];
  }
  const START = 128_000;
  const GPU = 80;
  let budget = $state<Budget | null>(null);
  let length = $state(START);
  let selected = $state<number | null>(0);
  onMount(async () => {
    budget = await loadData<Budget>('m04_transformer/l07_modern_variants', 'budget');
  });
  const LABELS: Record<string, string> = {
    'multi-head': 'Multi-head',
    'grouped-query': 'Grouped-query',
    'multi-query': 'Multi-query',
    latent: 'Latent (real)',
  };
  const sizes = $derived(
    budget?.designs.map((d) => ({
      ...d,
      gb: (d.per_token * budget!.shape.n_layer * length * budget!.bytes_each) / 1e9,
    })) ?? [],
  );
  const pick = $derived(sizes[selected ?? 0]);
  const gb = (v: number) =>
    v < 1
      ? `${fmt(v * 1000, 0)} MB`
      : `${v < 10 ? fmt(v, 1) : Math.round(v).toLocaleString('en-US')} GB`;
  const cards = (v: number) => (v < 0.1 ? 'under 0.1' : fmt(v, 1));
</script>

<Piece
  id="cache-budget"
  title="The cache of one conversation"
  data="real"
  prompt="Select each design. How many 80 GB cards does the cache alone fill?"
  source="lessons/m04_transformer/l07_modern_variants/grouped_query.py"
  onreset={() => {
    length = START;
    selected = 0;
  }}
  grid={false}
>
  <BarList
    label="Cache size per design, in gigabytes"
    items={sizes.map((s) => ({ label: LABELS[s.name], value: s.gb }))}
    kind="vector"
    format={gb}
    labelWidth="7.5rem"
    bind:selected
  />
  {#snippet readout()}
    <Readout
      label="numbers per token and layer"
      value={pick ? pick.per_token.toLocaleString('en-US') : '–'}
      kind="vector"
    />
    <Readout label="80 GB cards filled" value={pick ? cards(pick.gb / GPU) : '–'} />
  {/snippet}
  {#snippet controls()}
    <Slider
      label="Text length in tokens"
      bind:value={length}
      min={1000}
      max={1_000_000}
      log
      format={(v) => (Math.round(v / 100) * 100).toLocaleString('en-US')}
      kind="token"
      width="18rem"
    />
  {/snippet}
</Piece>
