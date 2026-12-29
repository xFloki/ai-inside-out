<!--
  ExpertRoll: which experts work for each token. For one token two of eight are busy; read on, and
  soon every expert has been called, so none of them can be left out of memory.

  Data: experts.json, written by lessons/m04_transformer/l07_modern_variants/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';

  interface Experts {
    n_expert: number;
    top_k: number;
    chosen: number[][];
  }
  let data = $state<Experts | null>(null);
  let read = $state(1);
  onMount(async () => {
    data = await loadData<Experts>('m04_transformer/l07_modern_variants', 'experts');
  });
  const total = $derived(data?.chosen.length ?? 24);
  const needed = $derived(new Set(data?.chosen.slice(0, read).flat()));
  const now = $derived(data?.chosen[read - 1] ?? []);
</script>

<Piece
  id="expert-roll"
  title="Who has to be there?"
  data="real"
  prompt="Read on, token by token. When has every expert been called at least once?"
  source="lessons/m04_transformer/l07_modern_variants/variants.py"
  width="text"
  onreset={() => (read = 1)}
  grid={false}
>
  <div
    class="roll"
    role="img"
    aria-label={`Token ${read} goes to experts ${now.map((e) => e + 1).join(' and ')}. ${needed.size} of 8 experts called so far.`}
  >
    {#each { length: data?.n_expert ?? 8 } as _, expert (expert)}
      <span class="name" class:is-needed={needed.has(expert)}>expert {expert + 1}</span>
      <div class="row" style:--n={total}>
        {#each { length: total } as _, token (token)}
          <i
            class:is-on={token < read && data?.chosen[token].includes(expert)}
            class:is-now={token === read - 1}
          ></i>
        {/each}
      </div>
    {/each}
  </div>
  <Legend items={[{ kind: 'param', label: 'works for that token (bright: this one)' }]} />
  {#snippet readout()}
    <Readout label="at work for this token" value={`${data?.top_k ?? 2} of 8`} kind="param" />
    <Readout label="called so far" value={`${needed.size} of 8`} />
  {/snippet}
  {#snippet controls()}
    <Slider
      label="Tokens read"
      bind:value={read}
      min={1}
      max={total}
      step={1}
      format={String}
      width="18rem"
    />
  {/snippet}
</Piece>

<style>
  .roll {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: var(--sp-1) var(--sp-3);
    align-items: center;
    margin-bottom: var(--sp-4);
  }
  .name {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .name.is-needed {
    color: var(--text);
  }
  .row {
    display: grid;
    grid-template-columns: repeat(var(--n), minmax(0, 1fr));
    gap: 2px;
  }
  i {
    height: 1.1rem;
    border-radius: 2px;
    background: var(--surface-sunk);
  }
  i.is-on {
    background: color-mix(in oklab, var(--c-param) 55%, var(--surface-sunk));
  }
  i.is-on.is-now {
    background: var(--c-param);
  }
</style>
