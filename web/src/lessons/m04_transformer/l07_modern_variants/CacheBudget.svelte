<!--
  CacheBudget: how large the KV cache of a DeepSeek-V3-sized model gets, for four ways of storing
  keys and values, against the memory of one 80 GB graphics card. The real model uses the latent
  design; the others are the same shape with another design.

  Data: budget.json, written by lessons/m04_transformer/l07_modern_variants/export.py.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';

  interface Budget {
    shape: { n_layer: number };
    bytes_each: number;
    designs: { name: string; per_token: number }[];
  }
  const START = 8000;
  const CARD = 80;
  /** The axis runs from 10 MB to 10 TB, one tick per factor of ten. */
  const TICKS = ['10 MB', '100 MB', '1 GB', '10 GB', '100 GB', '1 TB', '10 TB'];
  const place = (gb: number) => ((Math.log10(gb) + 2) / 6) * 100;

  let budget = $state<Budget | null>(null);
  let length = $state(START);
  onMount(async () => {
    budget = await loadData<Budget>('m04_transformer/l07_modern_variants', 'budget');
  });
  const LABELS: Record<string, string> = {
    'multi-head': 'Multi-head',
    'grouped-query': 'Grouped-query',
    'multi-query': 'Multi-query',
    latent: 'Latent (real)',
  };
  const rows = $derived(
    budget?.designs.map((d) => ({
      ...d,
      gb: (d.per_token * budget!.shape.n_layer * length * budget!.bytes_each) / 1e9,
    })) ?? [],
  );
  const fitting = $derived(rows.filter((r) => r.gb <= CARD).length);
  function size(gb: number) {
    if (gb < 1) return `${fmt(gb * 1000, 0)} MB`;
    if (gb >= 1000) return `${fmt(gb / 1000, 1)} TB`;
    return `${fmt(gb, gb < 10 ? 1 : 0)} GB`;
  }
</script>

<Piece
  id="cache-budget"
  title="The cache of one conversation"
  data="real"
  prompt="Make the text longer. Which design leaves the card first, and which two never do?"
  source="lessons/m04_transformer/l07_modern_variants/grouped_query.py"
  onreset={() => (length = START)}
  grid={false}
>
  <ul class="rows">
    {#each rows as row (row.name)}
      <li>
        <div class="head">
          <span>{LABELS[row.name]}</span>
          <span class="per">{row.per_token.toLocaleString('en-US')} per token</span>
          <b>{size(row.gb)}</b>
        </div>
        <div class="track">
          {#each TICKS as _, i (i)}
            <i style:left={`${(i * 100) / 6}%`}></i>
          {/each}
          <span class="card" style:left={`${place(CARD)}%`}></span>
          <span class="dot" class:is-over={row.gb > CARD} style:left={`${place(row.gb)}%`}></span>
        </div>
      </li>
    {/each}
  </ul>
  <div class="axis" aria-hidden="true">
    {#each TICKS as tick, i (tick)}
      <span style:left={`${(i * 100) / 6}%`}>{tick}</span>
    {/each}
  </div>
  <p class="key">
    <span class="swatch"></span> one 80 GB card (hollow dot: too big for it)
    <span class="scale">each tick is ten times more</span>
  </p>
  {#snippet readout()}
    <Readout label="designs that fit on one card" value={`${fitting} of 4`} />
    <Readout
      label="cards for multi-head"
      value={rows[0] ? (rows[0].gb < 8 ? 'under 0.1' : fmt(rows[0].gb / CARD, 1)) : '–'}
      kind="vector"
    />
  {/snippet}
  {#snippet controls()}
    <Slider
      label="Text length in tokens"
      bind:value={length}
      min={1000}
      max={1_000_000}
      log
      format={(v) =>
        (v < 10_000 ? Math.round(v / 100) * 100 : Math.round(v / 1000) * 1000).toLocaleString(
          'en-US',
        )}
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
    align-items: baseline;
    gap: 0 var(--sp-3);
    font-size: var(--fs-1);
  }
  .per {
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  b {
    margin-left: auto;
    font-family: var(--font-mono);
    font-variant-numeric: tabular-nums;
    font-weight: 600;
  }
  .track {
    position: relative;
    height: 14px;
    margin-right: 0.5rem;
    background: linear-gradient(var(--line), var(--line)) center / 100% 1px no-repeat;
  }
  .track i {
    position: absolute;
    top: 3px;
    width: 1px;
    height: 8px;
    background: var(--line-strong, var(--text-3));
  }
  .card {
    position: absolute;
    top: -4px;
    width: 2px;
    height: 22px;
    margin-left: -1px;
    background: var(--text);
  }
  .dot {
    position: absolute;
    top: 0;
    width: 14px;
    height: 14px;
    margin-left: -7px;
    border-radius: 50%;
    border: 2px solid var(--c-vector);
    background: var(--c-vector);
  }
  .dot.is-over {
    background: var(--surface);
  }
  .axis {
    position: relative;
    height: 1.2rem;
    margin: var(--sp-2) 0.5rem 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-2);
  }
  .axis span {
    position: absolute;
    transform: translateX(-50%);
    white-space: nowrap;
  }
  .axis span:first-child {
    transform: none;
  }
  .axis span:last-child {
    transform: translateX(calc(-100% + 0.5rem));
  }
  @media (max-width: 30rem) {
    .axis span:nth-child(even) {
      display: none;
    }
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
    width: 2px;
    height: 14px;
    background: var(--text);
  }
  .scale {
    margin-left: auto;
  }
</style>
