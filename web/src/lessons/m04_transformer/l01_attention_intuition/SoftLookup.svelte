<!--
  SoftLookup: the hand-made example of the lesson, live. One query, four keys, and the four
  steps of attention (score, scale, softmax, blend) as columns of a small table.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Slider, Segmented, Legend, signMix } from '@kit';
  import { loadData } from '@core/data';
  import { fmt, fmtPct } from '@core/format';
  import { LESSON, softLookup, type Toy } from './attention';

  let toy = $state<Toy | null>(null);
  let failed = $state('');
  let choice = $state(0);
  let sharpness = $state(1);

  onMount(() => {
    loadData<Toy>(LESSON, 'toy')
      .then((data) => (toy = data))
      .catch((error: Error) => (failed = error.message));
  });

  const query = $derived(toy ? toy.queries[choice].query : [0, 0]);
  const result = $derived(toy ? softLookup(toy, query, sharpness) : null);
  const winner = $derived(result ? result.weights.indexOf(Math.max(...result.weights)) : -1);
  const tie = $derived(
    result
      ? result.weights.filter((w) => Math.abs(w - result.weights[winner]) < 1e-9).length > 1
      : false,
  );

  function reset() {
    choice = 0;
    sharpness = 1;
  }
</script>

<Piece
  id="soft-lookup"
  title="A lookup with soft edges"
  data="illustrative"
  width="text"
  prompt="Drag the query strength down to 0, then up to 4. Then change what “it” asks for."
  source="lessons/m04_transformer/l01_attention_intuition/attention.py"
  onreset={reset}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !toy || !result}
    <p class="status">Loading…</p>
  {:else}
    <div class="lookup">
      <p class="query">
        <span class="chip">{toy.query_token}</span>
        asks for {toy.queries[choice].label}:
        <span class="vec" aria-label="query vector">
          {#each query as q, i (i)}
            <span class="cell" style:background={signMix((q * sharpness) / 4)}>
              {fmt(q * sharpness, 1)}
            </span>
          {/each}
        </span>
      </p>

      <table>
        <thead>
          <tr>
            <th scope="col">token</th>
            <th scope="col" class="keys-col">
              key
              <span class="dims">({toy.key_dims.join(', ')})</span>
            </th>
            <th scope="col" class="num wide-only">q · k</th>
            <th scope="col" class="num">score</th>
            <th scope="col">weight</th>
          </tr>
        </thead>
        <tbody>
          {#each toy.tokens as token, j (token)}
            <tr class:is-winner={j === winner && !tie}>
              <th scope="row"><span class="chip">{token}</span></th>
              <td>
                <span class="vec">
                  {#each toy.keys[j] as k, i (i)}
                    <span class="cell" style:background={signMix(k / 4)}>{fmt(k, 0)}</span>
                  {/each}
                </span>
              </td>
              <td class="num wide-only">{fmt(result.dots[j], 1)}</td>
              <td class="num">{fmt(result.scores[j], 2)}</td>
              <td class="weight">
                <span class="bar" style:--w={result.weights[j]}></span>
                <span class="pct">{fmtPct(result.weights[j], 1)}</span>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>

      <div class="blend">
        <p class="blend-title">what “{toy.query_token}” takes home</p>
        {#each toy.value_dims as dim, d (dim)}
          <div class="blend-row">
            <span class="blend-label">{dim}</span>
            <span class="blend-track">
              <span class="blend-bar" style:--w={result.output[d]}></span>
            </span>
            <span class="pct">{fmtPct(result.output[d], 1)}</span>
          </div>
        {/each}
        <p class="hard">
          A dictionary has no “mostly”: it returns one value whole, or raises an error.
        </p>
      </div>
    </div>
  {/if}

  {#snippet readout()}
    <Legend
      items={[
        { kind: 'neg', label: 'negative' },
        { kind: 'pos', label: 'positive' },
        { kind: 'attention', label: 'attention weight' },
        { kind: 'vector', label: 'output' },
      ]}
    />
  {/snippet}

  {#snippet controls()}
    {#if toy}
      <Slider
        label="Query strength"
        bind:value={sharpness}
        min={0}
        max={4}
        step={0.25}
        format={(v) => `×${fmt(v, 2)}`}
        kind="attention"
        width="13rem"
      />
      <Segmented
        label="“it” asks for"
        bind:value={choice}
        options={toy.queries.map((q, i) => ({ value: i, label: q.label }))}
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-5) 0;
    color: var(--text-2);
    text-align: center;
  }
  .lookup {
    display: grid;
    gap: var(--sp-4);
  }
  .query {
    margin: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
    color: var(--text-2);
  }
  .chip {
    padding: 0.2em 0.5em;
    border-radius: var(--r-chip);
    background: color-mix(in oklab, var(--c-token) 20%, transparent);
    color: var(--text);
    font-weight: 400;
  }
  .vec {
    display: inline-flex;
    gap: 2px;
  }
  .cell {
    display: inline-grid;
    place-items: center;
    min-width: 2.6em;
    height: 1.9em;
    border-radius: var(--r-chip);
    border: 1px solid var(--line);
    color: var(--text);
    font-variant-numeric: tabular-nums;
  }
  table {
    width: 100%;
    table-layout: fixed;
    margin: 0;
    border-collapse: collapse;
    font: inherit;
  }
  th,
  td {
    padding: var(--sp-1) var(--sp-2) var(--sp-1) 0;
    border: 0;
    text-align: left;
    vertical-align: middle;
    background: none;
  }
  thead th {
    font-weight: 400;
    font-size: var(--fs-00);
    color: var(--text-3);
    border-bottom: 1px solid var(--line);
  }
  .dims {
    color: var(--text-3);
    white-space: nowrap;
  }
  .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
    padding-right: var(--sp-4);
  }
  /* Fixed columns: the weight bars keep one scale whatever the numbers beside them. */
  thead th:nth-child(1) {
    width: 6.2em;
  }
  thead th:nth-child(2) {
    width: 9.2em;
  }
  thead th:nth-child(3),
  thead th:nth-child(4) {
    width: 4.6em;
  }
  .weight {
    white-space: nowrap;
  }
  .bar {
    display: inline-block;
    vertical-align: middle;
    width: calc(var(--w) * (100% - 4.2em));
    min-width: 1px;
    height: 10px;
    border-radius: 0 2px 2px 0;
    background: var(--c-attention);
  }
  .blend-row .pct {
    text-align: right;
  }
  .pct {
    margin-left: var(--sp-2);
    color: var(--text-2);
    font-variant-numeric: tabular-nums;
  }
  tr.is-winner .pct {
    color: var(--text);
    font-weight: 600;
  }
  .blend {
    border-top: 1px solid var(--line);
    padding-top: var(--sp-3);
    display: grid;
    gap: var(--sp-1);
  }
  .blend-title {
    margin: 0 0 var(--sp-1);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .blend-row {
    display: grid;
    grid-template-columns: 9em 1fr 4.2em;
    align-items: center;
    gap: var(--sp-2);
  }
  .blend-label {
    color: var(--text-2);
  }
  .blend-track {
    height: 10px;
    display: block;
  }
  .blend-bar {
    display: block;
    width: calc(var(--w) * 100%);
    min-width: 1px;
    height: 10px;
    border-radius: 0 2px 2px 0;
    background: var(--c-vector);
  }
  .hard {
    margin: var(--sp-2) 0 0;
    font-size: var(--fs-00);
    line-height: 1.5;
    font-family: var(--font-body);
    color: var(--text-2);
  }
  @media (max-width: 30rem) {
    .wide-only {
      display: none;
    }
    thead th:nth-child(1) {
      width: 6.4em;
    }
    thead th:nth-child(2) {
      width: 5.4em;
    }
    thead th:nth-child(4) {
      width: 3.9em;
    }
    .num {
      padding-right: var(--sp-2);
    }
    .dims {
      display: block;
      white-space: normal;
    }
    .cell {
      min-width: 2.1em;
    }
    .blend-row {
      grid-template-columns: 7.5em 1fr 4em;
    }
  }
</style>
