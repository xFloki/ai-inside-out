<!--
  OneNumber: what int8 and binary quantization do to a single entry of a vector. Eight
  numbers of a real vector, each with the range its dimension covers over the corpus. Drag
  one of them and watch the code and the bit that would be stored.
-->
<script lang="ts">
  import { onMount } from 'svelte';
  import { Piece, Readout, Slider } from '@kit';
  import { loadData } from '@core/data';
  import { fmt } from '@core/format';
  import { fromInt8, toBit, toInt8 } from './quantize';
  import { LESSON, type TradeoffFile } from './data';

  let sample = $state<TradeoffFile['sample_vector'] | null>(null);
  let failed = $state('');
  let chosen = $state(3);
  /** The eight numbers, editable. */
  let values = $state<number[]>([]);

  onMount(() => {
    loadData<TradeoffFile>(LESSON, 'tradeoff')
      .then((file) => {
        sample = file.sample_vector;
        values = [...file.sample_vector.float32];
      })
      .catch((error: Error) => (failed = error.message));
  });

  const low = $derived(sample?.low[chosen] ?? 0);
  const high = $derived(sample?.high[chosen] ?? 1);
  const value = $derived(values[chosen] ?? 0);
  const code = $derived(toInt8(value, low, high));
  const back = $derived(fromInt8(code, low, high));
  const at = (v: number) => `${((v - low) / (high - low)) * 100}%`;

  function reset() {
    if (sample) values = [...sample.float32];
    chosen = 3;
  }
</script>

<Piece
  id="one-number"
  title="One number, stored three ways"
  data="real"
  prompt="Drag the value across zero. When does the bit change, and how often does the int8 code change on the way?"
  source="lessons/m03_text_to_numbers/l04_embeddings_in_practice/compress.py"
  onreset={reset}
  width="text"
  grid={false}
>
  {#if failed}
    <p class="status">{failed}</p>
  {:else if !sample}
    <p class="status">Loading…</p>
  {:else}
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th scope="col">dimension</th>
            {#each values as _, i (i)}
              <th scope="col" class:is-on={i === chosen}>
                <button type="button" aria-pressed={i === chosen} onclick={() => (chosen = i)}>
                  {i + 1}
                </button>
              </th>
            {/each}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">float32 <span>4 bytes</span></th>
            {#each values as v, i (i)}<td class:is-on={i === chosen}>{fmt(v, 3)}</td>{/each}
          </tr>
          <tr>
            <th scope="row">int8 <span>1 byte</span></th>
            {#each values as v, i (i)}
              <td class:is-on={i === chosen}>{fmt(toInt8(v, sample.low[i], sample.high[i]), 0)}</td>
            {/each}
          </tr>
          <tr>
            <th scope="row">binary <span>1 bit</span></th>
            {#each values as v, i (i)}<td class:is-on={i === chosen}>{toBit(v)}</td>{/each}
          </tr>
        </tbody>
      </table>
    </div>

    <div
      class="ruler"
      role="img"
      aria-label={`Dimension ${chosen + 1} ranges from ${fmt(low, 3)} to ${fmt(high, 3)} over the corpus. The value ${fmt(value, 3)} gets the code ${code}.`}
    >
      <div class="track">
        <div class="half" style:left={at(0)}></div>
        <div class="zero" style:left={at(0)}><span>0</span></div>
        <div class="dot" style:left={at(value)}></div>
      </div>
      <div class="ends">
        <span>{fmt(low, 3)}<br />code −128</span>
        <span>{fmt(high, 3)}<br />code 127</span>
      </div>
    </div>
    <p class="hint">
      The ends are the smallest and largest value of dimension {chosen + 1} over all 2,067 paragraphs.
      int8 cuts that range into 255 steps. Binary only asks on which side of zero the value lies.
    </p>
  {/if}

  {#snippet readout()}
    {#if sample}
      <Readout label="value" value={fmt(value, 4)} kind="vector" />
      <Readout label="int8 code" value={fmt(code, 0)} />
      <Readout label="read back from int8" value={fmt(back, 4)} />
      <Readout label="error" value={fmt(Math.abs(back - value), 4)} />
      <Readout label="bit" value={String(toBit(value))} />
    {/if}
  {/snippet}

  {#snippet controls()}
    {#if sample}
      <Slider
        label={`Value of dimension ${chosen + 1}`}
        bind:value={() => value, (v) => (values[chosen] = v)}
        min={low}
        max={high}
        step={0.0002}
        format={(v) => fmt(v, 4)}
        kind="vector"
        width="16rem"
      />
    {/if}
  {/snippet}
</Piece>

<style>
  .status {
    margin: 0;
    padding: var(--sp-6) 0;
    color: var(--text-2);
    text-align: center;
  }
  .scroll {
    overflow-x: auto;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--font-mono);
    font-size: var(--fs-0);
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  th,
  td {
    padding: var(--sp-1) var(--sp-2);
    border: 0;
    text-align: right;
    white-space: nowrap;
  }
  tbody th,
  thead th:first-child {
    text-align: left;
    font-weight: 400;
    color: var(--text-2);
  }
  tbody th span {
    display: block;
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  tbody tr {
    border-top: 1px solid var(--line);
  }
  .is-on {
    background: color-mix(in oklab, var(--c-vector) 14%, var(--surface));
  }
  th button {
    width: 100%;
    min-width: 1.8rem;
    min-height: 1.8rem;
    border: 1px solid var(--line);
    border-radius: var(--r-ctl);
    background: none;
    color: var(--text);
    font: inherit;
    cursor: pointer;
  }
  th button:focus-visible {
    outline: var(--focus);
    outline-offset: 2px;
  }
  .ruler {
    margin: var(--sp-6) var(--sp-2) 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
  .track {
    position: relative;
    height: 1.4rem;
    border: 1px solid var(--line);
    border-radius: var(--r-chip);
  }
  .half {
    position: absolute;
    top: 0;
    right: 0;
    bottom: 0;
    background: color-mix(in oklab, var(--c-vector) 18%, var(--surface));
  }
  .zero {
    position: absolute;
    top: -0.3rem;
    bottom: -0.3rem;
    width: 1px;
    background: var(--text-2);
  }
  .zero span {
    position: absolute;
    bottom: 100%;
    left: 50%;
    transform: translateX(-50%);
    color: var(--text-2);
  }
  .dot {
    position: absolute;
    top: 50%;
    width: 0.9rem;
    height: 0.9rem;
    border-radius: 50%;
    background: var(--c-vector);
    transform: translate(-50%, -50%);
  }
  .ends {
    display: flex;
    justify-content: space-between;
    margin-top: var(--sp-2);
  }
  .ends span:last-child {
    text-align: right;
  }
  .hint {
    margin: var(--sp-3) 0 0;
    font-family: var(--font-mono);
    font-size: var(--fs-00);
    color: var(--text-3);
  }
</style>
