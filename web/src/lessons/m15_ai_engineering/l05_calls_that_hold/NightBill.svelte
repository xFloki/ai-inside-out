<!--
  NightBill: the same thousand messages, billed in different ways. The prices are real and dated,
  the size of the job is made up.

  Data: prices.json, from budget.py. budget.ts computes the bill.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Legend, Piece, Readout, Segmented, Toggle } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { LESSON, nightBill, type PriceData } from './budget';

  const MODELS = [
    { value: 'Claude Opus 5.6', label: 'Opus 5.6' },
    { value: 'Claude Sonnet 5.6', label: 'Sonnet 5.6' },
    { value: 'Claude Haiku 5.5', label: 'Haiku 5.5' },
  ];
  let data = $state.raw<PriceData | null>(null);
  let model = $state(MODELS[0].value);
  let batch = $state(false);
  let cache = $state(false);

  onMount(async () => {
    data = await loadData<PriceData>(LESSON, 'prices');
  });

  const full = $derived(data ? nightBill(data, MODELS[0].value, false, false) : null);
  const bill = $derived(data ? nightBill(data, model, batch, cache) : null);
  const dollars = (value: number) => `$${fmt(value, value < 0.1 ? 3 : 2)}`;
  const PARTS = [
    { id: 'shared', label: 'instructions' },
    { id: 'own', label: 'messages' },
    { id: 'answer', label: 'answers' },
  ] as const;
  const bars = $derived(
    full && bill
      ? [
          { name: 'at first', bill: full },
          { name: 'your way', bill },
        ]
      : [],
  );
</script>

<Piece
  id="night-bill"
  title="A thousand messages a night"
  data="illustrative"
  prompt="Switch on the batch, then the cache. Which part of the bill does each one shrink?"
  source="lessons/m15_ai_engineering/l05_calls_that_hold/budget.py"
  onreset={() => {
    model = MODELS[0].value;
    batch = cache = false;
  }}
  grid={false}
>
  <div class="bars">
    {#each bars as bar (bar.name)}
      <div class="row">
        <span class="name">{bar.name}</span>
        <span class="bar">
          {#each PARTS as part (part.id)}
            <span class={part.id} style:width={`${(100 * bar.bill[part.id]) / (full?.total ?? 1)}%`}
            ></span>
          {/each}
        </span>
        <span class="sum">{dollars(bar.bill.total)}</span>
      </div>
    {/each}
  </div>
  <Legend
    items={[
      { kind: 'token', label: 'the same instructions' },
      { kind: 'neutral', label: 'the message' },
      { kind: 'prob', label: 'the answer' },
    ]}
  />

  {#snippet readout()}
    {#each PARTS as part (part.id)}
      <Readout label={part.label} value={bill ? dollars(bill[part.id]) : '–'} />
    {/each}
    <Readout label="a month" value={bill ? dollars(bill.total * 30) : '–'} hint="30 nights" />
  {/snippet}

  {#snippet controls()}
    <Segmented label="Model" options={MODELS} bind:value={model} />
    <Toggle label="In a batch" bind:checked={batch} />
    <Toggle label="Cache the instructions" bind:checked={cache} />
  {/snippet}
</Piece>

<style>
  .bars {
    display: grid;
    gap: var(--sp-3);
    min-height: 5rem;
    margin-bottom: var(--sp-4);
    font-family: var(--font-mono);
    font-size: var(--fs-0);
  }
  .row {
    display: grid;
    grid-template: 'name bar sum' / 5rem minmax(0, 1fr) 4.5rem;
    gap: var(--sp-1) var(--sp-3);
    align-items: center;
  }
  .name {
    grid-area: name;
    color: var(--text-2);
  }
  .bar {
    grid-area: bar;
    display: flex;
    gap: 2px;
    height: 1.8rem;
  }
  .bar > span {
    min-width: 1px;
    border-radius: 2px;
    transition: width 250ms ease;
  }
  .shared {
    background: var(--c-token);
  }
  .own {
    background: var(--c-neutral);
  }
  .answer {
    background: var(--c-prob);
  }
  .sum {
    grid-area: sum;
    text-align: right;
  }
  @media (max-width: 40rem) {
    .row {
      grid-template: 'name sum' 'bar bar' / minmax(0, 1fr) auto;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .bar > span {
      transition: none;
    }
  }
</style>
