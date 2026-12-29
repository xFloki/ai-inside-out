<!--
  MemoryGrowth: what a model has to keep in memory while it reads, for four mixes of attention
  layers and state-space layers, as the text gets longer.

  Data: memory.json, written by lessons/m11_beyond_transformers/l01_state_space_and_hybrids/export.py.
  The size at lengths between the exported ones is the same arithmetic: a part per token plus a
  constant part, so a straight line between two exported lengths is exact.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, kindVar, type ColorKind } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  interface Memory {
    shape: { n_layer: number };
    lengths: number[];
    mixes: { name: string; n_attention: number; gigabytes: number[] }[];
  }

  const START = 2048;
  const KINDS: ColorKind[] = ['attention', 'attention', 'attention', 'vector'];

  let data = $state<Memory | null>(null);
  let length = $state(START);
  onMount(async () => {
    data = await loadData<Memory>('m11_beyond_transformers/l01_state_space_and_hybrids', 'memory');
  });

  function at(gigabytes: number[]): number {
    const xs = data!.lengths;
    const slope = (gigabytes.at(-1)! - gigabytes[0]) / (xs.at(-1)! - xs[0]);
    return gigabytes[0] + slope * (length - xs[0]);
  }
  const rows = $derived(
    data?.mixes.map((mix, i) => ({ ...mix, gb: at(mix.gigabytes), kind: KINDS[i] })) ?? [],
  );
  const top = $derived(Math.max(1, ...rows.map((r) => r.gb)));
  const size = (gb: number) =>
    gb < 1 ? `${fmt(gb * 1000, 0)} MB` : `${fmt(gb, gb < 10 ? 1 : 0)} GB`;
  const tokens = (n: number) =>
    n >= 1e6 ? `${fmt(n / 1e6, 2)} million` : Math.round(n).toLocaleString('en-US');
</script>

<Piece
  id="memory-growth"
  title="What the model carries while it reads"
  data="real"
  prompt="Drag the text length to one million tokens. Which row does not move?"
  source="lessons/m11_beyond_transformers/l01_state_space_and_hybrids/ssm.py"
  onreset={() => (length = START)}
  grid={false}
>
  <ul class="rows">
    {#each rows as row (row.name)}
      <li>
        <div class="head">
          <span class="name">{row.name}</span>
          <span class="layers" aria-label={`${row.n_attention} of 48 layers are attention`}>
            {#each { length: 48 } as _, i (i)}
              <!-- Attention layers are spread evenly through the stack, as in real hybrids. -->
              <span
                class:is-attention={Math.floor(((i + 1) * row.n_attention) / 48) >
                  Math.floor((i * row.n_attention) / 48)}
              ></span>
            {/each}
          </span>
          <b>{size(row.gb)}</b>
        </div>
        <div class="track">
          <div
            class="bar"
            style:width={`${(row.gb / top) * 100}%`}
            style:background={kindVar(row.kind)}
          ></div>
        </div>
      </li>
    {/each}
  </ul>
  <p class="key">
    <span class="swatch is-attention"></span> attention layer
    <span class="swatch"></span> state-space layer
    <span class="scale">full bar: {size(top)}</span>
  </p>
  {#snippet controls()}
    <Slider
      label="Text length in tokens"
      bind:value={length}
      min={128}
      max={1048576}
      log
      format={tokens}
      kind="token"
      width="18rem"
    />
  {/snippet}
</Piece>

<style>
  .rows {
    display: grid;
    gap: var(--sp-4);
    margin: 0;
    padding: 0;
    list-style: none;
    min-height: 13rem;
  }
  li {
    display: grid;
    gap: var(--sp-2);
  }
  .head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-1) var(--sp-4);
    font-size: var(--fs-1);
  }
  .name {
    min-width: 9.5rem;
  }
  .layers {
    display: inline-flex;
    gap: 1px;
  }
  .layers span {
    width: 3px;
    height: 12px;
    background: var(--c-vector);
  }
  .layers .is-attention {
    background: var(--c-attention);
  }
  b {
    margin-left: auto;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    font-weight: 600;
  }
  .track {
    height: 14px;
    border-radius: 3px;
    background: var(--surface-sunk);
  }
  .bar {
    height: 100%;
    min-width: 2px;
    border-radius: 0 3px 3px 0;
  }
  .key {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-1) var(--sp-2);
    margin: var(--sp-4) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .swatch {
    width: 10px;
    height: 10px;
    background: var(--c-vector);
  }
  .swatch.is-attention {
    background: var(--c-attention);
  }
  .swatch:not(.is-attention) {
    margin-left: var(--sp-3);
  }
  .scale {
    margin-left: auto;
  }
</style>
